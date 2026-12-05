import Link from "next/link";
import { CATEGORIES, MODULES } from "@/lib/modules";
import { SystemPanel } from "@/components/SystemPanel";

export default function Dashboard() {
  const modules = MODULES.filter((m) => m.phase !== null || m.ready);

  return (
    <div className="mx-auto max-w-6xl px-10 py-12">
      <header className="flex items-end justify-between border-b border-rule pb-8">
        <div>
          <p className="text-xs uppercase tracking-[0.2em] text-ink-faint">Studio</p>
          <h1 className="mt-2 font-display text-5xl tracking-tight">Good to see you.</h1>
          <p className="mt-3 max-w-xl text-ink-soft">
            Design, write, validate and publish crochet patterns from one workspace. Your files stay on this computer.
          </p>
        </div>
        <button
          type="button"
          disabled
          title="Project creation arrives in Phase 1"
          className="shrink-0 cursor-not-allowed whitespace-nowrap rounded-md bg-ink/80 px-5 py-2.5 text-sm text-paper opacity-60"
        >
          New project
        </button>
      </header>

      <section className="mt-10 grid gap-8 lg:grid-cols-[1fr_320px]">
        <div>
          <div className="flex flex-wrap items-baseline justify-between gap-3">
            <h2 className="font-display text-2xl">Recent projects</h2>
            <input
              type="search"
              disabled
              placeholder="Search projects"
              aria-label="Search projects (available in Phase 1)"
              className="w-56 cursor-not-allowed rounded-md border border-rule bg-paper px-3 py-1.5 text-sm placeholder:text-ink-faint"
            />
          </div>
          <div className="mt-4 rounded-xl border border-dashed border-rule bg-paper px-8 py-14 text-center">
            <p className="font-display text-xl">No projects yet</p>
            <p className="mx-auto mt-2 max-w-sm text-sm text-ink-soft">
              Projects, search and status tracking are built in Phase 1. The database table is already in place.
            </p>
          </div>

          <h2 className="mt-12 font-display text-2xl">Categories</h2>
          <ul className="mt-4 flex flex-wrap gap-2">
            {CATEGORIES.map((c) => (
              <li key={c} className="rounded-full border border-rule bg-paper px-4 py-1.5 text-sm text-ink-soft">
                {c}
              </li>
            ))}
          </ul>
        </div>

        <SystemPanel />
      </section>

      <section className="mt-14">
        <h2 className="font-display text-2xl">Studio modules</h2>
        <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {modules.map((m) => (
            <Link
              key={m.href}
              href={m.href}
              className="group rounded-xl border border-rule bg-paper p-6 transition hover:-translate-y-0.5 hover:border-ink/30 hover:shadow-[0_8px_24px_-12px_rgba(30,26,22,0.25)]"
            >
              <div className="flex items-center justify-between">
                <h3 className="font-display text-lg">{m.label}</h3>
                {m.ready ? (
                  <span className="rounded-full bg-sage-soft px-2 py-0.5 text-[11px] text-sage">Ready</span>
                ) : (
                  <span className="rounded-full bg-clay-soft px-2 py-0.5 text-[11px] text-clay">Phase {m.phase}</span>
                )}
              </div>
              <p className="mt-2 text-sm text-ink-soft">{m.summary}</p>
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}
