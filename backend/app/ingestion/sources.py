from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Any

import finnhub
import numpy as np
import pandas as pd
import requests
import yfinance as yf
from fredapi import Fred

from app.core.config import settings


POSITIVE_WORDS = {"beat", "growth", "surge", "bull", "up", "gain", "strong", "record"}
NEGATIVE_WORDS = {"miss", "drop", "bear", "down", "loss", "weak", "lawsuit", "risk"}


@dataclass
class CanonicalPricePoint:
    date: date
    open: float
    high: float
    low: float
    close: float
    adjusted_close: float
    volume: float


class MarketIngestion:
    def fetch_yahoo(self, ticker: str, days: int = 240) -> list[CanonicalPricePoint]:
        try:
            df = yf.download(ticker, period=f"{days}d", interval="1d", auto_adjust=False, progress=False, threads=False)
        except Exception:  # noqa: BLE001
            df = pd.DataFrame()
        if df.empty:
            try:
                df = yf.Ticker(ticker).history(period=f"{days}d", interval="1d", auto_adjust=False)
            except Exception:  # noqa: BLE001
                return []
        if df.empty:
            return []
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = [str(col[0]) for col in df.columns]
        df = df.reset_index()

        date_col = "Date" if "Date" in df.columns else ("Datetime" if "Datetime" in df.columns else df.columns[0])

        def _to_float(val: Any, default: float = np.nan) -> float:
            try:
                if pd.isna(val):
                    return float(default)
                return float(val)
            except Exception:  # noqa: BLE001
                return float(default)

        out: list[CanonicalPricePoint] = []
        for _, row in df.iterrows():
            out.append(
                CanonicalPricePoint(
                    date=pd.to_datetime(row[date_col]).date(),
                    open=_to_float(row.get("Open", np.nan)),
                    high=_to_float(row.get("High", np.nan)),
                    low=_to_float(row.get("Low", np.nan)),
                    close=_to_float(row.get("Close", np.nan)),
                    adjusted_close=_to_float(row.get("Adj Close", row.get("Close", np.nan))),
                    volume=_to_float(row.get("Volume", 0.0), 0.0),
                )
            )
        return out

    def fetch_alpha_vantage(self, ticker: str) -> list[CanonicalPricePoint]:
        if not settings.alpha_vantage_api_key:
            return []
        url = "https://www.alphavantage.co/query"
        params = {
            "function": "TIME_SERIES_DAILY_ADJUSTED",
            "symbol": ticker,
            "outputsize": "compact",
            "apikey": settings.alpha_vantage_api_key,
        }
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        payload = response.json()
        series = payload.get("Time Series (Daily)", {})
        out: list[CanonicalPricePoint] = []
        for raw_date, values in series.items():
            out.append(
                CanonicalPricePoint(
                    date=datetime.strptime(raw_date, "%Y-%m-%d").date(),
                    open=float(values.get("1. open", 0.0)),
                    high=float(values.get("2. high", 0.0)),
                    low=float(values.get("3. low", 0.0)),
                    close=float(values.get("4. close", 0.0)),
                    adjusted_close=float(values.get("5. adjusted close", values.get("4. close", 0.0))),
                    volume=float(values.get("6. volume", 0.0)),
                )
            )
        return out


class NewsIngestion:
    def __init__(self) -> None:
        self.client = finnhub.Client(api_key=settings.finnhub_api_key) if settings.finnhub_api_key else None

    def fetch_news(self, ticker: str, days: int = 30) -> list[dict[str, Any]]:
        if not self.client:
            return []
        today = date.today()
        start = today - timedelta(days=days)
        rows = self.client.company_news(ticker, _from=start.isoformat(), to=today.isoformat())
        normalized: list[dict[str, Any]] = []
        for item in rows:
            text = f"{item.get('headline', '')} {item.get('summary', '')}".lower()
            sentiment = self._score_text(text)
            normalized.append(
                {
                    "headline": item.get("headline", ""),
                    "summary": item.get("summary"),
                    "sentiment": sentiment,
                    "published_at": datetime.fromtimestamp(item.get("datetime", 0), tz=timezone.utc),
                    "url": item.get("url"),
                }
            )
        return normalized

    @staticmethod
    def _score_text(text: str) -> float:
        tokens = set(text.split())
        pos = len(tokens & POSITIVE_WORDS)
        neg = len(tokens & NEGATIVE_WORDS)
        denom = max(pos + neg, 1)
        return float((pos - neg) / denom)


class MacroIngestion:
    def __init__(self) -> None:
        self.client = Fred(api_key=settings.fred_api_key) if settings.fred_api_key else None

    def fetch_macro(self, days: int = 365) -> list[dict[str, Any]]:
        if not self.client:
            return []
        start = date.today() - timedelta(days=days)
        cpi = self.client.get_series("CPIAUCSL", observation_start=start)
        rates = self.client.get_series("FEDFUNDS", observation_start=start)

        cpi_daily = cpi.resample("D").ffill()
        rate_daily = rates.resample("D").ffill()
        idx = cpi_daily.index.union(rate_daily.index)

        rows: list[dict[str, Any]] = []
        for ts in idx:
            cpi_val = float(cpi_daily.get(ts, np.nan)) if ts in cpi_daily.index else None
            rate_val = float(rate_daily.get(ts, np.nan)) if ts in rate_daily.index else None
            rows.append(
                {
                    "date": pd.to_datetime(ts).date(),
                    "cpi": None if cpi_val is None or np.isnan(cpi_val) else cpi_val,
                    "interest_rate": None if rate_val is None or np.isnan(rate_val) else rate_val,
                }
            )
        return rows
