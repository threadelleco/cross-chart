"use client";

import { useEffect, useState } from "react";
import { API_BASE_URL, BROWSER_BACKEND, getHealth, getSystemStatus, type Health, type SystemStatus } from "@/lib/api";

/** Shows real backend health, read from the API. */
export function SystemPanel() {
  const [health, setHealth] = useState<Health | null>(null);
  const [status, setStatus] = useState<SystemStatus | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([getHealth(), getSystemStatus()])
      .then(([h, s]) => {
        setHealth(h);
        setStatus(s);
      })
      .catch((err) =>
        setError(
          BROWSER_BACKEND
            ? `The chart engine could not start in this browser. ${err instanceof Error ? err.message : ""}`
            : `Cannot reach the backend at ${API_BASE_URL}. Start it with scripts\\dev.ps1.`,
        ),
      );
  }, []);

  const rows: [string, string][] = health && status
    ? [
        ["API", health.status === "ok" ? "Online" : "Degraded"],
        ["Database", `${status.database_backend} · ${health.database}`],
        ["Version", health.version],
      ]
    : [];

  return (
    <aside className="h-fit rounded-xl border border-rule bg-paper p-6" data-testid="system-panel">
      <h2 className="font-display text-lg">System</h2>
      {error ? (
        <p className="mt-3 text-sm text-floss">{error}</p>
      ) : !health ? (
        <p className="mt-3 text-sm text-ink-faint">
          {BROWSER_BACKEND ? "Starting the chart engine in your browser (first visit takes a little longer)…" : "Checking…"}
        </p>
      ) : (
        <dl className="mt-3 divide-y divide-rule text-sm">
          {rows.map(([k, v]) => (
            <div key={k} className="flex justify-between py-2">
              <dt className="text-ink-soft">{k}</dt>
              <dd className="font-medium">{v}</dd>
            </div>
          ))}
        </dl>
      )}
    </aside>
  );
}
