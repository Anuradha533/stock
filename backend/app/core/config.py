from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Real-Time Multi-Source Stock Prediction Dashboard"
    environment: str = "dev"

    database_url: str = "postgresql+psycopg2://postgres:postgres@db:5432/stocks"

    alpha_vantage_api_key: str | None = None
    finnhub_api_key: str | None = None
    fred_api_key: str | None = None

    trusted_price_source: str = "yahoo"
    price_conflict_threshold_pct: float = 0.01

    model_path: str = "app/ml/model.pkl"
    scheduler_enabled: bool = True

    default_tickers: str = "AAPL,MSFT,GOOGL,AMZN,NVDA"

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)


settings = Settings()
