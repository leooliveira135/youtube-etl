"""Load extracted records into PostgreSQL raw schema."""

from __future__ import annotations

import json
from typing import Any

import psycopg
from psycopg.rows import dict_row

from youtube_etl.config import settings


class PostgresLoader:
    def __init__(self, dsn: str | None = None) -> None:
        self.dsn = dsn or settings.postgres_dsn

    def connect(self) -> psycopg.Connection:
        return psycopg.connect(self.dsn, row_factory=dict_row)

    def upsert_channel(self, channel: dict[str, Any]) -> None:
        sql = """
            INSERT INTO raw.channels (
                channel_id, title, description, published_at,
                subscriber_count, view_count, video_count,
                uploads_playlist_id, extracted_at
            ) VALUES (
                %(channel_id)s, %(title)s, %(description)s, %(published_at)s,
                %(subscriber_count)s, %(view_count)s, %(video_count)s,
                %(uploads_playlist_id)s, %(extracted_at)s
            )
            ON CONFLICT (channel_id) DO UPDATE SET
                title = EXCLUDED.title,
                description = EXCLUDED.description,
                subscriber_count = EXCLUDED.subscriber_count,
                view_count = EXCLUDED.view_count,
                video_count = EXCLUDED.video_count,
                extracted_at = EXCLUDED.extracted_at
        """
        with self.connect() as conn:
            conn.execute(sql, channel)
            conn.commit()

    def upsert_videos(self, videos: list[dict[str, Any]]) -> int:
        if not videos:
            return 0

        sql = """
            INSERT INTO raw.videos (
                video_id, channel_id, title, description, published_at,
                duration, view_count, like_count, comment_count, tags, extracted_at
            ) VALUES (
                %(video_id)s, %(channel_id)s, %(title)s, %(description)s, %(published_at)s,
                %(duration)s, %(view_count)s, %(like_count)s, %(comment_count)s,
                %(tags)s, %(extracted_at)s
            )
            ON CONFLICT (video_id) DO UPDATE SET
                title = EXCLUDED.title,
                view_count = EXCLUDED.view_count,
                like_count = EXCLUDED.like_count,
                comment_count = EXCLUDED.comment_count,
                extracted_at = EXCLUDED.extracted_at
        """
        rows = [{**v, "tags": json.dumps(v.get("tags", []))} for v in videos]

        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.executemany(sql, rows)
            conn.commit()
        return len(rows)

    def run_sql_file(self, path: str) -> None:
        with open(path, encoding="utf-8") as f:
            sql = f.read()
        with self.connect() as conn:
            conn.execute(sql)
            conn.commit()
