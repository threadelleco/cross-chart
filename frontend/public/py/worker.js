// Web Worker that runs the Threadelle Python backend in the browser (GitHub Pages build).
// Loaded as a module worker by src/lib/browserBackend.ts. Files live next to this script:
//   pyodide/      Pyodide runtime and the Python packages the backend needs (copied at build time)
//   app.zip       backend/app, zipped at build time
//   bridge.py     calls the FastAPI app for each request
//   manifest.json list of packages to load
// Saved charts are kept in the browser (IndexedDB), mounted at /data.

import { loadPyodide } from "./pyodide/pyodide.mjs";

const base = new URL("./", import.meta.url);
const status = (text) => self.postMessage({ type: "status", text });

let py;
let handle;

function syncfs(populate) {
  return new Promise((resolve, reject) => py.FS.syncfs(populate, (err) => (err ? reject(err) : resolve())));
}

async function boot() {
  status("Loading Python…");
  const manifest = await (await fetch(new URL("manifest.json", base))).json();
  py = await loadPyodide({ indexURL: new URL("pyodide/", base).href });
  status("Loading the chart engine…");
  await py.loadPackage(
    [...manifest.packages, ...manifest.wheels.map((w) => new URL(`pyodide/${w}`, base).href)],
    { messageCallback: () => {} },
  );
  py.FS.mkdirTree("/data");
  py.FS.mount(py.FS.filesystems.IDBFS, {}, "/data");
  await syncfs(true);
  const zip = await (await fetch(new URL(`app.zip?v=${manifest.version}`, base))).arrayBuffer();
  py.unpackArchive(new Uint8Array(zip), "zip", { extractDir: "/backend" });
  const bridge = await (await fetch(new URL(`bridge.py?v=${manifest.version}`, base))).text();
  await py.runPythonAsync(bridge);
  handle = py.globals.get("handle");
  status("ready");
}

const ready = boot();
ready.catch((err) => status(`error: ${err?.message ?? err}`));

// One request at a time: Python is single-threaded, and saving to IndexedDB must not overlap.
let queue = Promise.resolve();

async function serve({ method, path, query, headers, body }) {
  await ready;
  const res = await handle(method, path, query ?? "", headers ?? [], new Uint8Array(body ?? new ArrayBuffer(0)));
  const [code, hdrs, bytes] = res.toJs({ depth: 3 });
  res.destroy();
  await syncfs(false); // only changed files are written
  const out = bytes.slice().buffer;
  return { status: code, headers: hdrs, body: out };
}

self.onmessage = (e) => {
  const { id, request } = e.data;
  queue = queue
    .then(() => serve(request))
    .then(
      (response) => self.postMessage({ type: "response", id, response }, [response.body]),
      (err) => self.postMessage({ type: "response", id, error: String(err?.message ?? err) }),
    );
};
