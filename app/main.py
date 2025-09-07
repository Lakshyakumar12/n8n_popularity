# app/main.py
import logging
from fastapi import FastAPI, Query
from typing import Optional
from app.db import init_db, SessionLocal, Workflow
from app.config import settings
from app.scheduler import start_scheduler, run_full_discovery

logging.basicConfig(level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO))
logger = logging.getLogger("n8n_popularity")

app = FastAPI(title="n8n Workflow Popularity API")
from . import scheduler
app.include_router(scheduler.router)

@app.on_event("startup")
def startup():
    init_db()
    start_scheduler(app)
    logger.info("App startup complete. SAMPLE_MODE=%s", settings.SAMPLE_MODE)

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/workflows")
def list_workflows(platform: Optional[str] = Query(None), country: Optional[str] = Query(None), limit: int = 100, offset: int = 0):
    db = SessionLocal()
    q = db.query(Workflow)
    if platform:
        q = q.filter(Workflow.platform == platform)
    if country:
        q = q.filter(Workflow.country == country)
    q = q.order_by(Workflow.score.desc()).limit(limit).offset(offset)
    results = []
    for w in q.all():
        results.append({
            "workflow": w.workflow,
            "platform": w.platform,
            "popularity_metrics": w.popularity_metrics,
            "country": w.country,
            "score": w.score,
            "source_id": w.source_id,
            "source_url": w.source_url,
            "fetched_at": w.fetched_at.isoformat() if w.fetched_at else None
        })
    db.close()
    return {"count": len(results), "results": results}

@app.get("/export.json")
def export_all():
    db = SessionLocal()
    all_items = db.query(Workflow).order_by(Workflow.score.desc()).all()
    out = []
    for w in all_items:
        out.append({
            "workflow": w.workflow,
            "platform": w.platform,
            "popularity_metrics": w.popularity_metrics,
            "country": w.country,
            "score": w.score,
            "source_id": w.source_id,
            "source_url": w.source_url,
            "fetched_at": w.fetched_at.isoformat() if w.fetched_at else None
        })
    db.close()
    return out

@app.post("/trigger-fetch")
def trigger_fetch():
    run_full_discovery()
    return {"status": "fetch triggered"}
