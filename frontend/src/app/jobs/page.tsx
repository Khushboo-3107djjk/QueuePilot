"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useApiKey } from "@/components/Navbar";
import { fetchJobs, Job } from "@/lib/api";

const STATUSES = [
  "all",
  "pending",
  "running",
  "completed",
  "retry_scheduled",
  "dead_lettered",
];

export default function JobsPage() {
  const [apiKey] = useApiKey();
  const [statusFilter, setStatusFilter] = useState("all");
  const [jobs, setJobs] = useState<Job[]>([]);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!apiKey) return;
    fetchJobs(apiKey, statusFilter, 50, 0)
      .then((data) => {
        setJobs(data.items);
        setTotal(data.total);
        setError(null);
      })
      .catch((err) => setError(err.message));
  }, [apiKey, statusFilter]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">Jobs ({total})</h1>
          <p className="mt-1 text-sm text-slate-400">
            Search, filter, and inspect background job executions.
          </p>
        </div>
        <div className="flex gap-2">
          {STATUSES.map((s) => (
            <button
              key={s}
              onClick={() => setStatusFilter(s)}
              className={`rounded-md px-3 py-1.5 text-xs font-medium transition ${
                statusFilter === s
                  ? "bg-emerald-600 text-white"
                  : "border border-slate-700 bg-slate-900 text-slate-300 hover:bg-slate-800"
              }`}
            >
              {s}
            </button>
          ))}
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-800 bg-rose-950/50 p-4 text-sm text-rose-300">
          {error}
        </div>
      )}

      <div className="overflow-hidden rounded-lg border border-slate-800 bg-slate-900">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-slate-800 bg-slate-900/50 text-xs uppercase text-slate-400">
            <tr>
              <th className="px-4 py-3">Task</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Attempts</th>
              <th className="px-4 py-3">Created</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800">
            {jobs.length === 0 ? (
              <tr>
                <td colSpan={4} className="px-4 py-6 text-center text-slate-500">
                  No jobs found.
                </td>
              </tr>
            ) : (
              jobs.map((job) => (
                <tr key={job.id} className="hover:bg-slate-800/40">
                  <td className="px-4 py-3">
                    <Link href={`/jobs/${job.id}`} className="font-medium text-emerald-400 hover:underline">
                      {job.task_name}
                    </Link>
                    <div className="text-xs text-slate-500">{job.id}</div>
                  </td>
                  <td className="px-4 py-3">
                    <span className="rounded bg-slate-800 px-2 py-0.5 text-xs text-slate-200">
                      {job.status}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-slate-300">
                    {job.attempt_count}/{job.max_retries}
                  </td>
                  <td className="px-4 py-3 text-xs text-slate-400">
                    {new Date(job.created_at).toLocaleString()}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
