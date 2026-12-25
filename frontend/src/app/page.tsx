export default function Home() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center p-8">
      <div className="max-w-xl text-center">
        <h1 className="text-4xl font-bold tracking-tight text-white">
          QueuePilot
        </h1>
        <p className="mt-3 text-slate-400">
          Background Job Reliability &amp; Recovery Platform
        </p>
        <div className="mt-6 rounded-lg border border-slate-800 bg-slate-900 p-4 text-sm text-slate-300">
          Control Plane API:{" "}
          <code className="text-emerald-400">
            {process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}
          </code>
        </div>
      </div>
    </main>
  );
}
