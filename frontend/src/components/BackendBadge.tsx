"use client";

import { useEffect, useState } from "react";
import { BROWSER_BACKEND, getHealth } from "@/lib/api";
import { onEngineStatus } from "@/lib/browserBackend";

type State = { kind: "checking" } | { kind: "online"; version: string } | { kind: "offline" };

/** Live connection indicator. Polls the real /api/health endpoint. */
export function BackendBadge() {
  const [state, setState] = useState<State>({ kind: "checking" });
  const [engine, setEngine] = useState<string | null>(null);

  // Browser build: show the in-browser engine's loading steps until it is ready.
  useEffect(() => (BROWSER_BACKEND ? onEngineStatus(setEngine) : undefined), []);

  useEffect(() => {
    let cancelled = false;
    const check = () =>
      getHealth()
        .then((h) => !cancelled && setState(h.status === "ok" ? { kind: "online", version: h.version } : { kind: "offline" }))
        .catch(() => !cancelled && setState({ kind: "offline" }));
    check();
    const id = setInterval(check, 15000);
    return () => {
      cancelled = true;
      clearInterval(id);
    };
  }, []);

  const dot = state.kind === "online" ? "bg-fern" : state.kind === "offline" ? "bg-floss" : "bg-ink-faint";
  const where = BROWSER_BACKEND ? "Chart engine" : "Backend";
  const label =
    state.kind === "online"
      ? `${where} online · v${state.version}`
      : state.kind === "offline"
        ? `${where} offline`
        : BROWSER_BACKEND && engine && engine !== "ready"
          ? engine
          : `Checking ${where.toLowerCase()}…`;

  return (
    <div className="flex items-center gap-2 text-xs text-ink-soft" role="status" data-testid="backend-badge">
      <span className={`h-2 w-2 rounded-full ${dot}`} />
      {label}
    </div>
  );
}
