-- Raw layer: Python extractor + Airbyte landing zone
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

-- Airbyte writes analytics tables here with _airbyte_* metadata columns.
-- Example: raw._airbyte_raw_channel_basic_a2 (created automatically by Airbyte)

CREATE INDEX IF NOT EXISTS idx_videos_channel_id ON raw.videos(channel_id);
CREATE INDEX IF NOT EXISTS idx_videos_published_at ON raw.videos(published_at);
