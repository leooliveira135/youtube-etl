"""YouTube Data API v3 client for channel and video metadata."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from youtube_etl.config import settings


class YouTubeClient:
    """Thin wrapper around the YouTube Data API v3."""

    def __init__(self, api_key: str | None = None, channel_id: str | None = None) -> None:
        self.api_key = api_key or settings.youtube_api_key
        self.channel_id = channel_id or settings.youtube_channel_id
        if not self.api_key:
            raise ValueError("YOUTUBE_API_KEY is required")
        self._service = build("youtube", "v3", developerKey=self.api_key, cache_discovery=False)

    def get_channel(self, channel_id: str | None = None) -> dict[str, Any]:
        channel_id = channel_id or self.channel_id
        if not channel_id:
            raise ValueError("YOUTUBE_CHANNEL_ID is required")

        response = (
            self._service.channels()
            .list(part="snippet,statistics,contentDetails", id=channel_id)
            .execute()
        )
        items = response.get("items", [])
        if not items:
            raise ValueError(f"Channel not found: {channel_id}")
        return self._normalize_channel(items[0])

    def list_uploads(
        self,
        channel_id: str | None = None,
        max_results: int = 50,
        page_token: str | None = None,
    ) -> tuple[list[dict[str, Any]], str | None]:
        """Return upload playlist video IDs and optional next page token."""
        channel = self.get_channel(channel_id)
        uploads_playlist_id = channel["uploads_playlist_id"]

        response = (
            self._service.playlistItems()
            .list(
                part="contentDetails,snippet",
                playlistId=uploads_playlist_id,
                maxResults=min(max_results, 50),
                pageToken=page_token,
            )
            .execute()
        )
        video_ids = [
            item["contentDetails"]["videoId"]
            for item in response.get("items", [])
            if item.get("contentDetails", {}).get("videoId")
        ]
        return video_ids, response.get("nextPageToken")

    def get_videos(self, video_ids: list[str]) -> list[dict[str, Any]]:
        if not video_ids:
            return []

        videos: list[dict[str, Any]] = []
        for i in range(0, len(video_ids), 50):
            batch = video_ids[i : i + 50]
            response = (
                self._service.videos()
                .list(part="snippet,statistics,contentDetails", id=",".join(batch))
                .execute()
            )
            for item in response.get("items", []):
                videos.append(self._normalize_video(item))
        return videos

    def get_all_upload_videos(
        self,
        channel_id: str | None = None,
        max_pages: int = 10,
    ) -> list[dict[str, Any]]:
        """Paginate uploads and fetch full video metadata."""
        all_video_ids: list[str] = []
        page_token: str | None = None

        for _ in range(max_pages):
            video_ids, page_token = self.list_uploads(channel_id, page_token=page_token)
            all_video_ids.extend(video_ids)
            if not page_token:
                break

        return self.get_videos(all_video_ids)

    @staticmethod
    def _normalize_channel(item: dict[str, Any]) -> dict[str, Any]:
        snippet = item.get("snippet", {})
        stats = item.get("statistics", {})
        content = item.get("contentDetails", {})
        return {
            "channel_id": item["id"],
            "title": snippet.get("title"),
            "description": snippet.get("description"),
            "published_at": snippet.get("publishedAt"),
            "subscriber_count": int(stats.get("subscriberCount", 0)),
            "view_count": int(stats.get("viewCount", 0)),
            "video_count": int(stats.get("videoCount", 0)),
            "uploads_playlist_id": content.get("relatedPlaylists", {}).get("uploads"),
            "extracted_at": datetime.now(timezone.utc).isoformat(),
        }

    @staticmethod
    def _normalize_video(item: dict[str, Any]) -> dict[str, Any]:
        snippet = item.get("snippet", {})
        stats = item.get("statistics", {})
        content = item.get("contentDetails", {})
        return {
            "video_id": item["id"],
            "channel_id": snippet.get("channelId"),
            "title": snippet.get("title"),
            "description": snippet.get("description"),
            "published_at": snippet.get("publishedAt"),
            "duration": content.get("duration"),
            "view_count": int(stats.get("viewCount", 0)),
            "like_count": int(stats.get("likeCount", 0)),
            "comment_count": int(stats.get("commentCount", 0)),
            "tags": snippet.get("tags", []),
            "extracted_at": datetime.now(timezone.utc).isoformat(),
        }


def is_quota_error(exc: HttpError) -> bool:
    return exc.resp.status in (403, 429)
