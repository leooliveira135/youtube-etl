"""CLI entrypoints for local runs and Airflow task execution."""

from __future__ import annotations

import argparse
import sys

from youtube_etl.config import settings
from youtube_etl.extract.youtube_client import YouTubeClient
from youtube_etl.integrations.airbyte_client import AirbyteClient
from youtube_etl.load.postgres_loader import PostgresLoader
from youtube_etl.transform.video_metrics import TransformRunner


def cmd_extract(args: argparse.Namespace) -> None:
    client = YouTubeClient()
    loader = PostgresLoader()

    channel = client.get_channel(args.channel_id or None)
    loader.upsert_channel(channel)
    print(f"Loaded channel: {channel['title']} ({channel['channel_id']})")

    videos = client.get_all_upload_videos(
        channel_id=args.channel_id or None,
        max_pages=args.max_pages,
    )
    count = loader.upsert_videos(videos)
    print(f"Loaded {count} videos")


def cmd_transform(_args: argparse.Namespace) -> None:
    TransformRunner().refresh_all()
    print("Transforms refreshed: staging.channel_daily_snapshot, marts.video_performance")


def cmd_airbyte_sync(args: argparse.Namespace) -> None:
    client = AirbyteClient()
    result = client.trigger_sync(args.connection_id or None)
    job_id = result.get("job", {}).get("id")
    print(f"Triggered Airbyte sync, job_id={job_id}")

    if args.wait and job_id:
        client.wait_for_job(job_id)
        print("Airbyte sync completed successfully")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="YouTube ETL CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    extract = sub.add_parser("extract", help="Extract channel + videos via YouTube Data API")
    extract.add_argument("--channel-id", default=settings.youtube_channel_id)
    extract.add_argument("--max-pages", type=int, default=10)
    extract.set_defaults(func=cmd_extract)

    transform = sub.add_parser("transform", help="Run raw → staging → marts transforms")
    transform.set_defaults(func=cmd_transform)

    airbyte = sub.add_parser("airbyte-sync", help="Trigger an Airbyte connection sync")
    airbyte.add_argument("--connection-id", default=settings.airbyte_connection_id)
    airbyte.add_argument("--wait", action="store_true", help="Poll until job completes")
    airbyte.set_defaults(func=cmd_airbyte_sync)

    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
