const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export type JobStatus =
  | "pending"
  | "running"
  | "completed"
  | "failed"
  | "retry_scheduled"
  | "dead_lettered";

export interface Job {
  id: string;
  project_id: string;
  queue_id: string;
  task_name: string;
  payload: Record<string, unknown>;
  status: JobStatus;
  priority: number;
  idempotency_key: string | null;
  attempt_count: number;
  max_retries: number;
  last_error: string | null;
  scheduled_at: string;
  lease_expires_at: string | null;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface JobAttempt {
  id: string;
  attempt_number: number;
  status: string;
  error: string | null;
  duration_ms: number | null;
  started_at: string;
  finished_at: string | null;
}

export interface JobEvent {
  id: string;
  event_type: string;
  details: Record<string, unknown> | null;
  created_at: string;
}

export interface JobDetail extends Job {
  attempts: JobAttempt[];
  events: JobEvent[];
}

export interface JobListResponse {
  items: Job[];
  total: number;
  limit: number;
  offset: number;
}

export interface HealthResponse {
  status: string;
  database: string;
  redis: string;
}

function getHeaders(apiKey: string): Record<string, string> {
  return {
    "Content-Type": "application/json",
    "X-API-Key": apiKey,
  };
}

export async function fetchHealth(): Promise<HealthResponse> {
  const res = await fetch(`${API_URL}/health`, { cache: "no-store" });
  if (!res.ok) throw new Error("Failed to fetch health");
  return res.json();
}

export async function fetchJobs(
  apiKey: string,
  status?: string,
  limit = 50,
  offset = 0
): Promise<JobListResponse> {
  const params = new URLSearchParams({
    limit: String(limit),
    offset: String(offset),
  });
  if (status && status !== "all") params.set("status", status);

  const res = await fetch(`${API_URL}/api/v1/jobs?${params.toString()}`, {
    headers: getHeaders(apiKey),
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`Failed to fetch jobs (${res.status})`);
  return res.json();
}

export async function fetchJobDetail(apiKey: string, jobId: string): Promise<JobDetail> {
  const res = await fetch(`${API_URL}/api/v1/jobs/${jobId}`, {
    headers: getHeaders(apiKey),
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`Failed to fetch job (${res.status})`);
  return res.json();
}

export async function replayJob(apiKey: string, jobId: string): Promise<Job> {
  const res = await fetch(`${API_URL}/api/v1/jobs/${jobId}/replay`, {
    method: "POST",
    headers: getHeaders(apiKey),
  });
  if (!res.ok) throw new Error(`Failed to replay job (${res.status})`);
  return res.json();
}

export async function fetchDlqJobs(apiKey: string, limit = 50): Promise<JobListResponse> {
  const res = await fetch(`${API_URL}/api/v1/jobs/dlq?limit=${limit}`, {
    headers: getHeaders(apiKey),
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`Failed to fetch DLQ (${res.status})`);
  return res.json();
}

export async function replayAllDlq(apiKey: string): Promise<{ replayed: number }> {
  const res = await fetch(`${API_URL}/api/v1/jobs/dlq/replay`, {
    method: "POST",
    headers: getHeaders(apiKey),
  });
  if (!res.ok) throw new Error(`Failed to replay DLQ (${res.status})`);
  return res.json();
}
