"""Tests for YouTube ETL."""

from unittest.mock import MagicMock, patch

import pytest

from youtube_etl.extract.youtube_client import YouTubeClient


SAMPLE_CHANNEL_RESPONSE = {
    "items": [
        {
            "id": "UC123",
            "snippet": {
                "title": "Test Channel",
                "description": "A test channel",
                "publishedAt": "2020-01-01T00:00:00Z",
            },
            "statistics": {
                "subscriberCount": "1000",
                "viewCount": "50000",
                "videoCount": "42",
            },
            "contentDetails": {
                "relatedPlaylists": {"uploads": "UU123"},
            },
        }
    ]
}

SAMPLE_VIDEO_RESPONSE = {
    "items": [
        {
            "id": "vid1",
            "snippet": {
                "channelId": "UC123",
                "title": "Test Video",
                "description": "Desc",
                "publishedAt": "2024-06-01T00:00:00Z",
                "tags": ["python", "etl"],
            },
            "statistics": {
                "viewCount": "100",
                "likeCount": "10",
                "commentCount": "2",
            },
            "contentDetails": {"duration": "PT5M30S"},
        }
    ]
}


@pytest.fixture
def client():
    with patch("youtube_etl.extract.youtube_client.build") as mock_build:
        mock_service = MagicMock()
        mock_build.return_value = mock_service
        yt = YouTubeClient(api_key="test-key", channel_id="UC123")
        yt._service = mock_service
        yield yt, mock_service


def test_get_channel_normalizes_response(client):
    yt, service = client
    service.channels().list.return_value.execute.return_value = SAMPLE_CHANNEL_RESPONSE

    result = yt.get_channel()

    assert result["channel_id"] == "UC123"
    assert result["title"] == "Test Channel"
    assert result["subscriber_count"] == 1000
    assert result["uploads_playlist_id"] == "UU123"


def test_get_videos_normalizes_response(client):
    yt, service = client
    service.videos().list.return_value.execute.return_value = SAMPLE_VIDEO_RESPONSE

    result = yt.get_videos(["vid1"])

    assert len(result) == 1
    assert result[0]["video_id"] == "vid1"
    assert result[0]["view_count"] == 100
    assert result[0]["tags"] == ["python", "etl"]
