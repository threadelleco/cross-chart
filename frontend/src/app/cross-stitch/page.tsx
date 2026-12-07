"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useRef, useState } from "react";
import { ExportChecklist } from "@/components/ExportChecklist";
import {
  API_BASE_URL,
  createCrossStitch,
  crossStitchPdfUrl,
  getProject,
  projectSourceUrl,
  projectZipUrl,
  rebuildProject,
  type CrossStitchPattern,
  type ProjectResult,
} from "@/lib/api";

const FABRIC_COUNTS = [11, 14, 16, 18];
const PROFILES = [
  { key: "colour", label: "Colour PDF", note: "Coloured squares with symbols, cover, step-by-step guide, thread key, terms of use." },
  { key: "bw", label: "Black & white PDF", note: "Symbols only, ink-light, checked for zero colour." },
  { key: "pk", label: "Pattern Keeper PDF", note: "Whole chart on one large page plus thread key." },
];

function luminance([r, g, b]: [number, number, number]) {
  const c = [r, g, b].map((v) => {
    const s = v / 255;
    return s <= 0.04045 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
}

/** Draws the stitch grid exactly as stored in the pattern (no extra processing). */
function ChartCanvas({ pattern, cell, symbols }: { pattern: CrossStitchPattern; cell: number; symbols: boolean }) {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const canvas = ref.current;
    if (!canvas) return;
    const { width, height, grid, palette } = pattern;
    canvas.width = width * cell;
    canvas.height = height * cell;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    for (let r = 0; r < height; r++) {
      for (let c = 0; c < width; c++) {
        const v = grid[r][c];
        if (v < 0) continue;
        ctx.fillStyle = palette[v].hex;
        ctx.fillRect(c * cell, r * cell, cell, cell);
      }
    }
    if (cell >= 6) {
      ctx.lineWidth = 1;
      for (let i = 0; i <= Math.max(width, height); i++) {
        ctx.strokeStyle = i % 10 === 0 ? "rgba(0,0,0,0.75)" : "rgba(0,0,0,0.15)";
        if (i <= width) {
          ctx.beginPath();
          ctx.moveTo(i * cell + 0.5, 0);
          ctx.lineTo(i * cell + 0.5, height * cell);
          ctx.stroke();
        }
        if (i <= height) {
          ctx.beginPath();
          ctx.moveTo(0, i * cell + 0.5);
          ctx.lineTo(width * cell, i * cell + 0.5);
          ctx.stroke();
        }
      }
    }
    if (symbols && cell >= 10) {
      ctx.font = `bold ${Math.round(cell * 0.7)}px sans-serif`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      for (let r = 0; r < height; r++) {
        for (let c = 0; c < width; c++) {
          const v = grid[r][c];
          if (v < 0) continue;
          ctx.fillStyle = luminance(palette[v].rgb) < 0.18 ? "#fff" : "#000";
          ctx.fillText(palette[v].symbol, c * cell + cell / 2, r * cell + cell / 2 + 1);
        }
      }
    }
  }, [pattern, cell, symbols]);
  return <canvas ref={ref} className="block" aria-label="Stitch chart preview" />;
}

function Field({ label, hint, children }: { label: string; hint?: string; children: React.ReactNode }) {
  return (
    <label className="block text-sm">
      <span className="font-medium text-ink">{label}</span>
      {hint ? <span className="ml-2 text-xs text-ink-faint">{hint}</span> : null}
      <div className="mt-1">{children}</div>
    </label>
  );
}

const input = "w-full rounded-md border border-rule bg-white px-3 py-2 text-sm focus:border-ink/40 focus:outline-none";

export default function CrossStitchPage() {
  // useSearchParams needs a Suspense boundary (see next/dist/docs use-search-params.md).
  return (
    <Suspense fallback={<div className="px-10 py-12 text-ink-faint">Loading…</div>}>
      <ChartMakerRoute />
    </Suspense>
  );
}

/** Charts made in this browser tab, so switching the page to the new project does not fetch it again. */
const justMade = new Map<string, ProjectResult>();

function ChartMakerRoute() {
  const projectId = useSearchParams().get("project");
  // A new key gives a fresh page for each project (and for "new chart").
  return <ChartMaker key={projectId ?? "new"} projectId={projectId} />;
}

const cellFor = (width: number) => Math.max(3, Math.min(12, Math.floor(900 / width)));

function ChartMaker({ projectId }: { projectId: string | null }) {
  const router = useRouter();
  const cached = projectId ? justMade.get(projectId) ?? null : null;
  const [file, setFile] = useState<File | null>(null);
  const [sourceUrl, setSourceUrl] = useState<string | null>(
    cached ? projectSourceUrl(cached.id, cached.project.updated_at) : null,
  );
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ProjectResult | null>(cached);
  const [cell, setCell] = useState(cached ? cellFor(cached.pattern.width) : 6);
  const [symbols, setSymbols] = useState(true);
  const [pageSize, setPageSize] = useState(cached?.project.pdf.page_size ?? "A4");
  const [overlap, setOverlap] = useState(cached?.project.pdf.overlap ?? 3);
  const [loadingProject, setLoadingProject] = useState(Boolean(projectId && !cached));

  function show(r: ProjectResult) {
    setResult(r);
    setPageSize(r.project.pdf.page_size);
    setOverlap(r.project.pdf.overlap);
    setCell(cellFor(r.pattern.width));
  }

  // Open a saved project (?project=<id>).
  useEffect(() => {
    let cancelled = false;
    if (!projectId) return; // also refreshes a cached chart (it may have been renamed since)
    getProject(projectId)
      .then((r) => {
        if (cancelled) return;
        show(r);
        setSourceUrl(projectSourceUrl(r.id, r.project.updated_at));
      })
      .catch((err) => !cancelled && setError(err instanceof Error ? err.message : "Could not open this chart."))
      .finally(() => !cancelled && setLoadingProject(false));
    return () => {
      cancelled = true;
    };
  }, [projectId]);

  function chooseFile(f: File | null) {
    setFile(f);
    setSourceUrl((old) => {
      if (old?.startsWith("blob:")) URL.revokeObjectURL(old);
      if (f) return URL.createObjectURL(f);
      return result ? projectSourceUrl(result.id, result.project.updated_at) : null;
    });
  }

  async function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const editing = projectId && result?.id === projectId;
    if (!file && !editing) {
      setError("Choose an image first.");
      return;
    }
    const form = new FormData(e.currentTarget);
    if (file) form.set("file", file);
    setBusy(true);
    setError(null);
    try {
      if (editing) {
        show(await rebuildProject(projectId, form));
      } else {
        const r = await createCrossStitch(form);
        justMade.set(r.id, r);
        show(r);
        // From now on this page edits the saved project; it is listed under Previous work.
        router.replace(`/cross-stitch?project=${r.id}`, { scroll: false });
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : `Cannot reach the backend at ${API_BASE_URL}.`);
    } finally {
      setBusy(false);
    }
  }

  const s = result?.summary;
  const p = result?.pattern;
  const editing = Boolean(projectId && result?.id === projectId);
  const build = result?.project.build;

  return (
    <div className="mx-auto max-w-6xl px-10 py-12">
      <header className="border-b border-rule pb-8">
        <p className="text-xs uppercase tracking-[0.2em] text-floss">{editing ? "Saved chart" : "New chart"}</p>
        <h1 className="mt-2 font-display text-5xl tracking-tight">{editing && p ? p.info.title : "Cross Stitch"}</h1>
        {editing ? (
          <p className="mt-3 max-w-2xl text-ink-soft">
            This chart is saved in{" "}
            <Link href="/projects" className="text-ink underline decoration-rule underline-offset-4 hover:text-floss">
              Previous work
            </Link>
            . Change the settings (or choose a new picture) and press Update chart; the saved chart and its three PDFs
            are updated automatically.{" "}
            <Link href="/cross-stitch" className="text-floss hover:underline">
              Start a new chart instead
            </Link>
          </p>
        ) : (
          <p className="mt-3 max-w-2xl text-ink-soft">
            Upload an image and get a counted cross stitch chart with DMC threads, stitch counts and three PDF editions.
            Colours are reduced and matched to DMC by a fixed colour algorithm on this computer. No AI is used and no
            image leaves this machine. Every chart is saved automatically under Previous work.
          </p>
        )}
      </header>

      {loadingProject ? <p className="mt-6 text-sm text-ink-faint">Opening saved chart…</p> : null}

      <form
        key={editing && result ? `${result.id}-${result.project.updated_at}` : "new"}
        onSubmit={onSubmit}
        className="mt-10 grid gap-8 lg:grid-cols-[1fr_320px]"
      >
        <div className="rounded-xl border border-rule bg-paper p-6">
          <h2 className="font-display text-lg">1. Image</h2>
          <input
            type="file"
            accept="image/png,image/jpeg,image/webp,image/gif,image/bmp"
            onChange={(e) => chooseFile(e.target.files?.[0] ?? null)}
            className="mt-3 block w-full text-sm file:mr-4 file:rounded-md file:border-0 file:bg-ink file:px-4 file:py-2 file:text-paper"
            aria-label="Image file"
          />
          <p className="mt-2 text-xs text-ink-faint">
            PNG, JPEG, WEBP, GIF or BMP, up to 15 MB. Transparent areas stay unstitched.
            {editing ? " Leave empty to keep the saved picture." : ""}
          </p>
          {sourceUrl ? (
            // eslint-disable-next-line @next/next/no-img-element
            <img src={sourceUrl} alt="Uploaded source" className="mt-4 max-h-72 rounded-md border border-rule object-contain" />
          ) : null}
        </div>

        <div className="space-y-4 rounded-xl border border-rule bg-paper p-6">
          <h2 className="font-display text-lg">2. Settings</h2>
          <Field label="Title">
            <input name="title" defaultValue={editing && p ? p.info.title : "Untitled cross stitch"} maxLength={120} className={input} />
          </Field>
          <Field label="Designer">
            <input name="designer" defaultValue={editing && p ? p.info.designer : ""} maxLength={120} className={input} />
          </Field>
          <Field label="Copyright line" hint="e.g. 2026 Threadelle">
            <input name="copyright" defaultValue={editing && p ? p.info.copyright : ""} maxLength={160} className={input} />
          </Field>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Width" hint="stitches">
              <input name="width" type="number" min={10} max={300} defaultValue={(editing && build?.width) || 100} className={input} />
            </Field>
            <Field label="Max colours">
              <input name="max_colours" type="number" min={2} max={60} defaultValue={(editing && build?.max_colours) || 20} className={input} />
            </Field>
            <Field label="Fabric count">
              <select name="fabric_count" defaultValue={editing && p ? p.info.fabric_count : 14} className={input}>
                {FABRIC_COUNTS.map((c) => (
                  <option key={c} value={c}>
                    {c} count
                  </option>
                ))}
              </select>
            </Field>
            <Field label="Strands">
              <select name="strands" defaultValue={editing && p ? p.info.strands : 2} className={input}>
                {[1, 2, 3].map((n) => (
                  <option key={n} value={n}>
                    {n}
                  </option>
                ))}
              </select>
            </Field>
          </div>
          <Field label="Merge colours under" hint="stitches (0 = keep all)">
            <input name="min_stitches" type="number" min={0} max={1000} defaultValue={(editing && build?.min_stitches) || 0} className={input} />
          </Field>
          <button
            type="submit"
            disabled={busy}
            className="w-full rounded-md bg-ink px-5 py-2.5 text-sm text-paper disabled:opacity-60"
          >
            {busy ? (editing ? "Updating chart…" : "Making chart…") : editing ? "Update chart" : "Make chart"}
          </button>
          {error ? <p className="text-sm text-floss" role="alert">{error}</p> : null}
        </div>
      </form>

      {result && p && s ? (
        <section className="mt-12 space-y-8" data-testid="cross-stitch-result">
          <div className="flex flex-wrap items-baseline justify-between gap-4">
            <h2 className="font-display text-3xl">{p.info.title}</h2>
            <p className="text-sm text-ink-soft">
              {s.width} × {s.height} stitches · {s.colours} colours · {s.stitches.toLocaleString()} stitches
              {s.empty_cells ? ` · ${s.empty_cells.toLocaleString()} blank` : ""}
            </p>
          </div>

          <div className="rounded-xl border border-rule bg-paper p-6">
            <div className="flex flex-wrap items-baseline justify-between gap-3">
              <h3 className="font-display text-lg">3. Download</h3>
              <p className="text-xs text-fern">✓ Saved automatically with its PDFs in Previous work</p>
            </div>
            <div className="mt-3 flex flex-wrap items-center gap-4 text-sm">
              <label>
                Page size{" "}
                <select value={pageSize} onChange={(e) => setPageSize(e.target.value)} className="rounded-md border border-rule bg-white px-2 py-1">
                  <option value="A4">A4</option>
                  <option value="LETTER">US Letter</option>
                </select>
              </label>
              <label>
                Page overlap{" "}
                <select value={overlap} onChange={(e) => setOverlap(Number(e.target.value))} className="rounded-md border border-rule bg-white px-2 py-1">
                  {[0, 1, 2, 3, 4, 5].map((n) => (
                    <option key={n} value={n}>
                      {n} rows/cols
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <ExportChecklist
              project={result.project}
              title={p.info.title}
              onChange={(project) => setResult((r) => (r ? { ...r, project } : r))}
            />
            {result.project.checklist.status === "open" ? (
              <p className="mt-4 text-sm text-ink-faint">Downloads unlock after the checklist is confirmed or skipped.</p>
            ) : (
              <>
                <div className="mt-4 grid gap-3 sm:grid-cols-3">
                  {PROFILES.map((pr) => (
                    <a
                      key={pr.key}
                      href={crossStitchPdfUrl(result.id, pr.key, pageSize, overlap)}
                      className="rounded-lg border border-rule bg-white p-4 transition hover:border-ink/40"
                    >
                      <span className="font-medium">
                        {pr.label}
                        {result.project.export.watermark ? " (sample)" : ""}
                      </span>
                      <span className="mt-1 block text-xs text-ink-soft">{pr.note}</span>
                    </a>
                  ))}
                </div>
                <a href={projectZipUrl(result.id)} className="mt-3 inline-block text-sm text-ink underline decoration-rule underline-offset-4 hover:text-floss">
                  Download all three PDFs as one zip
                </a>
              </>
            )}

          </div>

          <div className="rounded-xl border border-rule bg-paper p-6">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <h3 className="font-display text-lg">Chart</h3>
              <div className="flex items-center gap-4 text-sm">
                <label className="flex items-center gap-2">
                  Zoom
                  <input type="range" min={3} max={20} value={cell} onChange={(e) => setCell(Number(e.target.value))} />
                </label>
                <label className="flex items-center gap-2">
                  <input type="checkbox" checked={symbols} onChange={(e) => setSymbols(e.target.checked)} />
                  Symbols (zoom 10+)
                </label>
              </div>
            </div>
            <div className="mt-4 max-h-[70vh] overflow-auto rounded-md border border-rule bg-white">
              <ChartCanvas pattern={p} cell={cell} symbols={symbols} />
            </div>
          </div>

          <div className="grid gap-8 lg:grid-cols-[1fr_320px]">
            <div className="rounded-xl border border-rule bg-paper p-6">
              <h3 className="font-display text-lg">Thread key</h3>
              <table className="mt-3 w-full text-sm">
                <thead className="text-left text-xs uppercase tracking-wide text-ink-faint">
                  <tr>
                    <th className="py-2">Symbol</th>
                    <th>DMC</th>
                    <th>Name</th>
                    <th className="text-right">Stitches</th>
                    <th className="text-right">Skeins (est.)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-rule">
                  {p.palette.map((t) => (
                    <tr key={t.code}>
                      <td className="py-1.5">
                        <span
                          className="inline-flex h-6 w-8 items-center justify-center rounded border border-rule font-bold"
                          style={{ background: t.hex, color: luminance(t.rgb) < 0.18 ? "#fff" : "#000" }}
                        >
                          {t.symbol}
                        </span>
                      </td>
                      <td>{t.code}</td>
                      <td>{t.name}</td>
                      <td className="text-right tabular-nums">{t.count.toLocaleString()}</td>
                      <td className="text-right tabular-nums">{s.skeins[t.code]}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="space-y-6">
              <div className="rounded-xl border border-rule bg-paper p-6 text-sm">
                <h3 className="font-display text-lg">Sizes</h3>
                <dl className="mt-3 divide-y divide-rule">
                  {Object.entries(s.finished_sizes).map(([count, size]) => (
                    <div key={count} className="flex justify-between py-1.5">
                      <dt className="text-ink-soft">{count} count</dt>
                      <dd>
                        {size.width_in.toFixed(1)} × {size.height_in.toFixed(1)} in
                      </dd>
                    </div>
                  ))}
                  <div className="flex justify-between py-1.5">
                    <dt className="text-ink-soft">Cut fabric ({s.fabric_cut.count} ct)</dt>
                    <dd>
                      {s.fabric_cut.width_in.toFixed(1)} × {s.fabric_cut.height_in.toFixed(1)} in
                    </dd>
                  </div>
                </dl>
              </div>
              <div className="rounded-xl border border-rule bg-paper p-6 text-sm">
                <h3 className="font-display text-lg">Checks</h3>
                <ul className="mt-3 space-y-1.5">
                  {result.checks.map((c) => (
                    <li key={c.name} className={c.ok ? "text-fern" : "text-floss"}>
                      {c.ok ? "✓" : "✗"} {c.message}
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          </div>
        </section>
      ) : null}
    </div>
  );
}
