"""SQL-based transforms from raw → staging → marts."""

from __future__ import annotations

import psycopg
from psycopg.rows import dict_row

from youtube_etl.config import settings

REFRESH_CHANNEL_SNAPSHOT = """
    INSERT INTO staging.channel_daily_snapshot (
        snapshot_date, channel_id, title, subscriber_count, view_count, video_count
    )
    SELECT
        CURRENT_DATE,
        channel_id,
        title,
        subscriber_count,
        view_count,
        video_count
    FROM raw.channels
    ON CONFLICT (snapshot_date, channel_id) DO UPDATE SET
        subscriber_count = EXCLUDED.subscriber_count,
        view_count = EXCLUDED.view_count,
        video_count = EXCLUDED.video_count,
        title = EXCLUDED.title;
"""

REFRESH_VIDEO_METRICS = """
    INSERT INTO marts.video_performance (
        video_id, channel_id, title, published_at,
        view_count, like_count, comment_count,
        engagement_rate, extracted_at
    )
    SELECT
        video_id,
        channel_id,
        title,
        published_at::timestamptz,
        view_count,
        like_count,
        comment_count,
        CASE
            WHEN view_count > 0
            THEN ROUND((like_count + comment_count)::numeric / view_count, 6)
            ELSE 0
        END AS engagement_rate,
        extracted_at::timestamptz
    FROM raw.videos
    ON CONFLICT (video_id) DO UPDATE SET
        view_count = EXCLUDED.view_count,
        like_count = EXCLUDED.like_count,
        comment_count = EXCLUDED.comment_count,
        engagement_rate = EXCLUDED.engagement_rate,
        extracted_at = EXCLUDED.extracted_at;
"""


class TransformRunner:
    def __init__(self, dsn: str | None = None) -> None:
        self.dsn = dsn or settings.postgres_dsn

    def connect(self) -> psycopg.Connection:
        return psycopg.connect(self.dsn, row_factory=dict_row)

    def refresh_all(self) -> None:
        with self.connect() as conn:
            conn.execute(REFRESH_CHANNEL_SNAPSHOT)
            conn.execute(REFRESH_VIDEO_METRICS)
            conn.commit()
