"use client";

import { useEffect, useState } from "react";
import { getPublishing, savePublishing, type PublishingSettings } from "@/lib/api";

type Values = Pick<PublishingSettings, "shop_name" | "license_text" | "connect_text" | "watermark_text">;

const input = "w-full rounded-md border border-rule bg-white px-3 py-2 text-sm focus:border-ink/40 focus:outline-none";

export default function SettingsPage() {
  const [data, setData] = useState<PublishingSettings | null>(null);
  const [values, setValues] = useState<Values | null>(null);
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getPublishing()
      .then((d) => {
        setData(d);
        setValues({ shop_name: d.shop_name, license_text: d.license_text, connect_text: d.connect_text, watermark_text: d.watermark_text });
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Could not load the settings."));
  }, []);

  async function save(next: Values) {
    setBusy(true);
    setError(null);
    setNote(null);
    try {
      const d = await savePublishing(next);
      setData(d);
      setValues({ shop_name: d.shop_name, license_text: d.license_text, connect_text: d.connect_text, watermark_text: d.watermark_text });
      setNote(
        d.changed
          ? `Saved. The PDFs of ${d.projects_updated} saved chart${d.projects_updated === 1 ? "" : "s"} are being made again with the new text.`
          : "Nothing changed.",
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not save.");
    } finally {
      setBusy(false);
    }
  }

  const field = (key: keyof Values, label: string, hint: string, rows = 0) =>
    values && data ? (
      <label className="block text-sm">
        <span className="font-medium text-ink">{label}</span>
        <span className="ml-2 text-xs text-ink-faint">{hint}</span>
        <div className="mt-1">
          {rows ? (
            <textarea
              rows={rows}
              value={values[key]}
              maxLength={data.limits[key]}
              onChange={(e) => setValues({ ...values, [key]: e.target.value })}
              className={input}
            />
          ) : (
            <input
              value={values[key]}
              maxLength={data.limits[key]}
              onChange={(e) => setValues({ ...values, [key]: e.target.value })}
              className={input}
            />
          )}
        </div>
        <button
          type="button"
          onClick={() => setValues({ ...values, [key]: data.defaults[key] })}
          className="mt-1 text-xs text-ink-soft underline decoration-rule underline-offset-4 hover:text-floss"
        >
          Use the default text
        </button>
      </label>
    ) : null;

  return (
    <div className="mx-auto max-w-4xl px-10 py-12">
      <header className="border-b border-rule pb-8">
        <p className="text-xs uppercase tracking-[0.2em] text-floss">Settings</p>
        <h1 className="mt-2 font-display text-5xl tracking-tight">Shop and license</h1>
        <p className="mt-3 max-w-2xl text-ink-soft">
          These texts go into every PDF: the terms of use page, the &ldquo;Let&rsquo;s connect&rdquo; note at the end of the
          step-by-step guide, and the sample watermark. Write <code className="rounded bg-aida px-1">{"{shop}"}</code> where
          the shop name should appear. The copyright line at the bottom of every page stays &ldquo;Copyright ©2026
          QuietCrossStitch&rdquo;.
        </p>
      </header>

      {error ? <p className="mt-6 text-sm text-floss" role="alert">{error}</p> : null}
      {!values ? (
        !error && <p className="mt-6 text-sm text-ink-faint">Loading…</p>
      ) : (
        <form
          className="mt-10 space-y-6 rounded-xl border border-rule bg-paper p-6"
          onSubmit={(e) => {
            e.preventDefault();
            save(values);
          }}
        >
          {field("shop_name", "Shop name", "credited on the license page and in the watermark")}
          {field("license_text", "License (terms of use)", "lines starting with • become bullet points", 9)}
          {field("connect_text", "Let's connect", "last part of the step-by-step guide; social links, review request", 3)}
          {field("watermark_text", "Sample watermark", "only on projects where the watermark is switched on")}
          <div className="flex flex-wrap items-center gap-4">
            <button type="submit" disabled={busy} className="rounded-md bg-ink px-5 py-2.5 text-sm text-paper disabled:opacity-60">
              {busy ? "Saving…" : "Save settings"}
            </button>
            {note ? <p className="text-sm text-fern">{note}</p> : null}
          </div>
          <p className="text-xs text-ink-faint">
            Saving updates the PDFs of every saved chart. The texts are kept in storage/settings.json and in every
            backup.
          </p>
        </form>
      )}
    </div>
  );
}
