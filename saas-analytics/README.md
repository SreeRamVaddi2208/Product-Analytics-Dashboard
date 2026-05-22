# StreamView — OTT Analytics Dashboard

A production-grade analytics dashboard built for OTT/streaming platforms operating in the Indian market. Features a near real-time data pipeline that ingests content, subscriber, watch session, and payment data, transforms it with an incremental ETL engine, and serves KPIs through a FastAPI backend with a React + Chart.js frontend inspired by JioHotstar.

## Architecture

```
[React Frontend (Dark Theme)] → [Nginx Reverse Proxy] → [FastAPI Backend]
                                                              ↕
                                                   [PostgreSQL Data Warehouse]
                                                              ↕
                                         [Incremental ETL: APScheduler + Pandas]
                                                              ↕
                                                      [Source PostgreSQL]
                                                    (Content, Subscribers,
                                                  Watch Sessions, Payments,
                                                        App Events)

Real-time path:
  [Webhook POST] → [FastAPI] → [SSE Stream] → [LiveOps Page]
```

## Key Features

- **OTT-focused KPIs** — Watch hours, content performance, genre/language breakdown, device splits, geo-distribution, retention cohorts (D7/D30)
- **Revenue in INR** — MRR, ARR, ARPU, plan-level breakdown from actual payment records
- **Live Ops** — Concurrent viewers, live vs VOD watch hours, real-time SSE stream
- **Incremental ETL** — Watermark-based delta extraction (only new/updated rows each cycle)
- **Natural-language Insights** — Auto-generated observations about top genres, state leadership, live vs VOD balance, and payment health
- **Drill-down Navigation** — Click a state on the Audience page to filter Content by region
- **Hotstar-inspired Dark Theme** — Green accent, eco-friendly dark-mode-first design optimised for low bandwidth

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Node.js 18+ (for frontend development outside Docker)
- Python 3.11+ (for backend development outside Docker)

### 1. Clone and configure

```bash
cd saas-analytics
cp backend/.env.example backend/.env
# Edit backend/.env with your database credentials
```

### 2. Start with Docker Compose

```bash
docker compose up --build -d
```

This starts:
- **Source PostgreSQL** on `localhost:5433` (OTT seed data)
- **Warehouse PostgreSQL** on `localhost:5432`
- **FastAPI backend** on `localhost:8000`
- **React frontend** on `localhost:3000`

### 3. Run database migrations

```bash
docker compose exec backend alembic upgrade head
```

### 4. Create an API user

```bash
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "email": "admin@streamview.in", "password": "changeme"}'
```

### 5. Open the dashboard

Visit `http://localhost:3000` — Overview page auto-refreshes; the Live Ops page streams metrics in real time via SSE.

## API Endpoints

All `/api/kpi/*` endpoints require a JWT Bearer token.

### Authentication

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/auth/register` | Register new user |
| POST | `/api/auth/login` | Get JWT token |
| GET | `/api/auth/me` | Current user info |

### OTT KPIs

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/kpi/ott-summary` | Subscriber count, DAU, watch stats |
| GET | `/api/kpi/watch-time` | Daily watch hours (30d) |
| GET | `/api/kpi/content-performance` | Top 10 content by watch hours |
| GET | `/api/kpi/genre-breakdown` | Watch hours by genre |
| GET | `/api/kpi/language-split` | Viewers and hours by language |
| GET | `/api/kpi/geo-distribution` | Active subscribers by state |
| GET | `/api/kpi/plan-distribution` | Subscribers by plan |
| GET | `/api/kpi/device-split` | Watch hours by device |

### Revenue (INR)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/kpi/ott-revenue` | MRR, ARR, ARPU, failures |
| GET | `/api/kpi/ott-revenue-trend` | Monthly revenue trend (12 months) |
| GET | `/api/kpi/ott-plan-revenue` | Revenue breakdown by plan |
| GET | `/api/kpi/ott-churn` | Churn rate from subscriber data |

### Live Ops & Engagement

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/kpi/live-ops` | Concurrent viewers, live vs VOD stats |
| GET | `/api/kpi/live-ops/top-content` | Top content being watched now |
| GET | `/api/kpi/retention` | Cohort retention (D7/D30) |
| GET | `/api/kpi/insights` | Auto-generated natural-language insights |
| GET | `/api/stream/live-ops` | SSE stream for real-time live metrics |

### Drill-down (Filtered)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/kpi/content-performance-filtered?state=` | Content filtered by state |
| GET | `/api/kpi/genre-breakdown-filtered?state=` | Genre filtered by state |
| GET | `/api/kpi/language-split-filtered?state=` | Language filtered by state |

### Pipeline

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/pipeline/status` | Recent pipeline runs |
| GET | `/api/pipeline/health` | Pipeline health per source |
| POST | `/api/pipeline/webhook` | Receive real-time OTT events |
| GET | `/health` | Backend health check |

## ETL Pipeline

The incremental pipeline runs in-process via APScheduler:

- **OTT source** — polls every `POLL_INTERVAL_SECONDS` (default 10s)
- Extracts only rows where `updated_at > last_loaded_at` (watermark)
- Watermarks are stored in `analytics.etl_watermarks`
- Each run is audited in `analytics.pipeline_runs`

### Webhook Events

The webhook endpoint accepts three event kinds:

- `watch_session` — inserts directly into `fact_watch_sessions`
- `payment` — inserts directly into `fact_payments`
- `app_event` (default) — inserts into `fact_app_events`

## Data Model

### Source Tables (OTT)

| Table | Purpose |
|-------|---------|
| `content_catalog` | Movies, series, live content |
| `subscribers` | User profiles with plan, location, device |
| `watch_sessions` | Viewing activity with duration and completion |
| `app_events` | In-app behaviour (app_open, search, etc.) |
| `payments` | Transactions in INR (success/failed/refunded) |

### Warehouse (analytics schema)

| Table | Purpose |
|-------|---------|
| `dim_content` | Content dimension |
| `dim_subscribers` | Subscriber dimension |
| `fact_watch_sessions` | Watch session facts |
| `fact_app_events` | App event facts |
| `fact_payments` | Payment facts |
| `pipeline_runs` | ETL audit log |
| `etl_watermarks` | Incremental load watermarks |

## Running Tests

```bash
cd backend
pip install -r requirements.txt pytest
pytest tests/ -v
```

## AWS Deployment

### Architecture

```
[CloudFront CDN] → [S3 (React Build)]
        ↕
[Application Load Balancer]
        ↕
[ECS Fargate: FastAPI Container]
        ↕
[RDS PostgreSQL 15 (Multi-AZ)]
```

### Steps

1. Create an RDS PostgreSQL instance
2. Push Docker image to ECR
3. Deploy backend via ECS Fargate with ALB
4. Build frontend (`npm run build`) and deploy to S3 + CloudFront
5. Set environment variables via AWS Secrets Manager

## Project Structure

```
saas-analytics/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entry point
│   │   ├── config.py            # Pydantic settings
│   │   ├── database.py          # Async SQLAlchemy engine
│   │   ├── models/warehouse.py  # ORM models (OTT warehouse)
│   │   ├── routers/
│   │   │   ├── auth.py          # JWT authentication
│   │   │   ├── kpi.py           # OTT KPI endpoints
│   │   │   ├── pipeline.py      # Pipeline status/health
│   │   │   └── sse.py           # Server-Sent Events
│   │   ├── pipeline/
│   │   │   ├── scheduler.py     # Incremental ETL orchestrator
│   │   │   ├── extractor.py     # Data extraction (Postgres)
│   │   │   ├── transformer.py   # Data transformation (Pandas)
│   │   │   ├── loader.py        # Data loading (async upserts)
│   │   │   └── webhook_handler.py  # OTT webhook receiver
│   │   └── utils/               # Logger, exceptions
│   ├── migrations/              # Alembic migrations (001–004)
│   ├── tests/                   # pytest test suite
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── api/kpiClient.js     # Axios API client
│   │   ├── components/          # KPICard, Charts, TopNav, etc.
│   │   ├── pages/               # Overview, Content, Audience,
│   │   │                        #   Revenue, LiveOps, Pipeline, Login
│   │   ├── hooks/usePolling.js  # Auto-refresh hook
│   │   └── styles/dashboard.css # Hotstar-inspired dark theme
│   ├── package.json
│   └── Dockerfile
├── database/
│   └── init-source-db.sql       # OTT seed data
├── nginx/nginx.conf
├── docker-compose.yml           # Local development
├── docker-compose.prod.yml      # Production
└── README.md
```

## Tech Stack

| Layer | Technology | Why |
|-------|-----------|-----|
| Backend | Python 3.11, FastAPI | Async-first, high performance, auto-generated OpenAPI docs |
| ETL | Pandas, APScheduler | Powerful tabular transforms with scheduled execution |
| Database | PostgreSQL 15, SQLAlchemy, Alembic | Proven analytics engine with async ORM and migrations |
| Frontend | React 18, Chart.js | Component-based UI with rich charting |
| Real-time | Server-Sent Events (SSE) | Lightweight unidirectional streaming (no WebSocket overhead) |
| Auth | JWT (python-jose), bcrypt | Stateless authentication |
| Infra | Docker, Nginx | Containerised deployment with reverse proxy |

## License

MIT
