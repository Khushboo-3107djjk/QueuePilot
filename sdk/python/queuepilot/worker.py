import socket
import threading
import time
from collections.abc import Callable
from typing import Any

import httpx

TaskHandler = Callable[[dict[str, Any]], Any]


class Worker:
    """Local worker that registers with QueuePilot, heartbeats, and executes tasks."""

    def __init__(
        self,
        api_key: str,
        base_url: str = "http://localhost:8000",
        queue_name: str = "default",
        concurrency: int = 1,
        poll_interval: float = 1.0,
        heartbeat_interval: float = 10.0,
        lease_seconds: int = 30,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self._headers = {"X-API-Key": api_key}
        self.queue_name = queue_name
        self.concurrency = concurrency
        self.poll_interval = poll_interval
        self.heartbeat_interval = heartbeat_interval
        self.lease_seconds = lease_seconds
        self._handlers: dict[str, TaskHandler] = {}
        self._worker_id: str | None = None
        self._stop_event = threading.Event()

    def task(self, task_name: str) -> Callable[[TaskHandler], TaskHandler]:
        """Decorator to register a local task handler."""

        def decorator(func: TaskHandler) -> TaskHandler:
            self._handlers[task_name] = func
            return func

        return decorator

    def _register(self, client: httpx.Client) -> str:
        resp = client.post(
            f"{self.base_url}/api/v1/workers/register",
            headers=self._headers,
            json={
                "hostname": socket.gethostname(),
                "queue_name": self.queue_name,
                "concurrency": self.concurrency,
            },
        )
        resp.raise_for_status()
        return resp.json()["id"]

    def _heartbeat_loop(self) -> None:
        with httpx.Client(timeout=5.0) as client:
            while not self._stop_event.wait(self.heartbeat_interval):
                if self._worker_id:
                    try:
                        client.post(
                            f"{self.base_url}/api/v1/workers/{self._worker_id}/heartbeat",
                            headers=self._headers,
                        )
                    except httpx.HTTPError:
                        pass

    def start(self) -> None:
        """Start the worker loop (blocking until stop() or KeyboardInterrupt)."""
        with httpx.Client(timeout=10.0) as client:
            self._worker_id = self._register(client)
            hb_thread = threading.Thread(target=self._heartbeat_loop, daemon=True)
            hb_thread.start()

            try:
                while not self._stop_event.is_set():
                    resp = client.post(
                        f"{self.base_url}/api/v1/workers/{self._worker_id}/claim",
                        headers=self._headers,
                        json={
                            "queue_name": self.queue_name,
                            "lease_seconds": self.lease_seconds,
                        },
                    )
                    if resp.status_code == 204:
                        time.sleep(self.poll_interval)
                        continue

                    resp.raise_for_status()
                    job = resp.json()
                    self._execute_job(client, job)
            except KeyboardInterrupt:
                self.stop()

    def _execute_job(self, client: httpx.Client, job: dict[str, Any]) -> None:
        job_id = job["id"]
        task_name = job["task_name"]
        handler = self._handlers.get(task_name)

        if handler is None:
            client.post(
                f"{self.base_url}/api/v1/workers/jobs/{job_id}/fail",
                headers=self._headers,
                json={"error": f"No handler registered for task '{task_name}'", "retryable": False},
            )
            return

        started = time.monotonic()
        try:
            handler(job.get("payload", {}))
            duration_ms = int((time.monotonic() - started) * 1000)
            client.post(
                f"{self.base_url}/api/v1/workers/jobs/{job_id}/complete",
                headers=self._headers,
                json={"duration_ms": duration_ms},
            )
        except Exception as exc:
            duration_ms = int((time.monotonic() - started) * 1000)
            client.post(
                f"{self.base_url}/api/v1/workers/jobs/{job_id}/fail",
                headers=self._headers,
                json={"error": str(exc), "duration_ms": duration_ms, "retryable": True},
            )

    def stop(self) -> None:
        self._stop_event.set()
