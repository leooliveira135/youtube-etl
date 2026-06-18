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
