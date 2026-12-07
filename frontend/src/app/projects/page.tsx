"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { ApiImage, ApiLink } from "@/components/ApiAssets";
import {
  API_BASE_URL,
  BROWSER_BACKEND,
  backupNow,
  deleteProject,
  exportAllUrl,
  getBackups,
  importProjects,
  listProjects,
  projectPdfUrl,
  projectThumbUrl,
  projectZipUrl,
  renameProject,
  type BackupInfo,
  type ProjectSummary,
} from "@/lib/api";

const PAGE = 48;
const PDFS = [
  { key: "colour", label: "Colour" },
  { key: "bw", label: "B&W" },
  { key: "pk", label: "Pattern Keeper" },
] as const;

function formatDate(iso: string) {
  const d = new Date(iso);
  return Number.isNaN(d.getTime())
    ? ""
    : d.toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" }) +
        " · " +
        d.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" });
}

function formatSize(bytes: number) {
  return bytes > 1024 * 1024 ? `${(bytes / 1024 / 1024).toFixed(1)} MB` : `${Math.ceil(bytes / 1024)} KB`;
}

function ProjectCard({
  p,
  onRename,
  onDelete,
}: {
  p: ProjectSummary;
  onRename: (p: ProjectSummary) => void;
  onDelete: (p: ProjectSummary) => void;
}) {
  return (
    <li className="flex flex-col overflow-hidden rounded-xl border border-rule bg-paper" data-testid="project-card">
      <Link
        href={`/cross-stitch?project=${p.id}`}
        className="flex h-44 items-center justify-center border-b border-rule bg-white"
        title="Open to edit"
      >
        <ApiImage
          src={projectThumbUrl(p.id, p.updated_at)}
          alt={`${p.name} preview`}
          loading="lazy"
          className="max-h-40 max-w-[90%] object-contain [image-rendering:pixelated]"
        />
      </Link>
      <div className="flex flex-1 flex-col p-4">
        <h2 className="truncate font-display text-lg" title={p.name}>
          {p.name}
        </h2>
        <p className="mt-0.5 text-xs text-ink-soft">
          {p.width} × {p.height} · {p.colours} colours
          {p.designer ? ` · ${p.designer}` : ""}
        </p>
        <p className="mt-0.5 text-xs text-ink-faint">{formatDate(p.updated_at)}</p>

        <div className="mt-3 flex flex-wrap gap-1.5 text-xs">
          {PDFS.map((pdf) => (
            <ApiLink
              key={pdf.key}
              href={projectPdfUrl(p.id, pdf.key)}
              className="rounded-md border border-rule bg-white px-2 py-1 hover:border-ink/40"
              title={`Download the ${pdf.label} PDF`}
            >
              ↓ {pdf.label}
            </ApiLink>
          ))}
          <ApiLink
            href={projectZipUrl(p.id)}
            className="rounded-md border border-ink bg-ink px-2 py-1 text-paper hover:bg-floss hover:border-floss"
            title="All three PDFs in one zip file"
          >
            ↓ All 3 (zip)
          </ApiLink>
        </div>

        <div className="mt-auto flex items-center gap-3 pt-4 text-sm">
          <Link href={`/cross-stitch?project=${p.id}`} className="font-medium text-ink hover:text-floss">
            Open
          </Link>
          <button type="button" onClick={() => onRename(p)} className="text-ink-soft hover:text-ink">
            Rename
          </button>
          <button type="button" onClick={() => onDelete(p)} className="ml-auto text-ink-faint hover:text-floss">
            Delete
          </button>
        </div>
      </div>
    </li>
  );
}

export default function ProjectsPage() {
  const [query, setQuery] = useState("");
  const [items, setItems] = useState<ProjectSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [backups, setBackups] = useState<BackupInfo | null>(null);
  const [busy, setBusy] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  const load = useCallback(async (q: string, offset: number) => {
    setLoading(true);
    setError(null);
    try {
      const res = await listProjects(q, offset, PAGE);
      setItems((old) => (offset === 0 ? res.items : [...old, ...res.items]));
      setTotal(res.total);
    } catch (err) {
      setError(
        BROWSER_BACKEND
          ? `The chart engine could not start in this browser. ${err instanceof Error ? err.message : ""}`
          : `Cannot reach the backend at ${API_BASE_URL}. Start the app first.`,
      );
    } finally {
      setLoading(false);
    }
  }, []);

  // Search as you type, with a short pause so every key press is not a request.
  useEffect(() => {
    const t = setTimeout(() => load(query, 0), 250);
    return () => clearTimeout(t);
  }, [query, load]);

  useEffect(() => {
    getBackups().then(setBackups).catch(() => {});
  }, []);

  async function onRename(p: ProjectSummary) {
    const name = window.prompt("New name for this chart:", p.name)?.trim();
    if (!name || name === p.name) return;
    try {
      const updated = await renameProject(p.id, name);
      setItems((old) => old.map((i) => (i.id === p.id ? updated : i)));
      setNotice(`Renamed to “${updated.name}”. Its PDFs are being remade with the new name.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Rename failed.");
    }
  }

  async function onDelete(p: ProjectSummary) {
    if (!window.confirm(`Delete “${p.name}”?\n\n${BROWSER_BACKEND ? "It is removed from this browser." : "It is moved to the trash folder (storage\\cross_stitch_trash), not erased."}`)) return;
    try {
      await deleteProject(p.id);
      setItems((old) => old.filter((i) => i.id !== p.id));
      setTotal((t) => t - 1);
      setNotice(`“${p.name}” was deleted.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Delete failed.");
    }
  }

  async function onImport(file: File | undefined) {
    if (!file) return;
    setBusy(true);
    setError(null);
    try {
      const r = await importProjects(file);
      setNotice(
        `Restore finished: ${r.imported} added, ${r.skipped} already here` + (r.failed ? `, ${r.failed} could not be read` : "") + ".",
      );
      await load(query, 0);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Restore failed.");
    } finally {
      setBusy(false);
      if (fileRef.current) fileRef.current.value = "";
    }
  }

  async function onBackupNow() {
    setBusy(true);
    try {
      const r = await backupNow();
      setBackups(r);
      setNotice(r.made ? `Backup saved: ${r.made}` : "Nothing to back up yet.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Backup failed.");
    } finally {
      setBusy(false);
    }
  }

  const latest = backups?.files[0];

  return (
    <div className="mx-auto max-w-6xl px-10 py-12">
      <header className="flex flex-wrap items-end justify-between gap-6 border-b border-rule pb-8">
        <div>
          <p className="text-xs uppercase tracking-[0.2em] text-floss">Previous work</p>
          <h1 className="mt-2 font-display text-5xl tracking-tight">My charts</h1>
          <p className="mt-3 max-w-xl text-ink-soft">
            Every chart you make is saved here automatically, with its Colour, Black &amp; white and Pattern Keeper
            PDFs. Open one to change it, or download its PDFs again.
          </p>
        </div>
        <Link
          href="/cross-stitch?new=1"
          className="rounded-md bg-floss px-5 py-2.5 text-sm font-medium text-paper shadow-sm transition hover:bg-ink"
        >
          + New chart
        </Link>
      </header>

      <div className="mt-8 flex flex-wrap items-center gap-4">
        <input
          type="search"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search by name or designer…"
          aria-label="Search charts"
          className="w-full max-w-sm rounded-md border border-rule bg-white px-3 py-2 text-sm focus:border-ink/40 focus:outline-none"
        />
        <span className="text-sm text-ink-soft">
          {loading && !items.length ? "Loading…" : `${total} chart${total === 1 ? "" : "s"}`}
          {query ? ` matching “${query}”` : ""} · newest first
        </span>
      </div>

      {notice ? (
        <p className="mt-4 rounded-md bg-fern-soft px-4 py-2 text-sm text-fern" role="status">
          {notice}
        </p>
      ) : null}
      {error ? (
        <p className="mt-4 rounded-md bg-floss-soft px-4 py-2 text-sm text-floss" role="alert">
          {error}
        </p>
      ) : null}

      {!loading && !error && items.length === 0 ? (
        <div className="mt-10 rounded-xl border border-dashed border-rule bg-paper p-10 text-center text-ink-soft">
          {query ? "No chart matches this search." : "No charts yet. Make your first chart and it will appear here."}
        </div>
      ) : (
        <ul className="mt-6 grid gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {items.map((p) => (
            <ProjectCard key={p.id} p={p} onRename={onRename} onDelete={onDelete} />
          ))}
        </ul>
      )}

      {items.length < total ? (
        <div className="mt-8 text-center">
          <button
            type="button"
            disabled={loading}
            onClick={() => load(query, items.length)}
            className="rounded-md border border-rule bg-paper px-5 py-2 text-sm hover:border-ink/40 disabled:opacity-60"
          >
            {loading ? "Loading…" : `Show more (${total - items.length} left)`}
          </button>
        </div>
      ) : null}

      <section className="mt-14 rounded-xl border border-rule bg-paper p-6 text-sm" aria-labelledby="backup-title">
        <h2 id="backup-title" className="font-display text-lg">
          Backup and restore
        </h2>
        {BROWSER_BACKEND ? (
          <p className="mt-2 text-ink-soft">
            Your charts are saved in this browser only, on this device. Use Download all charts (zip) now and then
            to keep a safe copy; Restore adds them back here or in another browser.
          </p>
        ) : (
          <p className="mt-2 text-ink-soft">
            A backup of all charts is saved automatically every day
            {backups ? (
              <>
                {" "}in <code className="rounded bg-aida px-1 py-0.5 text-xs">{backups.folder}</code>
              </>
            ) : null}
            . The last {backups?.keep ?? 14} days are kept.
            {latest ? ` Latest: ${latest.name} (${formatSize(latest.size)}).` : ""}
          </p>
        )}
        <div className="mt-4 flex flex-wrap gap-3">
          <ApiLink href={exportAllUrl()} className="rounded-md bg-ink px-4 py-2 text-paper hover:bg-floss">
            Download all charts (zip)
          </ApiLink>
          <button
            type="button"
            disabled={busy}
            onClick={() => fileRef.current?.click()}
            className="rounded-md border border-rule bg-white px-4 py-2 hover:border-ink/40 disabled:opacity-60"
          >
            Restore from a backup zip…
          </button>
          <button
            type="button"
            disabled={busy}
            hidden={BROWSER_BACKEND}
            onClick={onBackupNow}
            className="rounded-md border border-rule bg-white px-4 py-2 hover:border-ink/40 disabled:opacity-60"
          >
            Back up now
          </button>
          <input
            ref={fileRef}
            type="file"
            accept=".zip,application/zip"
            className="hidden"
            aria-label="Backup zip file"
            onChange={(e) => onImport(e.target.files?.[0])}
          />
        </div>
        <p className="mt-3 text-xs text-ink-faint">
          Restoring only adds charts that are missing. Charts you already have are left as they are.
        </p>
      </section>
    </div>
  );
}
