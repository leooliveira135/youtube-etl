# YouTube ETL

Open-source ETL pipeline for YouTube data using **Python**, **Apache Airflow**, and **Airbyte**.

## Architecture

```mermaid
flowchart LR
    subgraph sources [Sources]
        YTData[YouTube Data API]
        YTAnalytics[YouTube Analytics API]
    end

    subgraph extract [Extract & Load]
        Python[Python Extractor]
        Airbyte[Airbyte Connectors]
    end

    subgraph warehouse [PostgreSQL Warehouse]
        Raw[(raw)]
        Staging[(staging)]
        Marts[(marts)]
    end

    subgraph orchestration [Orchestration]
        Airflow[Apache Airflow]
    end

    YTData --> Python
    YTData --> Airbyte
    YTAnalytics --> Airbyte
    Python --> Raw
    Airbyte --> Raw
    Raw --> Staging
    Staging --> Marts
    Airflow --> Python
    Airflow --> Airbyte
    Airflow --> Marts
```

### Layer responsibilities

| Layer | Tool | Role |
|-------|------|------|
| **Extract (custom)** | Python + YouTube Data API | Channel metadata, video stats, uploads pagination |
| **Extract (managed)** | Airbyte | YouTube Analytics reports, YouTube Data streams, OAuth handling |
| **Load** | PostgreSQL `raw` schema | Landing zone for both Python and Airbyte writes |
| **Transform** | Python SQL | `raw` → `staging` → `marts` |
| **Orchestrate** | Airflow | Scheduling, retries, dependency chains |

### DAGs

| DAG | Schedule | Flow |
|-----|----------|------|
| `youtube_airbyte_sync` | Daily 04:00 | Airbyte sync → trigger transforms |
| `youtube_python_etl` | Daily 06:00 (or triggered) | Python extract → transforms |

## Quick start

### 1. Prerequisites

- Docker & Docker Compose
- [Google Cloud API key](https://console.cloud.google.com/apis/credentials) with YouTube Data API v3 enabled
- Your YouTube channel ID

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env — at minimum set YOUTUBE_API_KEY and YOUTUBE_CHANNEL_ID
```

Generate Airflow Fernet key (optional but recommended for production):

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
# Paste into AIRFLOW__CORE__FERNET_KEY in .env
```

### 3. Start Airflow + PostgreSQL

```bash
docker compose up airflow-init
docker compose up -d
```

- Airflow UI: http://localhost:8080 (admin / admin)
- PostgreSQL: `localhost:5432` (database `youtube_etl`)

### 4. Run locally (without Airflow)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Apply schemas (if not using Docker init)
psql postgresql://airflow:airflow@localhost/youtube_etl -f sql/schema/01_raw.sql
psql postgresql://airflow:airflow@localhost/youtube_etl -f sql/schema/02_staging.sql
psql postgresql://airflow:airflow@localhost/youtube_etl -f sql/schema/03_marts.sql

# Extract + transform
python -m youtube_etl.cli extract
python -m youtube_etl.cli transform
```

### 5. Set up Airbyte (optional)

See [airbyte/README.md](airbyte/README.md) for YouTube Analytics and YouTube Data connector setup.

Once configured, enable the `youtube_airbyte_sync` DAG in Airflow.

## Project layout

```
youtube-etl/
├── dags/                          # Airflow DAG definitions
├── src/youtube_etl/
│   ├── extract/youtube_client.py  # YouTube Data API client
│   ├── load/postgres_loader.py    # Raw layer upserts
│   ├── transform/video_metrics.py # Staging & mart refreshes
│   ├── integrations/airbyte_client.py
│   └── cli.py                     # Local CLI entrypoint
├── sql/schema/                    # Warehouse DDL
├── docker/postgres/init/          # Auto-init on first Postgres boot
├── airbyte/README.md              # Airbyte connector guide
└── docker-compose.yml             # Airflow + PostgreSQL stack
```

## Data model

**raw.channels** — channel snapshot (subscribers, views, video count)

**raw.videos** — per-video metadata and engagement stats

**staging.channel_daily_snapshot** — daily channel metrics history

**marts.video_performance** — curated video metrics with engagement rate

Airbyte analytics tables land in `raw` with `_airbyte_*` metadata columns.

## Google API quota

YouTube Data API has a default quota of 10,000 units/day. Approximate costs:

- `channels.list` — 1 unit
- `playlistItems.list` — 1 unit per page
- `videos.list` — 1 unit per 50 videos

Tune `max_pages` in the extract DAG or CLI to control pagination depth.

## Development

```bash
pip install -e ".[dev]"
pytest
ruff check src tests
```

## Next steps

- Add **dbt** for richer transform logic and documentation
- Wire **Great Expectations** or **Soda** for data quality checks in Airflow
- Swap PostgreSQL for **BigQuery** or **DuckDB** as the warehouse
- Add comment extraction and sentiment analysis downstream
