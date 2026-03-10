from apscheduler.schedulers.background import BackgroundScheduler

from app.core.config import settings
from app.db.session import SessionLocal
from app.services.pipeline import PipelineService

scheduler = BackgroundScheduler()


def hourly_pipeline_job() -> None:
    db = SessionLocal()
    try:
        pipeline = PipelineService()
        symbols = [s.strip().upper() for s in settings.default_tickers.split(",") if s.strip()]
        pipeline.run_full_pipeline(db, symbols)
    finally:
        db.close()


def start_scheduler() -> None:
    if not settings.scheduler_enabled:
        return
    if scheduler.running:
        return
    scheduler.add_job(hourly_pipeline_job, "interval", hours=1, id="hourly_pipeline", replace_existing=True)
    scheduler.start()


def stop_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
