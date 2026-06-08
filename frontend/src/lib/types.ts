export type RunState = "idle" | "running" | "completed" | "error";
export type PayloadSource = "baseline" | "pcap" | "llm" | "mutation";
export type OutcomeType = "success" | "timeout" | "failure" | "target_unreachable" | "crash" | "connection_failure";

export interface ProtocolOption {
  name: string;
  description: string;
  transport: "TCP" | "UDP";
  default_port: number;
}

export interface InterfaceOption {
  name: string;
  ipv4: string | null;
}

export interface RunConfigInput {
  target_host: string;
  target_port: number;
  transport: "TCP" | "UDP";
  protocol: string;
  interface_name: string;
  iterations: number;
  ollama_model: string;
  enable_pcap: boolean;
  pcap_path: string | null;
  custom_protocol?: {
    message_format: string;
    encoding: string;
  } | null;
}

export interface PayloadView {
  id: string;
  content: string;
  source: PayloadSource;
  seed_id?: string | null;
  protocol: string;
  size: number;
}

export interface PayloadResultView {
  payload_id: string;
  response?: string | null;
  outcome: OutcomeType;
  latency: number;
  anomaly?: string | null;
  source: PayloadSource;
  seed_id?: string | null;
  crash_path?: string | null;
}

export interface ArtifactEntry {
  kind: string;
  path: string;
  label: string;
}

export interface LogEntry {
  timestamp: string;
  level: string;
  event?: string | null;
  message: string;
  payload_source?: string | null;
  payload_label?: string | null;
}

export interface RunStatusView {
  state: RunState;
  current_run_id?: string | null;
  started_at?: string | null;
  completed_at?: string | null;
  current_iteration: number;
  total_iterations: number;
  outcome_counts: Record<string, number>;
  current_payload?: PayloadView | null;
  current_result?: PayloadResultView | null;
  pcap_payload_count: number;
  error?: string | null;
}

export interface RunSummaryView {
  run_id: string;
  state: RunState;
  started_at?: string | null;
  completed_at?: string | null;
  config?: RunConfigInput | null;
  payloads: PayloadView[];
  results: PayloadResultView[];
  logs: LogEntry[];
  artifacts: ArtifactEntry[];
  outcome_counts: Record<string, number>;
  anomalies: number;
  error?: string | null;
}
