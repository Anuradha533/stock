from datetime import datetime, timedelta

import math
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.models import DQMetrics, MacroData, NewsData, PriceData, Ticker
from app.schemas.api import MacroPoint, NewsItem, PredictResponse, PricePoint, SentimentPoint, TickerOut
from app.services.pipeline import PipelineService

router = APIRouter()


@router.get("/health")
def health() -> dict:
    return {"status": "ok", "service": settings.app_name}


@router.get("/tickers", response_model=list[TickerOut])
def get_tickers(db: Session = Depends(get_db)):
    rows = db.query(Ticker).order_by(Ticker.symbol).all()
    if rows:
        return rows
    symbols = [s.strip().upper() for s in settings.default_tickers.split(",") if s.strip()]
    for symbol in symbols:
        db.add(Ticker(symbol=symbol, name=symbol))
    db.commit()
    return db.query(Ticker).order_by(Ticker.symbol).all()


@router.get("/prices", response_model=list[PricePoint])
def get_prices(
    ticker: str = Query(..., description="Ticker symbol"),
    days: int = Query(180, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    t = db.query(Ticker).filter(Ticker.symbol == ticker.upper()).one_or_none()
    if t is None:
        raise HTTPException(status_code=404, detail="Ticker not found")

    start_date = datetime.utcnow().date() - timedelta(days=days)
    rows = (
        db.query(PriceData)
        .filter(PriceData.ticker_id == t.id, PriceData.date >= start_date)
        .order_by(PriceData.date)
        .all()
    )
    return rows


@router.get("/news", response_model=list[NewsItem])
def get_news(
    ticker: str = Query(...),
    limit: int = Query(30, ge=1, le=200),
    db: Session = Depends(get_db),
):
    t = db.query(Ticker).filter(Ticker.symbol == ticker.upper()).one_or_none()
    if t is None:
        raise HTTPException(status_code=404, detail="Ticker not found")
    rows = (
        db.query(NewsData)
        .filter(NewsData.ticker_id == t.id)
        .order_by(desc(NewsData.published_at))
        .limit(limit)
        .all()
    )
    return rows


@router.get("/sentiment", response_model=list[SentimentPoint])
def get_sentiment(
    ticker: str = Query(...),
    days: int = Query(90, ge=1, le=365),
    db: Session = Depends(get_db),
):
    t = db.query(Ticker).filter(Ticker.symbol == ticker.upper()).one_or_none()
    if t is None:
        raise HTTPException(status_code=404, detail="Ticker not found")

    start_date = datetime.utcnow().date() - timedelta(days=days)
    news_rows = (
        db.query(NewsData)
        .filter(NewsData.ticker_id == t.id, NewsData.published_at >= datetime.combine(start_date, datetime.min.time()))
        .order_by(NewsData.published_at)
        .all()
    )

    by_day: dict = {}
    for row in news_rows:
        d = row.published_at.date()
        if d not in by_day:
            by_day[d] = {"total": 0.0, "count": 0}
        by_day[d]["total"] += float(row.sentiment or 0.0)
        by_day[d]["count"] += 1

    return [
        {
            "date": d,
            "avg_sentiment": vals["total"] / vals["count"] if vals["count"] else 0.0,
            "mention_count": vals["count"],
        }
        for d, vals in sorted(by_day.items(), key=lambda x: x[0])
    ]


@router.get("/macro", response_model=list[MacroPoint])
def get_macro(days: int = Query(365, ge=7, le=3650), db: Session = Depends(get_db)):
    start_date = datetime.utcnow().date() - timedelta(days=days)
    rows = db.query(MacroData).filter(MacroData.date >= start_date).order_by(MacroData.date).all()
    out = []
    for row in rows:
        cpi = row.cpi
        rate = row.interest_rate
        if isinstance(cpi, float) and math.isnan(cpi):
            cpi = None
        if isinstance(rate, float) and math.isnan(rate):
            rate = None
        out.append({"date": row.date, "cpi": cpi, "interest_rate": rate})
    return out


@router.get("/dq")
def get_dq(
    ticker: str = Query(...),
    db: Session = Depends(get_db),
):
    t = db.query(Ticker).filter(Ticker.symbol == ticker.upper()).one_or_none()
    if t is None:
        raise HTTPException(status_code=404, detail="Ticker not found")

    latest = (
        db.query(DQMetrics)
        .filter(DQMetrics.ticker_id == t.id)
        .order_by(desc(DQMetrics.date))
        .first()
    )
    if not latest:
        return {"overall_score": 0.0, "completeness_score": 0.0, "consistency_score": 0.0, "timeliness_score": 0.0}

    return {
        "overall_score": latest.overall_score,
        "completeness_score": latest.completeness_score,
        "consistency_score": latest.consistency_score,
        "timeliness_score": latest.timeliness_score,
    }


@router.post("/predict", response_model=PredictResponse)
def predict(
    ticker: str = Query(...),
    db: Session = Depends(get_db),
):
    pipeline = PipelineService()
    try:
        result = pipeline.predict_ticker(db, ticker.upper())
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return result


@router.post("/pipeline/run")
def run_pipeline(
    tickers: list[str] | None = None,
    db: Session = Depends(get_db),
):
    symbols = tickers or [s.strip().upper() for s in settings.default_tickers.split(",") if s.strip()]
    pipeline = PipelineService()
    try:
        result = pipeline.run_full_pipeline(db, symbols)
    except Exception as exc:  # noqa: BLE001
        db.rollback()
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    status = "completed" if result.get("training_status") == "completed" else "partial"
    return {"status": status, **result}
