import { clsx } from "clsx";
import type { PayloadSource, OutcomeType, RunState } from "./types";

export function cn(...values: Array<string | false | null | undefined>) {
  return clsx(values);
}

export const sourceColor: Record<PayloadSource, string> = {
  baseline: "badge-source badge-source-baseline",
  pcap: "badge-source badge-source-pcap",
  llm: "badge-source badge-source-llm",
  mutation: "badge-source badge-source-mutation",
};

export const outcomeColor: Record<OutcomeType, string> = {
  success: "outcome-success",
  timeout: "outcome-timeout",
  failure: "outcome-failure",
  target_unreachable: "outcome-unreachable",
  crash: "outcome-crash",
  connection_failure: "outcome-failure",
};

export const runStateColor: Record<RunState, string> = {
  idle: "state-idle",
  running: "state-running",
  completed: "state-completed",
  error: "state-error",
};

export function formatDate(value?: string | null) {
  if (!value) return "-";
  return new Date(value).toLocaleString();
}

export function toTitleCase(value: string) {
  return value.replace(/_/g, " ").replace(/\b\w/g, (match) => match.toUpperCase());
}
