"""Trigger Airbyte sync jobs via the Airbyte API."""

from __future__ import annotations

import time
from typing import Any

import requests

from youtube_etl.config import settings


class AirbyteClient:
    """Minimal client for Airbyte OSS / Cloud public API."""

    def __init__(
        self,
        base_url: str | None = None,
        client_id: str | None = None,
        client_secret: str | None = None,
    ) -> None:
        self.base_url = (base_url or settings.airbyte_url).rstrip("/")
        self.client_id = client_id or settings.airbyte_client_id
        self.client_secret = client_secret or settings.airbyte_client_secret
        self._token: str | None = None

    def _authenticate(self) -> str:
        if not self.client_id or not self.client_secret:
            raise ValueError("AIRBYTE_CLIENT_ID and AIRBYTE_CLIENT_SECRET are required")

        response = requests.post(
            f"{self.base_url}/api/v1/applications/token",
            json={"client_id": self.client_id, "client_secret": self.client_secret},
            timeout=30,
        )
        response.raise_for_status()
        self._token = response.json()["access_token"]
        return self._token

    @property
    def headers(self) -> dict[str, str]:
        if not self._token:
            self._authenticate()
        return {"Authorization": f"Bearer {self._token}", "Content-Type": "application/json"}

    def trigger_sync(self, connection_id: str | None = None) -> dict[str, Any]:
        connection_id = connection_id or settings.airbyte_connection_id
        if not connection_id:
            raise ValueError("AIRBYTE_CONNECTION_ID is required")

        response = requests.post(
            f"{self.base_url}/api/v1/connections/sync",
            headers=self.headers,
            json={"connectionId": connection_id},
            timeout=30,
        )
        response.raise_for_status()
        return response.json()

    def wait_for_job(self, job_id: int, poll_seconds: int = 15, timeout: int = 3600) -> dict[str, Any]:
        deadline = time.time() + timeout
        while time.time() < deadline:
            response = requests.get(
                f"{self.base_url}/api/v1/jobs/get",
                headers=self.headers,
                params={"id": job_id},
                timeout=30,
            )
            response.raise_for_status()
            job = response.json()
            status = job.get("status")
            if status in ("succeeded", "failed", "cancelled"):
                if status != "succeeded":
                    raise RuntimeError(f"Airbyte job {job_id} ended with status: {status}")
                return job
            time.sleep(poll_seconds)
        raise TimeoutError(f"Airbyte job {job_id} did not complete within {timeout}s")
