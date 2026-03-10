"""initial

Revision ID: 0001_initial
Revises:
Create Date: 2026-03-10
"""

from alembic import op
import sqlalchemy as sa


revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "tickers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("symbol", sa.String(length=20), nullable=False, unique=True),
        sa.Column("name", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )

    op.create_table(
        "price_data",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("ticker_id", sa.Integer(), sa.ForeignKey("tickers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("source", sa.String(length=50), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("open", sa.Float(), nullable=True),
        sa.Column("high", sa.Float(), nullable=True),
        sa.Column("low", sa.Float(), nullable=True),
        sa.Column("close", sa.Float(), nullable=True),
        sa.Column("adjusted_close", sa.Float(), nullable=True),
        sa.Column("volume", sa.Float(), nullable=True),
        sa.Column("conflict_score", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("ticker_id", "date", name="uq_price_ticker_date"),
    )

    op.create_table(
        "news_data",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("ticker_id", sa.Integer(), sa.ForeignKey("tickers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("source", sa.String(length=50), nullable=False),
        sa.Column("headline", sa.String(length=500), nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("sentiment", sa.Float(), nullable=True),
        sa.Column("published_at", sa.DateTime(), nullable=False),
        sa.Column("url", sa.String(length=1000), nullable=True),
    )

    op.create_table(
        "macro_data",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("cpi", sa.Float(), nullable=True),
        sa.Column("interest_rate", sa.Float(), nullable=True),
        sa.UniqueConstraint("date", name="uq_macro_date"),
    )

    op.create_table(
        "features_daily",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("ticker_id", sa.Integer(), sa.ForeignKey("tickers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("return_1d", sa.Float(), nullable=True),
        sa.Column("return_7d", sa.Float(), nullable=True),
        sa.Column("volatility_14d", sa.Float(), nullable=True),
        sa.Column("ma_20", sa.Float(), nullable=True),
        sa.Column("ma_50", sa.Float(), nullable=True),
        sa.Column("rsi", sa.Float(), nullable=True),
        sa.Column("volume_spike_pct", sa.Float(), nullable=True),
        sa.Column("news_sentiment_avg", sa.Float(), nullable=True),
        sa.Column("cpi_delta", sa.Float(), nullable=True),
        sa.Column("interest_rate_delta", sa.Float(), nullable=True),
        sa.Column("target_up_7d", sa.Integer(), nullable=True),
        sa.UniqueConstraint("ticker_id", "date", name="uq_features_ticker_date"),
    )

    op.create_table(
        "predictions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("ticker_id", sa.Integer(), sa.ForeignKey("tickers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("prediction_date", sa.DateTime(), nullable=False),
        sa.Column("probability_up", sa.Float(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("model_version", sa.String(length=100), nullable=False),
    )

    op.create_table(
        "dq_metrics",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("ticker_id", sa.Integer(), sa.ForeignKey("tickers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("completeness_score", sa.Float(), nullable=False),
        sa.Column("consistency_score", sa.Float(), nullable=False),
        sa.Column("timeliness_score", sa.Float(), nullable=False),
        sa.Column("overall_score", sa.Float(), nullable=False),
    )

    op.create_table(
        "conflict_log",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("ticker_id", sa.Integer(), sa.ForeignKey("tickers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("source_a", sa.String(length=50), nullable=False),
        sa.Column("source_b", sa.String(length=50), nullable=False),
        sa.Column("value_a", sa.Float(), nullable=False),
        sa.Column("value_b", sa.Float(), nullable=False),
        sa.Column("variance_pct", sa.Float(), nullable=False),
        sa.Column("resolution", sa.String(length=100), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("conflict_log")
    op.drop_table("dq_metrics")
    op.drop_table("predictions")
    op.drop_table("features_daily")
    op.drop_table("macro_data")
    op.drop_table("news_data")
    op.drop_table("price_data")
    op.drop_table("tickers")
