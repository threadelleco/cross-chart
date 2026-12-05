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
