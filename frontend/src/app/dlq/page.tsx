"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useApiKey } from "@/components/Navbar";
import { fetchDlqJobs, Job, replayAllDlq } from "@/lib/api";

export default function DlqPage() {
  const [apiKey] = useApiKey();
  const [jobs, setJobs] = useState<Job[]>([]);
  const [total, setTotal] = useState(0);
  const [replaying, setReplaying] = useState(false);

  const loadDlq = () => {
    if (!apiKey) return;
    fetchDlqJobs(apiKey, 50)
      .then((data) => {
        setJobs(data.items);
        setTotal(data.total);
      })
      .catch(() => {});
  };

  useEffect(() => {
    loadDlq();
  }, [apiKey]);

  const handleBulkReplay = async () => {
    if (!apiKey) return;
    setReplaying(true);
    try {
      await replayAllDlq(apiKey);
      loadDlq();
    } finally {
      setReplaying(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Dead Letter Queue ({total})</h1>
          <p className="mt-1 text-sm text-slate-400">
            Jobs that exhausted retries or failed with non-retryable errors.
          </p>
        </div>
        <button
          onClick={handleBulkReplay}
          disabled={replaying || jobs.length === 0}
          className="rounded-md bg-emerald-600 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-500 disabled:opacity-50"
        >
          {replaying ? "Replaying..." : "Replay All"}
        </button>
      </div>

      <div className="divide-y divide-slate-800 rounded-lg border border-slate-800 bg-slate-900">
        {jobs.length === 0 ? (
          <div className="p-6 text-center text-sm text-slate-500">
            Dead Letter Queue is empty.
          </div>
        ) : (
          jobs.map((job) => (
            <Link
              key={job.id}
              href={`/jobs/${job.id}`}
              className="flex items-center justify-between px-4 py-3 text-sm hover:bg-slate-800/50"
            >
              <div>
                <div className="font-medium text-white">{job.task_name}</div>
                <div className="text-xs text-rose-400">{job.last_error || "Unknown error"}</div>
              </div>
              <span className="text-xs text-slate-400">
                Attempts: {job.attempt_count}/{job.max_retries}
              </span>
            </Link>
          ))
        )}
      </div>
    </div>
  );
}
