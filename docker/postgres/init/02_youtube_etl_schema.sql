\connect youtube_etl

CREATE SCHEMA IF NOT EXISTS raw;

CREATE TABLE IF NOT EXISTS raw.channels (
    channel_id          TEXT PRIMARY KEY,
    title               TEXT,
    description         TEXT,
    published_at        TIMESTAMPTZ,
    subscriber_count    BIGINT DEFAULT 0,
    view_count          BIGINT DEFAULT 0,
    video_count         BIGINT DEFAULT 0,
    uploads_playlist_id TEXT,
    extracted_at        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS raw.videos (
    video_id       TEXT PRIMARY KEY,
    channel_id     TEXT REFERENCES raw.channels(channel_id),
    title          TEXT,
    description    TEXT,
    published_at   TIMESTAMPTZ,
    duration       TEXT,
    view_count     BIGINT DEFAULT 0,
    like_count     BIGINT DEFAULT 0,
    comment_count  BIGINT DEFAULT 0,
    tags           JSONB DEFAULT '[]'::jsonb,
    extracted_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_videos_channel_id ON raw.videos(channel_id);
CREATE INDEX IF NOT EXISTS idx_videos_published_at ON raw.videos(published_at);

\connect youtube_etl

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

\connect youtube_etl

CREATE SCHEMA IF NOT EXISTS marts;

CREATE TABLE IF NOT EXISTS marts.video_performance (
    video_id         TEXT PRIMARY KEY,
    channel_id       TEXT,
    title            TEXT,
    published_at     TIMESTAMPTZ,
    view_count       BIGINT DEFAULT 0,
    like_count       BIGINT DEFAULT 0,
    comment_count    BIGINT DEFAULT 0,
    engagement_rate  NUMERIC(10, 6) DEFAULT 0,
    extracted_at     TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_video_performance_channel
    ON marts.video_performance(channel_id);

CREATE INDEX IF NOT EXISTS idx_video_performance_published
    ON marts.video_performance(published_at DESC);
