"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { MODULES } from "@/lib/modules";
import { BackendBadge } from "./BackendBadge";

export function Sidebar() {
  const pathname = usePathname();
  const items = [...MODULES, { href: "/settings", label: "Settings", phase: null }];

  return (
    <aside className="sticky top-0 flex h-screen w-64 shrink-0 flex-col border-r border-rule bg-paper px-5 py-7">
      <Link href="/" className="mb-10 block px-2">
        <span className="font-display text-2xl tracking-tight text-ink">Threadelle</span>
        <span className="mt-0.5 block text-[11px] uppercase tracking-[0.18em] text-ink-faint">Pattern Studio</span>
      </Link>

      <nav className="flex flex-col gap-0.5" aria-label="Studio">
        {items.map((item) => {
          const active = item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              aria-current={active ? "page" : undefined}
              className={`group flex items-center justify-between rounded-md px-3 py-2 text-sm transition-colors ${
                active ? "bg-ink text-paper" : "text-ink-soft hover:bg-linen hover:text-ink"
              }`}
            >
              <span>{item.label}</span>
              {item.phase ? (
                <span className={`text-[10px] tabular-nums ${active ? "text-paper/60" : "text-ink-faint"}`}>
                  P{item.phase}
                </span>
              ) : null}
            </Link>
          );
        })}
      </nav>

      <div className="mt-auto px-2">
        <BackendBadge />
      </div>
    </aside>
  );
}
