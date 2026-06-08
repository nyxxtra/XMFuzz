import { cn, outcomeColor, runStateColor, sourceColor, toTitleCase } from "../lib/utils";
import type { OutcomeType, PayloadSource, RunState } from "../lib/types";

export function SourceBadge({ source }: { source: PayloadSource }) {
  return <span className={cn("badge badge-mono", sourceColor[source])}>{source}</span>;
}

export function StatusPill({ state }: { state: RunState }) {
  return <span className={cn("badge status-badge", runStateColor[state])}>{state}</span>;
}

export function OutcomeBadge({ outcome }: { outcome: OutcomeType }) {
  return <span className={cn("badge outcome-badge", outcomeColor[outcome])}>{toTitleCase(outcome)}</span>;
}
