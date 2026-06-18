"""Orchestrate Airbyte YouTube syncs, then run downstream transforms."""

from __future__ import annotations

from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.trigger_dagrun import TriggerDagRunOperator

default_args = {
    "owner": "data-engineering",
    "depends_on_past": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=10),
}


def trigger_airbyte_sync(**context) -> dict:
    from youtube_etl.integrations.airbyte_client import AirbyteClient

    client = AirbyteClient()
    result = client.trigger_sync()
    job = result.get("job", {})
    job_id = job.get("id")

    if job_id:
        client.wait_for_job(job_id)
    return {"job_id": job_id, "status": job.get("status")}


with DAG(
    dag_id="youtube_airbyte_sync",
    default_args=default_args,
    description="Trigger Airbyte YouTube Analytics/Data sync → downstream transforms",
    schedule="0 4 * * *",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=["youtube", "airbyte", "etl"],
) as dag:
    sync = PythonOperator(
        task_id="trigger_airbyte_sync",
        python_callable=trigger_airbyte_sync,
    )

    trigger_transforms = TriggerDagRunOperator(
        task_id="trigger_python_transforms",
        trigger_dag_id="youtube_python_etl",
        wait_for_completion=True,
        poke_interval=30,
    )

    sync >> trigger_transforms
