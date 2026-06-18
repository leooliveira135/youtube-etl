# Airbyte setup for YouTube sources

Airbyte handles **Extract & Load** for YouTube Analytics and YouTube Data API.
Airflow triggers syncs and runs downstream Python transforms.

## Install Airbyte (local)

Use [abctl](https://docs.airbyte.com/using-airbyte/getting-started/oss-quickstart) — the recommended OSS installer:

```bash
curl -LsfS https://get.airbyte.com | bash -
abctl local install
abctl local credentials
```

Airbyte UI: http://localhost:8000

## Configure sources

Create **two sources** (or pick the one you need):

| Source | Connector | Use case |
|--------|-----------|----------|
| [YouTube Analytics](https://docs.airbyte.com/integrations/sources/youtube-analytics) | `source-youtube-analytics` | Views, watch time, revenue, demographics |
| [YouTube Data](https://docs.airbyte.com/integrations/sources/youtube-data) | `source-youtube-data` | Channel metadata, videos, playlists, comments |

Both require OAuth credentials from [Google Cloud Console](https://console.cloud.google.com/):

1. Enable **YouTube Data API v3** and/or **YouTube Analytics API**
2. Create OAuth 2.0 Client ID (Desktop or Web)
3. Add authorized redirect URI from the Airbyte connector docs
4. Paste `client_id` and `client_secret` into the Airbyte source config

For multi-channel accounts, set `content_owner_id` on the Analytics source (optional).

## Configure destination

Point Airbyte at the same PostgreSQL warehouse:

| Field | Value |
|-------|-------|
| Host | `host.docker.internal` (Mac/Win) or your machine IP (Linux) |
| Port | `5432` |
| Database | `youtube_etl` |
| Schema | `raw` |
| User / Password | `airflow` / `airflow` |

> On Linux, add `extra_hosts: ["host.docker.internal:host-gateway"]` to your Airbyte install,
> or use the Docker network bridge IP.

## Create connection & get IDs

1. Create a connection linking source → PostgreSQL destination
2. Set sync schedule to **Manual** (Airflow will trigger syncs)
3. Copy the **Connection ID** into `.env` as `AIRBYTE_CONNECTION_ID`
4. Create an Airbyte application token:
   - Settings → Applications → create app
   - Set `AIRBYTE_CLIENT_ID` and `AIRBYTE_CLIENT_SECRET` in `.env`

## Airflow integration

The `youtube_airbyte_sync` DAG calls the Airbyte API to trigger a sync, waits for completion,
then triggers `youtube_python_etl` for transforms.

Test manually:

```bash
python -m youtube_etl.cli airbyte-sync --wait
```
