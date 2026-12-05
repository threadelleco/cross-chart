"use client";

import { useEffect, useState } from "react";
import { API_BASE_URL, getHealth, getSystemStatus, type Health, type ProviderStatus, type SystemStatus } from "@/lib/api";

function providerLabel(p: ProviderStatus): string {
  if (p.verified) return "Verified";
  if (!p.adapter_available) return "Not configured";
  if (!p.api_key_present) return "Key missing";
  return "Not yet verified";
}

/** Shows real backend health and AI configuration, read from the API. */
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
      .catch(() => setError(`Cannot reach the backend at ${API_BASE_URL}. Start it with scripts\\dev.ps1.`));
  }, []);

  const rows: [string, string][] = health && status
    ? [
        ["API", health.status === "ok" ? "Online" : "Degraded"],
        ["Database", `${status.database_backend} · ${health.database}`],
        ["Image AI", providerLabel(status.providers.image)],
        ["Text AI", providerLabel(status.providers.text)],
        ["Version", health.version],
      ]
    : [];

  return (
    <aside className="h-fit rounded-xl border border-rule bg-paper p-6" data-testid="system-panel">
      <h2 className="font-display text-lg">System</h2>
      {error ? (
        <p className="mt-3 text-sm text-clay">{error}</p>
      ) : !health ? (
        <p className="mt-3 text-sm text-ink-faint">Checking…</p>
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
