"use client";

import { useEffect, useState } from "react";
import { BROWSER_BACKEND } from "@/lib/api";
import { browserDownload, browserFetch } from "@/lib/browserBackend";

type LinkProps = Omit<React.AnchorHTMLAttributes<HTMLAnchorElement>, "href"> & { href: string };

/**
 * A download link to a backend file (PDF, zip). On a server build it is a plain link; in the
 * browser build the file is made by the in-browser backend and saved from memory.
 */
export function ApiLink({ href, onClick, children, ...rest }: LinkProps) {
  const [busy, setBusy] = useState(false);
  if (!BROWSER_BACKEND) {
    return (
      <a href={href} onClick={onClick} {...rest}>
        {children}
      </a>
    );
  }
  return (
    <a
      href={href}
      aria-busy={busy}
      onClick={(e) => {
        onClick?.(e);
        e.preventDefault();
        if (busy) return;
        setBusy(true);
        browserDownload(href)
          .catch((err) => window.alert(err instanceof Error ? err.message : "Download failed."))
          .finally(() => setBusy(false));
      }}
      {...rest}
      style={{ ...rest.style, cursor: busy ? "progress" : rest.style?.cursor }}
    >
      {children}
    </a>
  );
}

type ImgProps = Omit<React.ImgHTMLAttributes<HTMLImageElement>, "src"> & { src: string };

/** An image served by the backend (thumbnail, source picture). */
export function ApiImage({ src, alt, ...rest }: ImgProps) {
  const isApi = BROWSER_BACKEND && src.startsWith("/api/");
  const [url, setUrl] = useState<string | null>(null);
  useEffect(() => {
    if (!isApi) return;
    let cancelled = false;
    let made: string | null = null;
    browserFetch(src)
      .then((r) => (r.ok ? r.blob() : null))
      .then((b) => {
        if (!b || cancelled) return;
        made = URL.createObjectURL(b);
        setUrl(made);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
      if (made) URL.revokeObjectURL(made);
    };
  }, [src, isApi]);
  const shown = isApi ? url : src;
  // eslint-disable-next-line @next/next/no-img-element
  return shown ? <img src={shown} alt={alt} {...rest} /> : <span role="img" aria-label={alt} {...(rest as object)} />;
}
