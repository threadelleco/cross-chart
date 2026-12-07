"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  CHECKLIST_ITEMS,
  getPublishing,
  setChecklist,
  setExportChoices,
  type ChecklistItem,
  type ExportChoices,
  type ProjectSummary,
} from "@/lib/api";

const COPYRIGHT = "Copyright ©2026 QuietCrossStitch";

/**
 * Pre-export checklist, saved with the project. Downloads unlock once it is confirmed
 * (every item ticked) or skipped. The three switches change what goes into the PDFs.
 */
export function ExportChecklist({
  project,
  title,
  onChange,
}: {
  project: ProjectSummary;
  title: string;
  onChange: (p: ProjectSummary) => void;
}) {
  const [shop, setShop] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const cl = project.checklist;
  const ex = project.export;

  useEffect(() => {
    getPublishing()
      .then((s) => setShop(s.shop_name))
      .catch(() => setShop(null));
  }, []);

  async function run(job: Promise<ProjectSummary>) {
    setBusy(true);
    setError(null);
    try {
      onChange(await job);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not save.");
    } finally {
      setBusy(false);
    }
  }

  const tick = (item: ChecklistItem, value: boolean) => run(setChecklist(project.id, { [item]: value }));
  const choose = (key: keyof ExportChoices, value: boolean) =>
    run(setExportChoices(project.id, { [key]: value }));

  const toggle = (key: keyof ExportChoices, on: string, off: string) => (
    <label className="ml-2 inline-flex items-center gap-1.5 rounded border border-rule bg-white px-2 py-0.5 text-xs">
      <input type="checkbox" checked={ex[key]} disabled={busy} onChange={(e) => choose(key, e.target.checked)} />
      {ex[key] ? on : off}
    </label>
  );

  const labels: Record<ChecklistItem, React.ReactNode> = {
    title: <>Title is final: &ldquo;{title}&rdquo;</>,
    shop: (
      <>
        Shop name is right: <strong>{shop ?? "…"}</strong>{" "}
        <Link href="/settings" className="text-xs text-ink-soft underline decoration-rule underline-offset-4 hover:text-floss">
          change
        </Link>
      </>
    ),
    license: <>License / terms of use page {toggle("license", "On", "Off")}</>,
    watermark: <>Watermark {toggle("watermark", "On: free sample PDF", "Off: full pattern for sale")}</>,
    copyright: <>Copyright footer on every page: &ldquo;{COPYRIGHT}&rdquo;</>,
    guide: <>Step-by-step &ldquo;how to use this pattern&rdquo; page {toggle("guide", "On", "Off")}</>,
    colours: <>Thread colours checked against the chart and thread key below</>,
  };

  const allTicked = CHECKLIST_ITEMS.every((k) => cl.items[k]);

  if (cl.status !== "open") {
    return (
      <div className="mt-4 flex flex-wrap items-center gap-3 rounded-lg border border-rule bg-white px-4 py-3 text-sm">
        <span className={cl.status === "confirmed" ? "text-fern" : "text-ink-soft"}>
          {cl.status === "confirmed" ? "✓ Checklist confirmed" : "Checklist skipped"}
        </span>
        <span className="text-xs text-ink-faint">
          Guide {ex.guide ? "on" : "off"} · License {ex.license ? "on" : "off"} · Watermark{" "}
          {ex.watermark ? "ON (sample)" : "off"}
        </span>
        <button
          type="button"
          disabled={busy}
          onClick={() => run(setChecklist(project.id, undefined, "open"))}
          className="ml-auto text-xs text-ink underline decoration-rule underline-offset-4 hover:text-floss"
        >
          Open checklist again
        </button>
      </div>
    );
  }

  return (
    <div className="mt-4 rounded-lg border border-floss/40 bg-white p-4" data-testid="export-checklist">
      <p className="text-sm font-medium">Before you download: check these</p>
      <p className="mt-0.5 text-xs text-ink-faint">Saved with this chart. Confirm when all are ticked, or skip.</p>
      <ul className="mt-3 space-y-2 text-sm">
        {CHECKLIST_ITEMS.map((k) => (
          <li key={k} className="flex items-start gap-2">
            <input
              type="checkbox"
              className="mt-1"
              checked={cl.items[k]}
              disabled={busy}
              onChange={(e) => tick(k, e.target.checked)}
              aria-label={`Checked: ${k}`}
            />
            <span>{labels[k]}</span>
          </li>
        ))}
      </ul>
      <div className="mt-4 flex flex-wrap items-center gap-3">
        <button
          type="button"
          disabled={busy || !allTicked}
          onClick={() => run(setChecklist(project.id, undefined, "confirmed"))}
          className="rounded-md bg-ink px-4 py-2 text-sm text-paper disabled:opacity-50"
        >
          Confirm checklist
        </button>
        <button
          type="button"
          disabled={busy}
          onClick={() => run(setChecklist(project.id, undefined, "skipped"))}
          className="text-sm text-ink-soft underline decoration-rule underline-offset-4 hover:text-floss"
        >
          Skip for now
        </button>
        {error ? <span className="text-sm text-floss" role="alert">{error}</span> : null}
      </div>
    </div>
  );
}
