# n8n Workflow Popularity Tracker

A system to track and rank n8n workflows based on popularity across **YouTube**, **Reddit**, and **Google Trends**.

---

## Features

- Fetch workflows from **YouTube**, **Reddit**, and **Google Trends**.
- Store workflows in a **database** with metrics and scores.
- Daily automatic updates using a **scheduler**.
- **FastAPI** endpoints to query and export workflows.
- Country segmentation for Google Trends (US & India).

---

## Data Sources & Scoring

1. **YouTube**
   - Metrics: views, likes, comments
   - Score formula: `views * 0.6 + likes * 3 + comments * 10`

2. **Reddit**
   - Metrics: upvotes, comments, subreddit
   - Score formula: `upvotes + 5 * comments`

3. **Google Trends**
   - Metrics: trend value and historical trend points
   - Score formula: `trend value * 100`

---

## Database

- Table: `workflows`
- Columns:  
  `workflow`, `platform`, `country`, `popularity_metrics`, `score`, `source_id`, `source_url`, `fetched_at`, `updated_at`
- Unique workflow per `source_id`
- SQLite database by default (`workflows.db`)

---

## Installation

```bash
# Clone repository
git clone <repo-url>
cd n8n_popularity

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt
```

---

## Configuration

Create a `.env` file:

```env
SAMPLE_MODE=False
DATABASE_URL=sqlite:///./workflows.db

YT_API_KEY=YOUR_YOUTUBE_API_KEY
YT_SEARCH_QUERIES=n8n workflow,n8n integration,n8n tutorial
MAX_YT_PER_QUERY=10

REDDIT_SEARCH_LIMIT=50
PYTRENDS_TIMEOUT=10
SCHEDULE_CRON=0 2 * * *
```

---

## Running the App

```bash
# Start FastAPI server
uvicorn app.main:app --reload
```

- API docs available at: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

---

## API Endpoints

1. **GET /health**
   - Returns API status: `{"status": "ok"}`

2. **GET /workflows**
   - List workflows
   - Query parameters:  
     - `platform` (YouTube/Reddit/Google)  
     - `country` (US/IN/global)  
     - `limit` (number of workflows, default 100)  
     - `offset` (default 0)

3. **GET /export.json**
   - Export all workflows as JSON

4. **POST /trigger-fetch**
   - Manually fetch workflows from all sources

5. **POST /run-now**
   - Manually run the scheduled discovery job

---

## Resetting Databases

```bash
python reset_db.py
```

- Deletes all existing workflows and recreates the database tables.

---

