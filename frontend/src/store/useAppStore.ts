import { create } from "zustand";

import { api } from "../lib/api";
import type {
  ArtifactEntry,
  InterfaceOption,
  LogEntry,
  PayloadResultView,
  PayloadView,
  ProtocolOption,
  RunConfigInput,
  RunStatusView,
  RunSummaryView,
} from "../lib/types";

export type GlobalView = "run" | "history" | "settings";
export type WorkflowTab = "config" | "payloads" | "live" | "logs" | "analysis";
export type LogSubtab = "logs" | "prompts" | "anomalies" | "files";
export type PayloadFilter = "all" | "baseline" | "pcap" | "llm" | "mutation";

interface AppState {
  selectedGlobalView: GlobalView;
  selectedWorkflowTab: WorkflowTab;
  selectedLogSubtab: LogSubtab;
  payloadFilter: PayloadFilter;
  selectedPayloadId: string | null;
  protocols: ProtocolOption[];
  interfaces: InterfaceOption[];
  models: string[];
  ollamaConnected: boolean;
  status: RunStatusView;
  payloads: PayloadView[];
  logs: LogEntry[];
  artifacts: ArtifactEntry[];
  runHistory: RunSummaryView[];
  selectedRun: RunSummaryView | null;
  configDraft: RunConfigInput;
  autoScroll: boolean;
  loading: boolean;
  error: string | null;
  setSelectedGlobalView: (view: GlobalView) => void;
  setSelectedWorkflowTab: (tab: WorkflowTab) => void;
  setSelectedLogSubtab: (tab: LogSubtab) => void;
  setPayloadFilter: (filter: PayloadFilter) => void;
  selectPayload: (payloadId: string | null) => void;
  setConfigDraft: (patch: Partial<RunConfigInput>) => void;
  toggleAutoScroll: () => void;
  initialize: () => Promise<void>;
  startRun: () => Promise<void>;
  stopRun: () => Promise<void>;
  loadRun: (runId: string) => Promise<void>;
  connectWebSocket: () => void;
}

const defaultConfig: RunConfigInput = {
  target_host: "127.0.0.1",
  target_port: 80,
  transport: "TCP",
  protocol: "HTTP",
  interface_name: "",
  iterations: 10,
  ollama_model: "mistral",
  enable_pcap: false,
  pcap_path: null,
  custom_protocol: { message_format: "", encoding: "utf-8" },
};

let ws: WebSocket | null = null;

export const useAppStore = create<AppState>((set, get) => ({
  selectedGlobalView: "run",
  selectedWorkflowTab: "config",
  selectedLogSubtab: "logs",
  payloadFilter: "all",
  selectedPayloadId: null,
  protocols: [],
  interfaces: [],
  models: [],
  ollamaConnected: false,
  status: { state: "idle", current_iteration: 0, total_iterations: 0, outcome_counts: {}, pcap_payload_count: 0 },
  payloads: [],
  logs: [],
  artifacts: [],
  runHistory: [],
  selectedRun: null,
  configDraft: defaultConfig,
  autoScroll: true,
  loading: false,
  error: null,
  setSelectedGlobalView: (selectedGlobalView) => set({ selectedGlobalView }),
  setSelectedWorkflowTab: (selectedWorkflowTab) => set({ selectedGlobalView: "run", selectedWorkflowTab }),
  setSelectedLogSubtab: (selectedLogSubtab) => set({ selectedLogSubtab }),
  setPayloadFilter: (payloadFilter) => set({ payloadFilter }),
  selectPayload: (selectedPayloadId) => set({ selectedPayloadId }),
  setConfigDraft: (patch) => set((state) => ({ configDraft: { ...state.configDraft, ...patch } })),
  toggleAutoScroll: () => set((state) => ({ autoScroll: !state.autoScroll })),
  initialize: async () => {
    set({ loading: true, error: null });
    try {
      const [protocols, interfaces, models, status, payloads, logs, artifacts, runHistory] = await Promise.all([
        api.getProtocols(),
        api.getInterfaces(),
        api.getModels(),
        api.getStatus(),
        api.getPayloads(),
        api.getLogs(),
        api.getArtifacts(),
        api.getHistory(),
      ]);
      set((state) => ({
        protocols: protocols.items,
        interfaces: interfaces.items,
        models: models.items,
        ollamaConnected: models.connected,
        status,
        payloads,
        logs,
        artifacts,
        runHistory,
        configDraft: {
          ...state.configDraft,
          interface_name: state.configDraft.interface_name || interfaces.items[0]?.name || "",
          ollama_model: state.configDraft.ollama_model || models.items[0] || "mistral",
        },
        selectedPayloadId: state.selectedPayloadId || payloads[0]?.id || null,
        loading: false,
      }));
      get().connectWebSocket();
    } catch (error) {
      set({ loading: false, error: error instanceof Error ? error.message : "Failed to initialize app." });
    }
  },
  startRun: async () => {
    const response = await api.startRun(get().configDraft);
    set({
      status: response.status,
      selectedGlobalView: "run",
      selectedWorkflowTab: "live",
      payloads: [],
      logs: [],
      artifacts: [],
      selectedRun: null,
      selectedPayloadId: null,
      error: null,
    });
  },
  stopRun: async () => {
    const response = await api.stopRun();
    set({ status: response.status });
  },
  loadRun: async (runId) => {
    const run = await api.getRun(runId);
    set({ selectedRun: run, selectedGlobalView: "history" });
  },
  connectWebSocket: () => {
    if (ws && (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING)) {
      return;
    }
    const socketProtocol = window.location.protocol === "https:" ? "wss" : "ws";
    ws = new WebSocket(socketProtocol + "://" + window.location.host + "/ws");
    ws.onmessage = (message) => {
      const event = JSON.parse(message.data);
      const state = get();
      if (event.type === "status") {
        set({ status: event.payload });
        return;
      }
      if (event.type === "payload_inventory") {
        set((current) => ({
          payloads: event.payloads,
          selectedPayloadId:
            current.selectedPayloadId && event.payloads.some((payload: PayloadView) => payload.id === current.selectedPayloadId)
              ? current.selectedPayloadId
              : event.payloads[0]?.id ?? null,
        }));
        return;
      }
      if (event.type === "log") {
        set({ logs: [...state.logs, event.entry] });
        return;
      }
      if (event.type === "payload_result") {
        const result: PayloadResultView = {
          payload_id: event.payload_label,
          response: event.response_preview,
          outcome: event.outcome,
          latency: event.latency_ms,
          anomaly: event.anomaly,
          source: event.payload_source,
          seed_id: event.seed_source,
          crash_path: event.crash_path,
        };
        const currentPayload = state.payloads.find((item) => item.id === event.payload_label) ?? null;
        set({
          status: {
            ...state.status,
            state: "running",
            current_iteration: event.iteration,
            total_iterations: event.total_iterations,
            outcome_counts: event.outcome_counts,
            current_payload: currentPayload,
            current_result: result,
          },
          selectedPayloadId: currentPayload?.id ?? state.selectedPayloadId,
        });
        return;
      }
      if (event.type === "run_completed") {
        const summary = event.summary as RunSummaryView;
        set((current) => ({
          status: {
            ...current.status,
            state: summary.state,
            completed_at: summary.completed_at,
            outcome_counts: summary.outcome_counts,
          },
          runHistory: [summary, ...current.runHistory.filter((item) => item.run_id !== summary.run_id)],
          selectedRun: summary,
          artifacts: summary.artifacts,
          logs: summary.logs,
        }));
        return;
      }
      if (event.type === "run_error") {
        set({ status: event.status, error: event.error });
      }
    };
  },
}));
