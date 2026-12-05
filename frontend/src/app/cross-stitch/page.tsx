"use client";

import { useEffect, useRef, useState } from "react";
import {
  API_BASE_URL,
  createCrossStitch,
  crossStitchPdfUrl,
  type CrossStitchPattern,
  type CrossStitchResult,
} from "@/lib/api";

const FABRIC_COUNTS = [11, 14, 16, 18];
const PROFILES = [
  { key: "colour", label: "Colour PDF", note: "Coloured squares with symbols, cover, instructions, thread key." },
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
  const [file, setFile] = useState<File | null>(null);
  const [sourceUrl, setSourceUrl] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<CrossStitchResult | null>(null);
  const [cell, setCell] = useState(6);
  const [symbols, setSymbols] = useState(true);
  const [pageSize, setPageSize] = useState("A4");
  const [overlap, setOverlap] = useState(3);

  function chooseFile(f: File | null) {
    setFile(f);
    setSourceUrl((old) => {
      if (old) URL.revokeObjectURL(old);
      return f ? URL.createObjectURL(f) : null;
    });
  }

  async function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!file) {
      setError("Choose an image first.");
      return;
    }
    const form = new FormData(e.currentTarget);
    form.set("file", file);
    setBusy(true);
    setError(null);
    try {
      const r = await createCrossStitch(form);
      setResult(r);
      setCell(Math.max(3, Math.min(12, Math.floor(900 / r.pattern.width))));
    } catch (err) {
      setError(err instanceof Error ? err.message : `Cannot reach the backend at ${API_BASE_URL}.`);
    } finally {
      setBusy(false);
    }
  }

  const s = result?.summary;
  const p = result?.pattern;

  return (
    <div className="mx-auto max-w-6xl px-10 py-12">
      <header className="border-b border-rule pb-8">
        <p className="text-xs uppercase tracking-[0.2em] text-ink-faint">Grid chart module</p>
        <h1 className="mt-2 font-display text-5xl tracking-tight">Cross Stitch</h1>
        <p className="mt-3 max-w-2xl text-ink-soft">
          Upload an image and get a counted cross stitch chart with DMC threads, stitch counts and three PDF editions.
          Colours are reduced and matched to DMC by a fixed colour algorithm on this computer. No AI is used and no
          image leaves this machine.
        </p>
      </header>

      <form onSubmit={onSubmit} className="mt-10 grid gap-8 lg:grid-cols-[1fr_320px]">
        <div className="rounded-xl border border-rule bg-paper p-6">
          <h2 className="font-display text-lg">1. Image</h2>
          <input
            type="file"
            accept="image/png,image/jpeg,image/webp,image/gif,image/bmp"
            onChange={(e) => chooseFile(e.target.files?.[0] ?? null)}
            className="mt-3 block w-full text-sm file:mr-4 file:rounded-md file:border-0 file:bg-ink file:px-4 file:py-2 file:text-paper"
            aria-label="Image file"
          />
          <p className="mt-2 text-xs text-ink-faint">PNG, JPEG, WEBP, GIF or BMP, up to 15 MB. Transparent areas stay unstitched.</p>
          {sourceUrl ? (
            // eslint-disable-next-line @next/next/no-img-element
            <img src={sourceUrl} alt="Uploaded source" className="mt-4 max-h-72 rounded-md border border-rule object-contain" />
          ) : null}
        </div>

        <div className="space-y-4 rounded-xl border border-rule bg-paper p-6">
          <h2 className="font-display text-lg">2. Settings</h2>
          <Field label="Title">
            <input name="title" defaultValue="Untitled cross stitch" maxLength={120} className={input} />
          </Field>
          <Field label="Designer">
            <input name="designer" maxLength={120} className={input} />
          </Field>
          <Field label="Copyright line" hint="e.g. 2026 Threadelle">
            <input name="copyright" maxLength={160} className={input} />
          </Field>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Width" hint="stitches">
              <input name="width" type="number" min={10} max={300} defaultValue={100} className={input} />
            </Field>
            <Field label="Max colours">
              <input name="max_colours" type="number" min={2} max={60} defaultValue={20} className={input} />
            </Field>
            <Field label="Fabric count">
              <select name="fabric_count" defaultValue={14} className={input}>
                {FABRIC_COUNTS.map((c) => (
                  <option key={c} value={c}>
                    {c} count
                  </option>
                ))}
              </select>
            </Field>
            <Field label="Strands">
              <select name="strands" defaultValue={2} className={input}>
                {[1, 2, 3].map((n) => (
                  <option key={n} value={n}>
                    {n}
                  </option>
                ))}
              </select>
            </Field>
          </div>
          <Field label="Merge colours under" hint="stitches (0 = keep all)">
            <input name="min_stitches" type="number" min={0} max={1000} defaultValue={0} className={input} />
          </Field>
          <button
            type="submit"
            disabled={busy}
            className="w-full rounded-md bg-ink px-5 py-2.5 text-sm text-paper disabled:opacity-60"
          >
            {busy ? "Making chart…" : "Make chart"}
          </button>
          {error ? <p className="text-sm text-clay" role="alert">{error}</p> : null}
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
            <h3 className="font-display text-lg">3. Download</h3>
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
            <div className="mt-4 grid gap-3 sm:grid-cols-3">
              {PROFILES.map((pr) => (
                <a
                  key={pr.key}
                  href={crossStitchPdfUrl(result.id, pr.key, pageSize, overlap)}
                  className="rounded-lg border border-rule bg-white p-4 transition hover:border-ink/40"
                >
                  <span className="font-medium">{pr.label}</span>
                  <span className="mt-1 block text-xs text-ink-soft">{pr.note}</span>
                </a>
              ))}
            </div>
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
                    <li key={c.name} className={c.ok ? "text-sage" : "text-clay"}>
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
