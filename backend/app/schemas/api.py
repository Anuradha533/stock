from datetime import date, datetime

from pydantic import BaseModel


class TickerOut(BaseModel):
    symbol: str
    name: str | None = None

    class Config:
        from_attributes = True


class PricePoint(BaseModel):
    date: date
    open: float | None = None
    high: float | None = None
    low: float | None = None
    close: float | None = None
    adjusted_close: float | None = None
    volume: float | None = None


class NewsItem(BaseModel):
    headline: str
    summary: str | None = None
    sentiment: float | None = None
    published_at: datetime
    url: str | None = None


class SentimentPoint(BaseModel):
    date: date
    avg_sentiment: float
    mention_count: int


class MacroPoint(BaseModel):
    date: date
    cpi: float | None = None
    interest_rate: float | None = None


class PredictResponse(BaseModel):
    ticker: str
    probability_up: float
    confidence: float
    model_version: str
    feature_importance: dict[str, float]
