import type {
  ArtifactEntry,
  InterfaceOption,
  LogEntry,
  PayloadView,
  ProtocolOption,
  RunConfigInput,
  RunStatusView,
  RunSummaryView,
} from "./types";

const jsonHeaders = {
  "Content-Type": "application/json",
};

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, init);
  if (!response.ok) {
    const payload = await response.text();
    throw new Error(payload || `Request failed: ${response.status}`);
  }
  return response.json() as Promise<T>;
}

export const api = {
  health: () => request<{ status: string }>("/health"),
  getProtocols: () => request<{ items: ProtocolOption[] }>("/protocols"),
  getInterfaces: () => request<{ items: InterfaceOption[] }>("/interfaces"),
  getModels: () => request<{ items: string[]; connected: boolean }>("/ollama/models"),
  getStatus: () => request<RunStatusView>("/run/status"),
  getPayloads: () => request<PayloadView[]>("/payloads"),
  getLogs: () => request<LogEntry[]>("/logs"),
  getArtifacts: () => request<ArtifactEntry[]>("/artifacts"),
  getHistory: () => request<RunSummaryView[]>("/run/history"),
  getRun: (runId: string) => request<RunSummaryView>(`/run/${runId}`),
  startRun: (config: RunConfigInput) => request<{ accepted: boolean; run_id: string; status: RunStatusView }>("/run/start", {
    method: "POST",
    headers: jsonHeaders,
    body: JSON.stringify(config),
  }),
  stopRun: () => request<{ accepted: boolean; status: RunStatusView }>("/run/stop", {
    method: "POST",
  }),
  artifactUrl: (path: string) => `/api/artifacts/file?path=${encodeURIComponent(path)}`,
};
