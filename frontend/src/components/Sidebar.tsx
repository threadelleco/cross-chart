"use client";

import Link from "next/link";
import { usePathname, useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { BackendBadge } from "./BackendBadge";
import { StitchMark } from "./StitchMark";

const ITEMS = [
  { href: "/", label: "Home" },
  { href: "/projects", label: "Previous work" },
  { href: "/cross-stitch", label: "New chart" },
  { href: "/settings", label: "Shop & license" },
];

/** A saved chart opened for editing (/cross-stitch?project=...) belongs to Previous work. */
function isActive(href: string, pathname: string, editingProject: boolean) {
  if (href === "/") return pathname === "/";
  if (href === "/projects") return pathname.startsWith("/projects") || (pathname.startsWith("/cross-stitch") && editingProject);
  if (href === "/cross-stitch") return pathname.startsWith("/cross-stitch") && !editingProject;
  return pathname.startsWith(href);
}

function Nav({ editingProject }: { editingProject: boolean }) {
  const pathname = usePathname();
  return (
    <nav className="flex flex-col gap-0.5" aria-label="Main">
      {ITEMS.map((item) => {
        const active = isActive(item.href, pathname, editingProject);
        return (
          <Link
            key={item.href}
            href={item.href}
            aria-current={active ? "page" : undefined}
            className={`rounded-md px-3 py-2 text-sm transition-colors ${
              active ? "bg-ink text-paper" : "text-ink-soft hover:bg-aida hover:text-ink"
            }`}
          >
            {item.label}
          </Link>
        );
      })}
    </nav>
  );
}

function NavWithParams() {
  return <Nav editingProject={useSearchParams().has("project")} />;
}

export function Sidebar() {
  return (
    <aside className="sticky top-0 flex h-screen w-64 shrink-0 flex-col border-r border-rule bg-paper px-5 py-7">
      <Link href="/" className="mb-10 flex items-center gap-3 px-2">
        <StitchMark className="h-9 w-9 shrink-0" />
        <span>
          <span className="block font-display text-2xl leading-none tracking-tight text-ink">Threadelle</span>
          <span className="mt-1 block text-[11px] uppercase tracking-[0.18em] text-floss">Cross Stitch</span>
        </span>
      </Link>

      <Suspense fallback={<Nav editingProject={false} />}>
        <NavWithParams />
      </Suspense>

      <div className="mt-auto px-2">
        <BackendBadge />
      </div>
    </aside>
  );
}
