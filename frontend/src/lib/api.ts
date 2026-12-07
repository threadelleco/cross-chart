/**
 * Browser-side client for the Threadelle backend.
 * Only the public base URL lives here; nothing secret is sent to the browser.
 */
import { browserFetch } from "./browserBackend";

/** True on the GitHub Pages build, where the backend runs inside the browser (see browserBackend.ts). */
export const BROWSER_BACKEND = process.env.NEXT_PUBLIC_BROWSER_BACKEND === "1";

export const API_BASE_URL = BROWSER_BACKEND
  ? "this browser"
  : process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

/** Prefix for API links. In the browser build they are plain paths, served by `apiFetch`. */
const API = BROWSER_BACKEND ? "" : API_BASE_URL;

/** `fetch` for an API path such as "/api/health". */
export function apiFetch(path: string, init?: RequestInit): Promise<Response> {
  return BROWSER_BACKEND ? browserFetch(path, init) : fetch(`${API_BASE_URL}${path}`, init);
}

export type Health = {
  status: "ok" | "degraded";
  app: string;
  version: string;
  environment: string;
  database: "ok" | "error";
  time: string;
};

export type SystemStatus = {
  version: string;
  database_backend: string;
};

async function getJson<T>(path: string): Promise<T> {
  const res = await apiFetch(path, { cache: "no-store" });
  if (!res.ok) throw new Error(`${path} returned ${res.status}`);
  return (await res.json()) as T;
}

export const getHealth = () => getJson<Health>("/api/health");
export const getSystemStatus = () => getJson<SystemStatus>("/api/system/status");

// ---------------------------------------------------------------- cross stitch

export type CrossStitchThread = {
  brand: string;
  code: string;
  name: string;
  rgb: [number, number, number];
  hex: string;
  symbol: string;
  count: number;
};

export type CrossStitchPattern = {
  pattern_type: "cross_stitch";
  width: number;
  height: number;
  info: { title: string; designer: string; copyright: string; fabric_count: number; strands: number; margin_in: number };
  palette: CrossStitchThread[];
  grid: number[][];
};

export type CrossStitchResult = {
  id: string;
  pattern: CrossStitchPattern;
  summary: {
    width: number;
    height: number;
    colours: number;
    stitches: number;
    empty_cells: number;
    finished_sizes: Record<string, { width_in: number; height_in: number }>;
    fabric_cut: { count: number; width_in: number; height_in: number; margin_in: number };
    skeins: Record<string, number>;
  };
  checks: { name: string; ok: boolean; message: string }[];
};

export async function createCrossStitch(form: FormData): Promise<ProjectResult> {
  const res = await apiFetch("/api/cross-stitch/patterns", { method: "POST", body: form });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (typeof body.detail === "string") detail = body.detail;
      else if (Array.isArray(body.detail)) detail = body.detail.map((d: { msg: string }) => d.msg).join("; ");
    } catch {}
    throw new Error(detail);
  }
  return (await res.json()) as ProjectResult;
}

export const crossStitchPdfUrl = (id: string, profile: string, pageSize: string, overlap: number) =>
  `${API}/api/cross-stitch/patterns/${id}/pdf/${profile}?page_size=${pageSize}&overlap=${overlap}`;

// ---------------------------------------------------------------- projects library

export type ProjectProfile = "colour" | "bw" | "pk";

export type ProjectSummary = {
  id: string;
  name: string;
  designer: string;
  width: number;
  height: number;
  colours: number;
  stitches: number;
  created_at: string;
  updated_at: string;
  build: { width?: number; max_colours?: number; min_stitches?: number };
  pdf: { page_size: string; overlap: number };
  pdfs_ready: Record<ProjectProfile, boolean>;
};

export type ProjectList = { total: number; offset: number; items: ProjectSummary[] };
export type ProjectResult = CrossStitchResult & { project: ProjectSummary };
export type BackupInfo = { folder: string; keep: number; made?: string | null; files: { name: string; size: number; made_at: string }[] };

async function errorDetail(res: Response): Promise<string> {
  let detail = `Request failed (${res.status})`;
  try {
    const body = await res.json();
    if (typeof body.detail === "string") detail = body.detail;
    else if (Array.isArray(body.detail)) detail = body.detail.map((d: { msg: string }) => d.msg).join("; ");
  } catch {}
  return detail;
}

async function send<T>(path: string, init: RequestInit): Promise<T> {
  const res = await apiFetch(path, { cache: "no-store", ...init });
  if (!res.ok) throw new Error(await errorDetail(res));
  return (res.status === 204 ? undefined : await res.json()) as T;
}

const projectPath = (id: string) => `/api/projects/${encodeURIComponent(id)}`;

export const listProjects = (q: string, offset = 0, limit = 48) =>
  getJson<ProjectList>(`/api/projects?q=${encodeURIComponent(q)}&offset=${offset}&limit=${limit}`);
export const getProject = (id: string) => send<ProjectResult>(projectPath(id), {});
export const renameProject = (id: string, name: string) =>
  send<ProjectSummary>(projectPath(id), {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name }),
  });
export const deleteProject = (id: string) => send<void>(projectPath(id), { method: "DELETE" });
export const rebuildProject = (id: string, form: FormData) =>
  send<ProjectResult>(`${projectPath(id)}/rebuild`, { method: "POST", body: form });
export const getBackups = () => getJson<BackupInfo>("/api/projects/backups");
export const backupNow = () => send<BackupInfo>("/api/projects/backups", { method: "POST" });
export const importProjects = (file: File) => {
  const form = new FormData();
  form.set("file", file);
  return send<{ imported: number; skipped: number; failed: number; ids: string[] }>("/api/projects/import", {
    method: "POST",
    body: form,
  });
};

export const projectThumbUrl = (id: string, version: string) =>
  `${API}${projectPath(id)}/thumb.png?v=${encodeURIComponent(version)}`;
export const projectSourceUrl = (id: string, version: string) =>
  `${API}${projectPath(id)}/source.png?v=${encodeURIComponent(version)}`;
export const projectPdfUrl = (id: string, profile: ProjectProfile) => `${API}${projectPath(id)}/pdf/${profile}`;
export const projectZipUrl = (id: string) => `${API}${projectPath(id)}/pdfs.zip`;
export const exportAllUrl = () => `${API}/api/projects/export.zip`;
