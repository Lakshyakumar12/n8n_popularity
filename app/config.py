# app/config.py
from pydantic import BaseSettings
from typing import List, Optional

class Settings(BaseSettings):
    # YouTube
    YT_API_KEY: Optional[str] = None
    YT_SEARCH_QUERIES: Optional[str] = "n8n workflow, n8n integration, n8n tutorial"
    MAX_YT_PER_QUERY: int = 10

    # Pytrends
    PYTRENDS_TIMEOUT: int = 10

    # Reddit (public endpoints) - no API key required
    REDDIT_SEARCH_LIMIT: int = 50

    # DB
    DATABASE_URL: str = "sqlite:///./workflows.db"

    
    SCHEDULE_CRON: str = "0 2 * * *"  # daily at 02:00 server time

    # Operation
    SAMPLE_MODE: bool = False
    LOG_LEVEL: str = "INFO"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

    @property
    def yt_queries_list(self) -> List[str]:
        return [q.strip() for q in (self.YT_SEARCH_QUERIES or "").split(",") if q.strip()]

settings = Settings()
