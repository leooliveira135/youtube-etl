CREATE SCHEMA IF NOT EXISTS staging;

CREATE TABLE IF NOT EXISTS staging.channel_daily_snapshot (
    snapshot_date     DATE NOT NULL,
    channel_id        TEXT NOT NULL,
    title             TEXT,
    subscriber_count  BIGINT DEFAULT 0,
    view_count        BIGINT DEFAULT 0,
    video_count       BIGINT DEFAULT 0,
    PRIMARY KEY (snapshot_date, channel_id)
);
