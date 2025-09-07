import time
import logging
from datetime import datetime, timezone
from googleapiclient.discovery import build
import requests
from pytrends.request import TrendReq
from app.config import settings
from app.db import SessionLocal, Workflow

logger = logging.getLogger(__name__)

# -------------------------
# YouTube
# -------------------------
def discover_youtube_and_store(max_per_query=None):
    if not settings.YT_API_KEY:
        raise RuntimeError("YouTube API key not configured in .env (YT_API_KEY).")

    max_per_query = max_per_query or settings.MAX_YT_PER_QUERY
    youtube = build("youtube", "v3", developerKey=settings.YT_API_KEY)
    db = SessionLocal()

    for q in settings.yt_queries_list:
        next_token = None
        total_fetched = 0
        while total_fetched < max_per_query:
            resp = youtube.search().list(
                q=q,
                part="id,snippet",
                type="video",
                maxResults=min(50, max_per_query - total_fetched),
                pageToken=next_token
            ).execute()

            items = resp.get("items", [])
            video_ids = [it["id"]["videoId"] for it in items if it.get("id", {}).get("videoId")]
            if not video_ids:
                break

            stats_resp = youtube.videos().list(part="statistics,snippet", id=",".join(video_ids)).execute()
            for it in stats_resp.get("items", []):
                vid = it.get("id")
                snippet = it.get("snippet", {})
                stats = it.get("statistics", {})

                title = snippet.get("title", "")
                views = int(stats.get("viewCount", 0))
                likes = int(stats.get("likeCount", 0)) if "likeCount" in stats else 0
                comments = int(stats.get("commentCount", 0)) if "commentCount" in stats else 0

                metrics = {
                    "views": views,
                    "likes": likes,
                    "comments": comments,
                    "like_to_view_ratio": round(likes / views, 6) if views else 0,
                    "comment_to_view_ratio": round(comments / views, 6) if views else 0
                }

                score = views * 0.6 + likes * 3 + comments * 10
                source_url = f"https://www.youtube.com/watch?v={vid}"
                now = datetime.now(timezone.utc)

                existing = db.query(Workflow).filter(
                    Workflow.source_id == vid, Workflow.platform == "YouTube"
                ).first()

                if existing:
                    existing.workflow = title
                    existing.popularity_metrics = metrics
                    existing.score = score
                    existing.source_url = source_url
                    existing.fetched_at = now
                else:
                    wf = Workflow(
                        workflow=title,
                        platform="YouTube",
                        country="global",
                        popularity_metrics=metrics,
                        score=score,
                        source_id=vid,
                        source_url=source_url,
                        fetched_at=now
                    )
                    db.add(wf)

            db.commit()
            total_fetched += len(video_ids)
            next_token = resp.get("nextPageToken")
            if not next_token:
                break
            time.sleep(1)

    db.close()


# -------------------------
# Reddit
# -------------------------
def discover_reddit_and_store(max_posts_per_query=None):
    max_posts_per_query = max_posts_per_query or settings.REDDIT_SEARCH_LIMIT
    db = SessionLocal()
    headers = {"User-Agent": "n8n-popularity-bot/0.1 (by your_email@example.com)"}

    for q in settings.yt_queries_list:
        params = {"q": q, "limit": max_posts_per_query, "sort": "relevance", "t": "year"}
        try:
            r = requests.get("https://www.reddit.com/search.json", params=params, headers=headers, timeout=15)
            r.raise_for_status()
            j = r.json()
            posts = j.get("data", {}).get("children", [])[:max_posts_per_query]
            for p in posts:
                data = p.get("data", {})
                post_id = data.get("id")
                title = data.get("title", "")
                subreddit = data.get("subreddit", "")
                score = data.get("score", 0)
                num_comments = data.get("num_comments", 0)
                permalink = data.get("permalink")
                url = f"https://www.reddit.com{permalink}" if permalink else data.get("url")

                metrics = {
                    "score": score,
                    "num_comments": num_comments,
                    "subreddit": subreddit
                }
                composite = score * 1.0 + num_comments * 5.0
                now = datetime.now(timezone.utc)

                existing = db.query(Workflow).filter(
                    Workflow.source_id == post_id, Workflow.platform == "Reddit"
                ).first()

                if existing:
                    existing.workflow = title
                    existing.popularity_metrics = metrics
                    existing.score = composite
                    existing.source_url = url
                    existing.fetched_at = now
                else:
                    wf = Workflow(
                        workflow=title,
                        platform="Reddit",
                        country="global",
                        popularity_metrics=metrics,
                        score=composite,
                        source_id=post_id,
                        source_url=url,
                        fetched_at=now
                    )
                    db.add(wf)

            db.commit()
            time.sleep(1)

        except Exception as e:
            logger.exception("Reddit fetch error for query '%s': %s", q, e)

    db.close()


# -------------------------
# Google Trends
# -------------------------
# -------------------------
# PyTrends: Google Trends per country for keywords
# -------------------------
# -------------------------
# PyTrends: Google Trends per country for keywords
# -------------------------
def discover_trends_and_store():
    geo_list = ["US", "IN"]   # fixed segmentation: United States + India
    pytrends = TrendReq(timeout=(10, 25))
    db = SessionLocal()

    for kw in settings.yt_queries_list:
        for geo in geo_list:
            try:
                # First attempt: last 60 days
                try:
                    pytrends.build_payload([kw], timeframe="now 60-d", geo=geo)
                    interest = pytrends.interest_over_time()
                except Exception:
                    logger.warning("Retrying with 'today 3-m' for %s (%s)", kw, geo)
                    pytrends.build_payload([kw], timeframe="today 3-m", geo=geo)
                    interest = pytrends.interest_over_time()

                if interest.empty:
                    rel = 0
                    timeseries = []
                else:
                    timeseries = interest[kw].fillna(0).tolist()
                    rel = int(interest[kw].dropna().iloc[-1]) if not interest[kw].dropna().empty else 0

                metrics = {
                    "keyword": kw,
                    "country": geo,       # <- segmentation included in metrics
                    "relative_trend": rel,
                    "trend_points": timeseries
                }
                score = rel * 100.0
                title = f"{kw} (search interest in {geo})"
                source_id = f"trend::{kw}::{geo}"
                now = datetime.now(timezone.utc)

                existing = db.query(Workflow).filter(
                    Workflow.source_id == source_id, Workflow.platform == "Google"
                ).first()
                if existing:
                    existing.popularity_metrics = metrics
                    existing.score = score
                    existing.fetched_at = now
                else:
                    wf = Workflow(
                        workflow=title,
                        platform="Google",
                        country=geo,       # <- stored in column for easy filtering
                        popularity_metrics=metrics,
                        score=score,
                        source_id=source_id,
                        source_url=None,
                        fetched_at=now,
                    )
                    db.add(wf)
                db.commit()
                time.sleep(0.5)

            except Exception as e:
                logger.exception("pytrends error for %s %s: %s", kw, geo, e)

    db.close()


