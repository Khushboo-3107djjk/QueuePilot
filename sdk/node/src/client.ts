export interface SubmitJobOptions {
  taskName: string;
  payload?: Record<string, unknown>;
  queueName?: string;
  priority?: number;
  maxRetries?: number;
  idempotencyKey?: string;
}

export class QueuePilotClient {
  private readonly baseUrl: string;
  private readonly headers: Record<string, string>;

  constructor(apiKey: string, baseUrl = "http://localhost:8000") {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
    this.headers = {
      "Content-Type": "application/json",
      "X-API-Key": apiKey,
    };
  }

  async submitJob(options: SubmitJobOptions): Promise<Record<string, unknown>> {
    const body: Record<string, unknown> = {
      task_name: options.taskName,
      queue_name: options.queueName ?? "default",
      payload: options.payload ?? {},
      priority: options.priority ?? 0,
      max_retries: options.maxRetries ?? 3,
    };
    if (options.idempotencyKey !== undefined) {
      body.idempotency_key = options.idempotencyKey;
    }

    const res = await fetch(`${this.baseUrl}/api/v1/jobs`, {
      method: "POST",
      headers: this.headers,
      body: JSON.stringify(body),
    });
    if (!res.ok) {
      throw new Error(`submitJob failed: ${res.status} ${await res.text()}`);
    }
    return (await res.json()) as Record<string, unknown>;
  }

  async getJob(jobId: string): Promise<Record<string, unknown>> {
    const res = await fetch(`${this.baseUrl}/api/v1/jobs/${jobId}`, {
      headers: this.headers,
    });
    if (!res.ok) {
      throw new Error(`getJob failed: ${res.status} ${await res.text()}`);
    }
    return (await res.json()) as Record<string, unknown>;
  }

  async replayJob(jobId: string): Promise<Record<string, unknown>> {
    const res = await fetch(`${this.baseUrl}/api/v1/jobs/${jobId}/replay`, {
      method: "POST",
      headers: this.headers,
    });
    if (!res.ok) {
      throw new Error(`replayJob failed: ${res.status} ${await res.text()}`);
    }
    return (await res.json()) as Record<string, unknown>;
  }
}
