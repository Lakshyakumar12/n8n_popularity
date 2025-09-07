# app/scheduler.py
import logging
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from fastapi import APIRouter
from app.config import settings
from app.fetchers import discover_youtube_and_store, discover_reddit_and_store, discover_trends_and_store

router = APIRouter()
logger = logging.getLogger(__name__)

@router.post("/run-now")
async def run_now():
    """Manually trigger workflow discovery (instead of waiting for cron)."""
    run_full_discovery()
    return {"status": "Job executed manually"}


def run_full_discovery():
    """Run all discovery jobs in sequence (YT, Reddit, Trends)."""
    logger.info("Starting full discovery job")
    try:
        discover_youtube_and_store()
    except Exception as e:
        logger.exception("YouTube discovery error: %s", e)
    try:
        discover_reddit_and_store()
    except Exception as e:
        logger.exception("Reddit discovery error: %s", e)
    try:
        discover_trends_and_store()
    except Exception as e:
        logger.exception("Trends discovery error: %s", e)
    logger.info("Finished full discovery job")


def start_scheduler(app):
    scheduler = BackgroundScheduler()
    try:
        trigger = CronTrigger.from_crontab(settings.SCHEDULE_CRON)
    except Exception:
        trigger = CronTrigger(hour=2, minute=0)  # default daily at 2AM
    scheduler.add_job(run_full_discovery, trigger=trigger,
                      id="daily_full_discovery", replace_existing=True)
    scheduler.start()
    app.state.scheduler = scheduler
    logger.info("Scheduler started with cron: %s", settings.SCHEDULE_CRON)
