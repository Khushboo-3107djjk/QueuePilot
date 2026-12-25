from typing import Any

import httpx


class QueuePilotClient:
    """HTTP client for submitting and inspecting QueuePilot jobs."""

    def __init__(
        self,
        api_key: str,
        base_url: str = "http://localhost:8000",
        timeout: float = 10.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self._headers = {"X-API-Key": api_key}
        self._timeout = timeout

    def submit_job(
        self,
        task_name: str,
        payload: dict[str, Any] | None = None,
        queue_name: str = "default",
        priority: int = 0,
        max_retries: int = 3,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {
            "task_name": task_name,
            "queue_name": queue_name,
            "payload": payload or {},
            "priority": priority,
            "max_retries": max_retries,
        }
        if idempotency_key is not None:
            body["idempotency_key"] = idempotency_key

        with httpx.Client(timeout=self._timeout) as client:
            resp = client.post(
                f"{self.base_url}/api/v1/jobs",
                headers=self._headers,
                json=body,
            )
            resp.raise_for_status()
            return resp.json()

    def get_job(self, job_id: str) -> dict[str, Any]:
        with httpx.Client(timeout=self._timeout) as client:
            resp = client.get(
                f"{self.base_url}/api/v1/jobs/{job_id}",
                headers=self._headers,
            )
            resp.raise_for_status()
            return resp.json()

    def replay_job(self, job_id: str) -> dict[str, Any]:
        with httpx.Client(timeout=self._timeout) as client:
            resp = client.post(
                f"{self.base_url}/api/v1/jobs/{job_id}/replay",
                headers=self._headers,
            )
            resp.raise_for_status()
            return resp.json()
