"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";

const STORAGE_KEY = "queuepilot_api_key";

export function useApiKey(): [string, (val: string) => void] {
  const [apiKey, setApiKey] = useState("");

  useEffect(() => {
    const saved = localStorage.getItem(STORAGE_KEY) || "";
    setApiKey(saved);
  }, []);

  const updateApiKey = (val: string) => {
    setApiKey(val);
    localStorage.setItem(STORAGE_KEY, val);
  };

  return [apiKey, updateApiKey];
}

export function Navbar() {
  const pathname = usePathname();
  const [apiKey, setApiKey] = useApiKey();

  const navItems = [
    { href: "/", label: "Overview" },
    { href: "/jobs", label: "Jobs" },
    { href: "/dlq", label: "Dead Letter Queue" },
  ];

  return (
    <header className="border-b border-slate-800 bg-slate-900/80 backdrop-blur">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-3">
        <div className="flex items-center gap-8">
          <Link href="/" className="text-lg font-bold tracking-tight text-white">
            QueuePilot
          </Link>
          <nav className="flex items-center gap-4 text-sm">
            {navItems.map((item) => {
              const active = pathname === item.href;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`rounded-md px-3 py-1.5 transition ${
                    active
                      ? "bg-slate-800 font-medium text-white"
                      : "text-slate-400 hover:text-white"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
          </nav>
        </div>
        <div className="flex items-center gap-2">
          <label htmlFor="api-key-input" className="text-xs text-slate-400">
            API Key
          </label>
          <input
            id="api-key-input"
            type="password"
            value={apiKey}
            onChange={(e) => setApiKey(e.target.value)}
            placeholder="qp_live_..."
            className="w-48 rounded-md border border-slate-700 bg-slate-950 px-2.5 py-1 text-xs text-slate-200 placeholder-slate-500 focus:border-emerald-500 focus:outline-none"
          />
        </div>
      </div>
    </header>
  );
}
