"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { useApiKey } from "@/components/Navbar";
import { fetchJobDetail, JobDetail, replayJob } from "@/lib/api";

export default function JobDetailPage() {
  const params = useParams<{ id: string }>();
  const [apiKey] = useApiKey();
  const [job, setJob] = useState<JobDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [replaying, setReplaying] = useState(false);

  const loadJob = () => {
    if (!apiKey || !params.id) return;
    fetchJobDetail(apiKey, params.id)
      .then((data) => {
        setJob(data);
        setError(null);
      })
      .catch((err) => setError(err.message));
  };

  useEffect(() => {
    loadJob();
  }, [apiKey, params.id]);

  const handleReplay = async () => {
    if (!apiKey || !job) return;
    setReplaying(true);
    try {
      await replayJob(apiKey, job.id);
      loadJob();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Replay failed");
    } finally {
      setReplaying(false);
    }
  };

  if (error) {
    return (
      <div className="rounded-lg border border-rose-800 bg-rose-950/50 p-4 text-sm text-rose-300">
        {error}
      </div>
    );
  }

  if (!job) {
    return <div className="text-sm text-slate-400">Loading job details...</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">{job.task_name}</h1>
          <p className="mt-1 text-xs text-slate-400">{job.id}</p>
        </div>
        <button
          onClick={handleReplay}
          disabled={replaying}
          className="rounded-md bg-emerald-600 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-500 disabled:opacity-50"
        >
          {replaying ? "Replaying..." : "Replay Job"}
        </button>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div className="rounded-lg border border-slate-800 bg-slate-900 p-4">
          <div className="text-xs uppercase text-slate-400">Status</div>
          <div className="mt-1 text-lg font-semibold text-white">{job.status}</div>
        </div>
        <div className="rounded-lg border border-slate-800 bg-slate-900 p-4">
          <div className="text-xs uppercase text-slate-400">Attempts</div>
          <div className="mt-1 text-lg font-semibold text-white">
            {job.attempt_count} / {job.max_retries}
          </div>
        </div>
        <div className="rounded-lg border border-slate-800 bg-slate-900 p-4">
          <div className="text-xs uppercase text-slate-400">Priority</div>
          <div className="mt-1 text-lg font-semibold text-white">{job.priority}</div>
        </div>
      </div>

      {job.last_error && (
        <div className="rounded-lg border border-rose-800 bg-rose-950/40 p-4">
          <div className="text-xs font-semibold uppercase text-rose-400">Last Error</div>
          <pre className="mt-2 whitespace-pre-wrap text-xs text-rose-200">{job.last_error}</pre>
        </div>
      )}

      <div className="rounded-lg border border-slate-800 bg-slate-900 p-4">
        <div className="text-xs font-semibold uppercase text-slate-400">Payload</div>
        <pre className="mt-2 overflow-x-auto text-xs text-slate-200">
          {JSON.stringify(job.payload, null, 2)}
        </pre>
      </div>

      <div className="rounded-lg border border-slate-800 bg-slate-900 p-4">
        <h2 className="text-sm font-semibold text-white">Execution Attempts</h2>
        <div className="mt-3 space-y-2">
          {job.attempts.length === 0 ? (
            <div className="text-xs text-slate-500">No attempts yet.</div>
          ) : (
            job.attempts.map((a) => (
              <div
                key={a.id}
                className="flex items-center justify-between rounded border border-slate-800 bg-slate-950 px-3 py-2 text-xs"
              >
                <div>
                  <span className="font-medium text-white">Attempt #{a.attempt_number}</span>
                  {a.error && <span className="ml-3 text-rose-400">{a.error}</span>}
                </div>
                <div className="flex items-center gap-3 text-slate-400">
                  {a.duration_ms !== null && <span>{a.duration_ms}ms</span>}
                  <span className="rounded bg-slate-800 px-2 py-0.5 text-slate-200">{a.status}</span>
                </div>
              </div>
            ))
          )}
        </div>
      </div>

      <div className="rounded-lg border border-slate-800 bg-slate-900 p-4">
        <h2 className="text-sm font-semibold text-white">Event Timeline</h2>
        <div className="mt-3 space-y-2">
          {job.events.map((ev) => (
            <div
              key={ev.id}
              className="flex items-center justify-between rounded border border-slate-800 bg-slate-950 px-3 py-2 text-xs"
            >
              <span className="font-medium text-emerald-400">{ev.event_type}</span>
              <span className="text-slate-400">{new Date(ev.created_at).toLocaleString()}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
