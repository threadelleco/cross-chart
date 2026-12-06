"use client";

import { useEffect, useState } from "react";
import { getHealth } from "@/lib/api";

type State = { kind: "checking" } | { kind: "online"; version: string } | { kind: "offline" };

/** Live connection indicator. Polls the real /api/health endpoint. */
export function BackendBadge() {
  const [state, setState] = useState<State>({ kind: "checking" });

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
  const label =
    state.kind === "online" ? `Backend online · v${state.version}` : state.kind === "offline" ? "Backend offline" : "Checking backend…";

  return (
    <div className="flex items-center gap-2 text-xs text-ink-soft" role="status" data-testid="backend-badge">
      <span className={`h-2 w-2 rounded-full ${dot}`} />
      {label}
    </div>
  );
}
