# Real-Time Multi-Source Stock Prediction Dashboard

Production-style end-to-end system for ingesting heterogeneous market/news/social/macro data, harmonizing schemas, engineering features, training a 7-day directional stock model, and serving predictions in a React dashboard.

## Stack

- Backend: FastAPI, SQLAlchemy, PostgreSQL, APScheduler, Pandas, scikit-learn, XGBoost
- Frontend: React, TypeScript, Vite, TailwindCSS, Recharts
- Infra: Docker, Docker Compose

## Project Structure

- `/backend`: API, ingestion/harmonization, feature pipeline, model training, scheduler, Alembic migration
- `/frontend`: dashboard UI and API client
- `/infra/docker-compose.yml`: containers and wiring

## Required Environment Variables

Copy examples and set API keys:

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

Optional keys (recommended for full ingestion):

- `ALPHA_VANTAGE_API_KEY`
- `FINNHUB_API_KEY`
- `FRED_API_KEY`

## Run

From repository root:

```bash
docker compose up --build
```

App endpoints:

- Backend API: `http://localhost:8000`
- API docs: `http://localhost:8000/docs`
- Frontend dashboard: `http://localhost:5173`

## Core Endpoints

- `GET /tickers`
- `GET /prices?ticker=AAPL`
- `GET /news?ticker=AAPL`
- `GET /sentiment?ticker=AAPL`
- `GET /macro`
- `POST /predict?ticker=AAPL`
- `POST /pipeline/run`

## Pipeline Logic

1. Ingest from Yahoo + Alpha Vantage + Finnhub + FRED
2. Harmonize market schema and resolve cross-source conflicts
3. Persist canonical data into PostgreSQL
4. Compute daily features (price, volume, sentiment, macro)
5. Train LR and XGBoost with walk-forward validation
6. Persist best model to `backend/app/ml/model.pkl`
7. Serve predictions and feature importances
8. Run hourly retraining via APScheduler

## Notes

- If external API keys are missing, related sources are skipped.
- `Base.metadata.create_all` runs at startup for developer convenience; Alembic migration is also included and executed in container startup.

# stock
