/**
 * Browser-side client for the Threadelle backend.
 * Only the public base URL lives here; nothing secret is sent to the browser.
 */
export const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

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
  const res = await fetch(`${API_BASE_URL}${path}`, { cache: "no-store" });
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
  const res = await fetch(`${API_BASE_URL}/api/cross-stitch/patterns`, { method: "POST", body: form });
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
  `${API_BASE_URL}/api/cross-stitch/patterns/${id}/pdf/${profile}?page_size=${pageSize}&overlap=${overlap}`;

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
  export: ExportChoices;
  checklist: Checklist;
  pdfs_ready: Record<ProjectProfile, boolean>;
};

/** Extra PDF pages and marks for one project. */
export type ExportChoices = { guide: boolean; license: boolean; watermark: boolean };

export const CHECKLIST_ITEMS = ["title", "shop", "license", "watermark", "copyright", "guide", "colours"] as const;
export type ChecklistItem = (typeof CHECKLIST_ITEMS)[number];
export type Checklist = {
  items: Record<ChecklistItem, boolean>;
  status: "open" | "confirmed" | "skipped";
  updated_at: string | null;
};

export type PublishingSettings = {
  shop_name: string;
  license_text: string;
  connect_text: string;
  watermark_text: string;
  defaults: Omit<PublishingSettings, "defaults" | "limits">;
  limits: Record<string, number>;
  changed?: boolean;
  projects_updated?: number;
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
  const res = await fetch(`${API_BASE_URL}${path}`, { cache: "no-store", ...init });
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
const patchProject = (id: string, body: object) =>
  send<ProjectSummary>(projectPath(id), {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
export const setExportChoices = (id: string, choices: Partial<ExportChoices>) => patchProject(id, { export: choices });
export const setChecklist = (id: string, items?: Partial<Record<ChecklistItem, boolean>>, status?: Checklist["status"]) =>
  patchProject(id, { checklist: { items, status } });

export const getPublishing = () => getJson<PublishingSettings>("/api/settings/publishing");
export const savePublishing = (values: Partial<Pick<PublishingSettings, "shop_name" | "license_text" | "connect_text" | "watermark_text">>) =>
  send<PublishingSettings>("/api/settings/publishing", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(values),
  });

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
  `${API_BASE_URL}${projectPath(id)}/thumb.png?v=${encodeURIComponent(version)}`;
export const projectSourceUrl = (id: string, version: string) =>
  `${API_BASE_URL}${projectPath(id)}/source.png?v=${encodeURIComponent(version)}`;
export const projectPdfUrl = (id: string, profile: ProjectProfile) => `${API_BASE_URL}${projectPath(id)}/pdf/${profile}`;
export const projectZipUrl = (id: string) => `${API_BASE_URL}${projectPath(id)}/pdfs.zip`;
export const exportAllUrl = () => `${API_BASE_URL}/api/projects/export.zip`;
