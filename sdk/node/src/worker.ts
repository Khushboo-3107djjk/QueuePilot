import os from "node:os";

export type TaskHandler = (payload: Record<string, unknown>) => Promise<void> | void;

export interface WorkerOptions {
  apiKey: string;
  baseUrl?: string;
  queueName?: string;
  concurrency?: number;
  pollIntervalMs?: number;
  heartbeatIntervalMs?: number;
  leaseSeconds?: number;
}

export class Worker {
  private readonly baseUrl: string;
  private readonly headers: Record<string, string>;
  private readonly queueName: string;
  private readonly concurrency: number;
  private readonly pollIntervalMs: number;
  private readonly heartbeatIntervalMs: number;
  private readonly leaseSeconds: number;
  private readonly handlers = new Map<string, TaskHandler>();
  private workerId: string | null = null;
  private running = false;

  constructor(options: WorkerOptions) {
    this.baseUrl = (options.baseUrl ?? "http://localhost:8000").replace(/\/+$/, "");
    this.headers = {
      "Content-Type": "application/json",
      "X-API-Key": options.apiKey,
    };
    this.queueName = options.queueName ?? "default";
    this.concurrency = options.concurrency ?? 1;
    this.pollIntervalMs = options.pollIntervalMs ?? 1000;
    this.heartbeatIntervalMs = options.heartbeatIntervalMs ?? 10000;
    this.leaseSeconds = options.leaseSeconds ?? 30;
  }

  register(taskName: string, handler: TaskHandler): void {
    this.handlers.set(taskName, handler);
  }

  async start(): Promise<void> {
    const regRes = await fetch(`${this.baseUrl}/api/v1/workers/register`, {
      method: "POST",
      headers: this.headers,
      body: JSON.stringify({
        hostname: os.hostname(),
        queue_name: this.queueName,
        concurrency: this.concurrency,
      }),
    });
    if (!regRes.ok) {
      throw new Error(`Worker registration failed: ${regRes.status}`);
    }
    const regData = (await regRes.json()) as { id: string };
    this.workerId = regData.id;
    this.running = true;

    const hbTimer = setInterval(async () => {
      if (!this.workerId || !this.running) return;
      try {
        await fetch(`${this.baseUrl}/api/v1/workers/${this.workerId}/heartbeat`, {
          method: "POST",
          headers: this.headers,
        });
      } catch {
        // Ignore transient heartbeat errors
      }
    }, this.heartbeatIntervalMs);

    try {
      while (this.running) {
        const claimRes = await fetch(
          `${this.baseUrl}/api/v1/workers/${this.workerId}/claim`,
          {
            method: "POST",
            headers: this.headers,
            body: JSON.stringify({
              queue_name: this.queueName,
              lease_seconds: this.leaseSeconds,
            }),
          }
        );

        if (claimRes.status === 204) {
          await new Promise((r) => setTimeout(r, this.pollIntervalMs));
          continue;
        }
        if (!claimRes.ok) {
          await new Promise((r) => setTimeout(r, this.pollIntervalMs));
          continue;
        }

        const job = (await claimRes.json()) as {
          id: string;
          task_name: string;
          payload: Record<string, unknown>;
        };
        await this.executeJob(job);
      }
    } finally {
      clearInterval(hbTimer);
    }
  }

  private async executeJob(job: {
    id: string;
    task_name: string;
    payload: Record<string, unknown>;
  }): Promise<void> {
    const handler = this.handlers.get(job.task_name);
    if (!handler) {
      await fetch(`${this.baseUrl}/api/v1/workers/jobs/${job.id}/fail`, {
        method: "POST",
        headers: this.headers,
        body: JSON.stringify({
          error: `No handler registered for task '${job.task_name}'`,
          retryable: false,
        }),
      });
      return;
    }

    const started = Date.now();
    try {
      await handler(job.payload ?? {});
      const durationMs = Date.now() - started;
      await fetch(`${this.baseUrl}/api/v1/workers/jobs/${job.id}/complete`, {
        method: "POST",
        headers: this.headers,
        body: JSON.stringify({ duration_ms: durationMs }),
      });
    } catch (err) {
      const durationMs = Date.now() - started;
      const errorMessage = err instanceof Error ? err.message : String(err);
      await fetch(`${this.baseUrl}/api/v1/workers/jobs/${job.id}/fail`, {
        method: "POST",
        headers: this.headers,
        body: JSON.stringify({
          error: errorMessage,
          duration_ms: durationMs,
          retryable: true,
        }),
      });
    }
  }

  stop(): void {
    this.running = false;
  }
}
