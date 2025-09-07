# app/db.py
from sqlalchemy import (
    create_engine, Column, Integer, String, JSON, Float, DateTime, func, Text
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from app.config import settings
from typing import List, Dict, Any

# Database setup
connect_args = {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(settings.DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# ORM model
class Workflow(Base):
    __tablename__ = "workflows"

    id = Column(Integer, primary_key=True, index=True)
    workflow = Column(String, index=True)
    platform = Column(String, index=True)        # YouTube | Reddit | Google
    country = Column(String, index=True)         # US | IN | global etc.
    popularity_metrics = Column(JSON)            # stores numeric evidence
    score = Column(Float, index=True)            # composite ranking score
    source_id = Column(String, index=True)       # e.g., youtube video id or reddit post id or trend id
    source_url = Column(Text, nullable=True)     # permalink if applicable
    fetched_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    created_at = Column(DateTime(timezone=True), server_default=func.now())


# Initialize DB
def init_db():
    Base.metadata.create_all(bind=engine)
    print("[DB] Database initialized ✅")


# Dependency for FastAPI routes
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Save multiple workflows
def save_workflows(workflows: List[Dict[str, Any]]):
    if not workflows:
        print("[DB] No workflows to save.")
        return

    db: Session = SessionLocal()
    try:
        for wf in workflows:
            workflow = Workflow(
                workflow=wf.get("workflow"),
                platform=wf.get("platform"),
                country=wf.get("country", "global"),
                popularity_metrics=wf.get("popularity_metrics"),
                score=wf.get("score", 0.0),
                source_id=wf.get("source_id"),
                source_url=wf.get("source_url"),
            )
            db.add(workflow)
        db.commit()
        print(f"[DB] Saved {len(workflows)} workflows.")
    except Exception as e:
        db.rollback()
        print(f"[DB] Error while saving workflows: {e}")
    finally:
        db.close()


# Fetch latest workflows
def get_workflows(limit: int = 50) -> List[Dict[str, Any]]:
    db: Session = SessionLocal()
    try:
        rows = db.query(Workflow).order_by(Workflow.created_at.desc()).limit(limit).all()
        results = []
        for r in rows:
            results.append({
                "workflow": r.workflow,
                "platform": r.platform,
                "country": r.country,
                "popularity_metrics": r.popularity_metrics,
                "score": r.score,
                "source_id": r.source_id,
                "source_url": r.source_url,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            })
        return results
    finally:
        db.close()
