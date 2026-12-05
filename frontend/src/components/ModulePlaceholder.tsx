import { MODULES } from "@/lib/modules";

/** Honest "not built yet" page for a studio module, listing its planned scope. */
export function ModulePlaceholder({ href }: { href: string }) {
  const m = MODULES.find((x) => x.href === href);
  if (!m) return null;
  return (
    <div className="mx-auto max-w-3xl px-10 py-12">
      <p className="text-xs uppercase tracking-[0.2em] text-ink-faint">Planned · Phase {m.phase}</p>
      <h1 className="mt-2 font-display text-5xl tracking-tight">{m.label}</h1>
      <p className="mt-3 text-ink-soft">{m.summary}</p>
      <div className="mt-10 rounded-xl border border-rule bg-paper p-8">
        <h2 className="font-display text-lg">What this module will do</h2>
        <ul className="mt-4 space-y-2 text-sm text-ink-soft">
          {m.planned.map((p) => (
            <li key={p} className="flex gap-3">
              <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-clay" />
              {p}
            </li>
          ))}
        </ul>
        <p className="mt-6 text-xs text-ink-faint">This module is not built yet. Nothing on this page is simulated.</p>
      </div>
    </div>
  );
}
