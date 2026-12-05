/**
 * Browser-side client for the Threadelle backend.
 * Only the public base URL lives here; provider API keys stay on the server.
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

export type ProviderStatus = {
  kind: "image" | "text";
  provider: string;
  adapter_available: boolean;
  api_key_present: boolean;
  verified: boolean;
};

export type SystemStatus = {
  version: string;
  database_backend: string;
  providers: { image: ProviderStatus; text: ProviderStatus };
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

export async function createCrossStitch(form: FormData): Promise<CrossStitchResult> {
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
  return (await res.json()) as CrossStitchResult;
}

export const crossStitchPdfUrl = (id: string, profile: string, pageSize: string, overlap: number) =>
  `${API_BASE_URL}/api/cross-stitch/patterns/${id}/pdf/${profile}?page_size=${pageSize}&overlap=${overlap}`;
