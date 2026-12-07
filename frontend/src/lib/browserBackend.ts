/**
 * Browser backend (GitHub Pages build): the real Python backend runs in a Web Worker with
 * Pyodide (public/py/worker.js), so the site needs no server. `browserFetch` has the same shape
 * as `fetch` for API paths, and returns a normal Response.
 */

type Pending = { resolve: (r: Response) => void; reject: (e: Error) => void };
type WorkerResponse = { status: number; headers: [string, string][]; body: ArrayBuffer };

const BASE_PATH = process.env.NEXT_PUBLIC_BASE_PATH ?? "";

let worker: Worker | null = null;
let nextId = 1;
const pending = new Map<number, Pending>();
let engineStatus = "Starting…";
const listeners = new Set<(s: string) => void>();

function getWorker(): Worker {
  if (worker) return worker;
  worker = new Worker(`${BASE_PATH}/py/worker.js`, { type: "module" });
  worker.onmessage = (e: MessageEvent) => {
    const msg = e.data;
    if (msg.type === "status") {
      engineStatus = msg.text;
      listeners.forEach((l) => l(engineStatus));
      if (String(msg.text).startsWith("error")) {
        pending.forEach((p) => p.reject(new Error(`The chart engine could not start (${msg.text}).`)));
        pending.clear();
      }
      return;
    }
    const p = pending.get(msg.id);
    if (!p) return;
    pending.delete(msg.id);
    if (msg.error) return p.reject(new Error(msg.error));
    const r = msg.response as WorkerResponse;
    p.resolve(new Response(r.status === 204 ? null : r.body, { status: r.status, headers: r.headers }));
  };
  return worker;
}

/** "Loading Python…", "ready", "error: …". */
export function onEngineStatus(listener: (s: string) => void): () => void {
  getWorker();
  listeners.add(listener);
  listener(engineStatus);
  return () => listeners.delete(listener);
}

export async function browserFetch(path: string, init: RequestInit = {}): Promise<Response> {
  const url = new URL(path, "http://browser");
  const method = (init.method ?? "GET").toUpperCase();
  // Let the browser encode the body (FormData -> multipart with boundary, string, Blob).
  const req = new Request(url, { method, headers: init.headers, body: init.body });
  const body = method === "GET" || method === "HEAD" ? new ArrayBuffer(0) : await req.arrayBuffer();
  const headers: [string, string][] = [];
  req.headers.forEach((v, k) => headers.push([k, v]));
  const w = getWorker();
  const id = nextId++;
  return new Promise<Response>((resolve, reject) => {
    pending.set(id, { resolve, reject });
    w.postMessage(
      { id, request: { method, path: url.pathname, query: url.search.replace(/^\?/, ""), headers, body } },
      [body],
    );
  });
}

/** Saves a backend file (PDF, zip) to the user's Downloads, like clicking a server link. */
export async function browserDownload(path: string): Promise<void> {
  const res = await browserFetch(path);
  if (!res.ok) {
    let detail = `Download failed (${res.status})`;
    try {
      const b = await res.json();
      if (typeof b.detail === "string") detail = b.detail;
    } catch {}
    throw new Error(detail);
  }
  const cd = res.headers.get("content-disposition") ?? "";
  const name = /filename="?([^";]+)"?/.exec(cd)?.[1] ?? path.split("/").pop() ?? "download";
  const blob = await res.blob();
  const href = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = href;
  a.download = name;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(href), 60_000);
}
