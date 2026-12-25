"""Failure simulation script for QueuePilot.

Demonstrates:
1. Creating a project and submitting jobs.
2. Registering two workers.
3. Simulating a worker crash mid-job (lease expires).
4. Verifying the surviving worker recovers and completes the job.

Usage (with backend running on http://localhost:8000):
    python scripts/failure_simulation.py
"""

import time

import httpx

BASE_URL = "http://localhost:8000/api/v1"


def main() -> None:
    with httpx.Client(timeout=10.0) as client:
        # 1. Create project
        proj = client.post(
            f"{BASE_URL}/projects",
            json={"name": "failure-sim", "owner_email": "sim@queuepilot.dev"},
        ).json()
        headers = {"X-API-Key": proj["api_key"]}
        print(f"Created project {proj['project_id']}")

        # 2. Submit a job
        job = client.post(
            f"{BASE_URL}/jobs",
            headers=headers,
            json={"task_name": "process_pdf", "payload": {"file": "report.pdf"}, "max_retries": 3},
        ).json()
        job_id = job["id"]
        print(f"Submitted job {job_id}")

        # 3. Register Worker 1 (will crash) and Worker 2 (survivor)
        w1 = client.post(
            f"{BASE_URL}/workers/register",
            headers=headers,
            json={"hostname": "worker-crash", "queue_name": "default"},
        ).json()
        w2 = client.post(
            f"{BASE_URL}/workers/register",
            headers=headers,
            json={"hostname": "worker-survivor", "queue_name": "default"},
        ).json()

        # 4. Worker 1 claims the job with a short 5s lease and "crashes" (never completes)
        claimed = client.post(
            f"{BASE_URL}/workers/{w1['id']}/claim",
            headers=headers,
            json={"queue_name": "default", "lease_seconds": 5},
        ).json()
        print(f"Worker 1 claimed job {claimed['id']} (simulating crash...)")

        # 5. Wait for lease expiration + recovery loop (10s)
        print("Waiting 15s for lease recovery...")
        time.sleep(15)

        # 6. Worker 2 claims the recovered job and completes it
        recovered = client.post(
            f"{BASE_URL}/workers/{w2['id']}/claim",
            headers=headers,
            json={"queue_name": "default", "lease_seconds": 30},
        )
        if recovered.status_code == 204:
            print("Job not yet recovered; ensure backend recovery loop is running.")
            return

        rec_job = recovered.json()
        print(f"Worker 2 recovered job {rec_job['id']} (attempt {rec_job['attempt_count']})")
        client.post(
            f"{BASE_URL}/workers/jobs/{rec_job['id']}/complete",
            headers=headers,
            json={"duration_ms": 120},
        )
        print("Worker 2 completed recovered job!")


if __name__ == "__main__":
    main()
