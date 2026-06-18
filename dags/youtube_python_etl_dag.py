"""Python-based YouTube ETL: extract channel metadata and videos, then transform."""

from __future__ import annotations

from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator

default_args = {
    "owner": "data-engineering",
    "depends_on_past": False,
    "email_on_failure": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
}


def extract_youtube_data(**context) -> dict:
    from youtube_etl.extract.youtube_client import YouTubeClient
    from youtube_etl.load.postgres_loader import PostgresLoader

    client = YouTubeClient()
    loader = PostgresLoader()

    channel = client.get_channel()
    loader.upsert_channel(channel)
    videos = client.get_all_upload_videos(max_pages=20)
    count = loader.upsert_videos(videos)

    return {"channel_id": channel["channel_id"], "videos_loaded": count}


def run_transforms(**context) -> None:
    from youtube_etl.transform.video_metrics import TransformRunner

    TransformRunner().refresh_all()


with DAG(
    dag_id="youtube_python_etl",
    default_args=default_args,
    description="Extract YouTube Data API → PostgreSQL raw → staging/marts",
    schedule="0 6 * * *",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=["youtube", "python", "etl"],
) as dag:
    extract = PythonOperator(
        task_id="extract_youtube_data",
        python_callable=extract_youtube_data,
    )

    transform = PythonOperator(
        task_id="run_transforms",
        python_callable=run_transforms,
    )

    extract >> transform
