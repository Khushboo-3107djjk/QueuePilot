"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useApiKey } from "@/components/Navbar";
import { fetchHealth, fetchJobs, HealthResponse, Job } from "@/lib/api";

export default function OverviewPage() {
  const [apiKey] = useApiKey();
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchHealth()
      .then(setHealth)
      .catch(() => setHealth({ status: "unreachable", database: "unknown", redis: "unknown" }));
  }, []);

  useEffect(() => {
    if (!apiKey) return;
    fetchJobs(apiKey, "all", 10, 0)
      .then((data) => {
        setJobs(data.items);
        setTotal(data.total);
        setError(null);
      })
      .catch((err) => setError(err.message));
  }, [apiKey]);

  const completed = jobs.filter((j) => j.status === "completed").length;
  const retrying = jobs.filter((j) => j.status === "retry_scheduled").length;
  const dlq = jobs.filter((j) => j.status === "dead_lettered").length;

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-white">System Overview</h1>
        <p className="mt-1 text-sm text-slate-400">
          Real-time control plane health and recent background job activity.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-4">
        <div className="rounded-lg border border-slate-800 bg-slate-900 p-4">
          <div className="text-xs uppercase text-slate-400">Control Plane</div>
          <div className="mt-2 text-xl font-semibold text-emerald-400">
            {health ? health.status : "checking..."}
          </div>
          <div className="mt-1 text-xs text-slate-500">
            DB: {health?.database ?? "-"} · Redis: {health?.redis ?? "-"}
          </div>
        </div>
        <div className="rounded-lg border border-slate-800 bg-slate-900 p-4">
          <div className="text-xs uppercase text-slate-400">Total Jobs</div>
          <div className="mt-2 text-2xl font-semibold text-white">{total}</div>
        </div>
        <div className="rounded-lg border border-slate-800 bg-slate-900 p-4">
          <div className="text-xs uppercase text-slate-400">Completed (recent)</div>
          <div className="mt-2 text-2xl font-semibold text-emerald-400">{completed}</div>
        </div>
        <div className="rounded-lg border border-slate-800 bg-slate-900 p-4">
          <div className="text-xs uppercase text-slate-400">Retrying / DLQ (recent)</div>
          <div className="mt-2 text-2xl font-semibold text-amber-400">
            {retrying} / <span className="text-rose-400">{dlq}</span>
          </div>
        </div>
      </div>

      {!apiKey && (
        <div className="rounded-lg border border-slate-800 bg-slate-900 p-4 text-sm text-slate-300">
          Enter your project API key in the top-right bar to load jobs.
        </div>
      )}

      {error && (
        <div className="rounded-lg border border-rose-800 bg-rose-950/50 p-4 text-sm text-rose-300">
          {error}
        </div>
      )}

      <div className="rounded-lg border border-slate-800 bg-slate-900">
        <div className="flex items-center justify-between border-b border-slate-800 px-4 py-3">
          <h2 className="text-sm font-semibold text-white">Recent Jobs</h2>
          <Link href="/jobs" className="text-xs text-emerald-400 hover:underline">
            View all
          </Link>
        </div>
        <div className="divide-y divide-slate-800">
          {jobs.length === 0 ? (
            <div className="p-6 text-center text-sm text-slate-500">No jobs found.</div>
          ) : (
            jobs.map((job) => (
              <Link
                key={job.id}
                href={`/jobs/${job.id}`}
                className="flex items-center justify-between px-4 py-3 text-sm hover:bg-slate-800/50"
              >
                <div>
                  <div className="font-medium text-white">{job.task_name}</div>
                  <div className="text-xs text-slate-500">{job.id}</div>
                </div>
                <div className="flex items-center gap-4">
                  <span className="text-xs text-slate-400">
                    Attempts: {job.attempt_count}/{job.max_retries}
                  </span>
                  <span className="rounded bg-slate-800 px-2 py-0.5 text-xs text-slate-200">
                    {job.status}
                  </span>
                </div>
              </Link>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
