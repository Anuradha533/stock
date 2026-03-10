from __future__ import annotations

from datetime import datetime

import numpy as np
import pandas as pd
from sqlalchemy import and_, desc
from sqlalchemy.orm import Session

from app.ingestion.sources import MacroIngestion, MarketIngestion, NewsIngestion
from app.ml.model_service import ModelService
from app.models import ConflictLog, DQMetrics, FeaturesDaily, MacroData, NewsData, PriceData, Prediction, Ticker
from app.services.harmonizer import PriceHarmonizer


class PipelineService:
    def __init__(self) -> None:
        self.market = MarketIngestion()
        self.news = NewsIngestion()
        self.macro = MacroIngestion()
        self.harmonizer = PriceHarmonizer()
        self.model = ModelService()

    def ensure_tickers(self, db: Session, symbols: list[str]) -> list[Ticker]:
        out = []
        for symbol in symbols:
            ticker = db.query(Ticker).filter(Ticker.symbol == symbol).one_or_none()
            if ticker is None:
                ticker = Ticker(symbol=symbol, name=symbol)
                db.add(ticker)
                db.flush()
            out.append(ticker)
        return out

    def run_full_pipeline(self, db: Session, symbols: list[str]) -> dict:
        tickers = self.ensure_tickers(db, symbols)
        ingestion_stats: dict[str, dict[str, int]] = {}

        for ticker in tickers:
            self.ingest_ticker_data(db, ticker)
            ingestion_stats[ticker.symbol] = {
                "price_rows": db.query(PriceData).filter(PriceData.ticker_id == ticker.id).count(),
                "news_rows": db.query(NewsData).filter(NewsData.ticker_id == ticker.id).count(),
            }
        self.ingest_macro(db)
        self.compute_features(db, tickers)
        for ticker in tickers:
            ingestion_stats[ticker.symbol]["feature_rows"] = (
                db.query(FeaturesDaily).filter(FeaturesDaily.ticker_id == ticker.id).count()
            )
        db.commit()

        result = {
            "tickers": [t.symbol for t in tickers],
            "trained_model": None,
            "validation_auc": None,
            "trained_at": None,
            "training_status": "skipped",
            "message": "Data ingested. Model training was skipped.",
            "ingestion_stats": ingestion_stats,
        }

        try:
            f_df = self._features_dataframe(db)
            artifact = self.model.train(f_df)
            result.update(
                {
                    "trained_model": artifact.model_type,
                    "validation_auc": artifact.auc,
                    "trained_at": artifact.trained_at,
                    "training_status": "completed",
                    "message": "Data ingested and model trained successfully.",
                }
            )
        except ValueError as exc:
            result["message"] = f"Data ingested but training skipped: {exc}"

        return result

    def ingest_ticker_data(self, db: Session, ticker: Ticker) -> None:
        yahoo = self.market.fetch_yahoo(ticker.symbol)
        alpha = self.market.fetch_alpha_vantage(ticker.symbol)
        merged, conflicts = self.harmonizer.merge_sources(yahoo, alpha)

        for row in merged:
            existing = db.query(PriceData).filter(and_(PriceData.ticker_id == ticker.id, PriceData.date == row["date"])).one_or_none()
            payload = {
                "source": row["source"],
                "open": row["open"],
                "high": row["high"],
                "low": row["low"],
                "close": row["close"],
                "adjusted_close": row["adjusted_close"],
                "volume": row["volume"],
                "conflict_score": row["conflict_score"],
            }
            if existing:
                for k, v in payload.items():
                    setattr(existing, k, v)
            else:
                db.add(PriceData(ticker_id=ticker.id, date=row["date"], **payload))

        for c in conflicts:
            exists = (
                db.query(ConflictLog)
                .filter(and_(ConflictLog.ticker_id == ticker.id, ConflictLog.date == c["date"]))
                .one_or_none()
            )
            if not exists:
                db.add(ConflictLog(ticker_id=ticker.id, **c))

        for item in self.news.fetch_news(ticker.symbol):
            exists = (
                db.query(NewsData)
                .filter(and_(NewsData.ticker_id == ticker.id, NewsData.headline == item["headline"], NewsData.published_at == item["published_at"]))
                .one_or_none()
            )
            if not exists:
                db.add(NewsData(ticker_id=ticker.id, **item))

        self.compute_dq(db, ticker)

    def ingest_macro(self, db: Session) -> None:
        rows = self.macro.fetch_macro()
        for row in rows:
            exists = db.query(MacroData).filter(MacroData.date == row["date"]).one_or_none()
            if exists:
                exists.cpi = row["cpi"]
                exists.interest_rate = row["interest_rate"]
            else:
                db.add(MacroData(**row))

    def compute_dq(self, db: Session, ticker: Ticker) -> None:
        prices = db.query(PriceData).filter(PriceData.ticker_id == ticker.id).all()
        if not prices:
            return

        total = len(prices)
        complete = sum(
            1
            for p in prices
            if p.open is not None and p.high is not None and p.low is not None and p.close is not None and p.volume is not None
        )
        consistent = sum(1 for p in prices if p.low is None or p.high is None or p.low <= p.high)
        timeliness = sum(1 for p in prices if p.date >= (datetime.utcnow().date() - pd.Timedelta(days=3)))

        completeness_score = complete / total
        consistency_score = consistent / total
        timeliness_score = timeliness / total
        overall = float(np.mean([completeness_score, consistency_score, timeliness_score]))

        today = datetime.utcnow().date()
        m = db.query(DQMetrics).filter(and_(DQMetrics.ticker_id == ticker.id, DQMetrics.date == today)).one_or_none()
        if m:
            m.completeness_score = completeness_score
            m.consistency_score = consistency_score
            m.timeliness_score = timeliness_score
            m.overall_score = overall
        else:
            db.add(
                DQMetrics(
                    date=today,
                    ticker_id=ticker.id,
                    completeness_score=completeness_score,
                    consistency_score=consistency_score,
                    timeliness_score=timeliness_score,
                    overall_score=overall,
                )
            )

    def compute_features(self, db: Session, tickers: list[Ticker]) -> None:
        macro_df = pd.read_sql(db.query(MacroData).statement, db.bind)
        if not macro_df.empty:
            macro_df["date"] = pd.to_datetime(macro_df["date"]).dt.date
            macro_df = macro_df.sort_values("date")
            macro_df["cpi_delta"] = macro_df["cpi"].pct_change(fill_method=None).fillna(0.0)
            macro_df["interest_rate_delta"] = macro_df["interest_rate"].diff().fillna(0.0)

        for ticker in tickers:
            price_df = pd.read_sql(
                db.query(PriceData).filter(PriceData.ticker_id == ticker.id).statement,
                db.bind,
            )
            if price_df.empty:
                continue

            price_df["date"] = pd.to_datetime(price_df["date"]).dt.date
            price_df = price_df.sort_values("date")

            price_df["return_1d"] = price_df["close"].pct_change()
            price_df["return_7d"] = price_df["close"].pct_change(7)
            price_df["volatility_14d"] = price_df["close"].pct_change().rolling(14).std()
            price_df["ma_20"] = price_df["close"].rolling(20).mean()
            price_df["ma_50"] = price_df["close"].rolling(50).mean()
            price_df["rsi"] = self._rsi(price_df["close"], window=14)
            vol_ma20 = price_df["volume"].rolling(20).mean()
            price_df["volume_spike_pct"] = (price_df["volume"] - vol_ma20) / vol_ma20
            price_df["target_up_7d"] = (price_df["close"].shift(-7) > price_df["close"]).astype(float)

            news_df = pd.read_sql(
                db.query(NewsData).filter(NewsData.ticker_id == ticker.id).statement,
                db.bind,
            )
            if not news_df.empty:
                news_df["date"] = pd.to_datetime(news_df["published_at"]).dt.date
                news_df = (
                    news_df.groupby("date", as_index=False)["sentiment"]
                    .agg(["mean", "count"])
                    .reset_index()
                    .rename(columns={"mean": "news_sentiment_avg", "count": "news_mention_count"})
                )

            feat = price_df[["date", "return_1d", "return_7d", "volatility_14d", "ma_20", "ma_50", "rsi", "volume_spike_pct", "target_up_7d"]].copy()
            if not news_df.empty:
                feat = feat.merge(news_df[["date", "news_sentiment_avg", "news_mention_count"]], on="date", how="left")
            else:
                feat["news_sentiment_avg"] = 0.0
                feat["news_mention_count"] = 0.0

            if not macro_df.empty:
                feat = feat.merge(macro_df[["date", "cpi_delta", "interest_rate_delta"]], on="date", how="left")
            else:
                feat["cpi_delta"] = 0.0
                feat["interest_rate_delta"] = 0.0

            feat = feat.fillna(0.0)
            for _, row in feat.iterrows():
                existing = (
                    db.query(FeaturesDaily)
                    .filter(and_(FeaturesDaily.ticker_id == ticker.id, FeaturesDaily.date == row["date"]))
                    .one_or_none()
                )
                payload = {
                    "return_1d": float(row["return_1d"]),
                    "return_7d": float(row["return_7d"]),
                    "volatility_14d": float(row["volatility_14d"]),
                    "ma_20": float(row["ma_20"]),
                    "ma_50": float(row["ma_50"]),
                    "rsi": float(row["rsi"]),
                    "volume_spike_pct": float(row["volume_spike_pct"]),
                    "news_sentiment_avg": float(row["news_sentiment_avg"]),
                    "cpi_delta": float(row["cpi_delta"]),
                    "interest_rate_delta": float(row["interest_rate_delta"]),
                    "target_up_7d": int(row["target_up_7d"]),
                }
                if existing:
                    for key, value in payload.items():
                        setattr(existing, key, value)
                else:
                    db.add(FeaturesDaily(ticker_id=ticker.id, date=row["date"], **payload))

    def predict_ticker(self, db: Session, symbol: str) -> dict:
        ticker = db.query(Ticker).filter(Ticker.symbol == symbol).one_or_none()
        if ticker is None:
            raise ValueError(f"Ticker {symbol} not found")

        latest = (
            db.query(FeaturesDaily)
            .filter(FeaturesDaily.ticker_id == ticker.id)
            .order_by(desc(FeaturesDaily.date))
            .first()
        )
        if latest is None:
            raise ValueError("No features available for ticker")

        row = pd.Series(
            {
                "return_1d": latest.return_1d,
                "return_7d": latest.return_7d,
                "volatility_14d": latest.volatility_14d,
                "ma_20": latest.ma_20,
                "ma_50": latest.ma_50,
                "rsi": latest.rsi,
                "volume_spike_pct": latest.volume_spike_pct,
                "news_sentiment_avg": latest.news_sentiment_avg,
                "cpi_delta": latest.cpi_delta,
                "interest_rate_delta": latest.interest_rate_delta,
            }
        )

        prob, confidence, model_version, fi = self.model.predict(row)
        pred = Prediction(
            ticker_id=ticker.id,
            probability_up=prob,
            confidence=confidence,
            model_version=model_version,
        )
        db.add(pred)
        db.commit()
        db.refresh(pred)

        return {
            "ticker": symbol,
            "probability_up": prob,
            "confidence": confidence,
            "model_version": model_version,
            "feature_importance": fi,
        }

    def _features_dataframe(self, db: Session) -> pd.DataFrame:
        df = pd.read_sql(db.query(FeaturesDaily).statement, db.bind)
        if df.empty:
            raise ValueError("No feature rows available for training.")
        df["date"] = pd.to_datetime(df["date"])
        return df

    @staticmethod
    def _rsi(series: pd.Series, window: int = 14) -> pd.Series:
        delta = series.diff()
        up = delta.clip(lower=0)
        down = -delta.clip(upper=0)
        ma_up = up.rolling(window=window).mean()
        ma_down = down.rolling(window=window).mean()
        rs = ma_up / (ma_down.replace(0, np.nan))
        return (100 - (100 / (1 + rs))).fillna(50.0)
