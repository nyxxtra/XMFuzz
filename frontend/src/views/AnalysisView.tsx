import { useMemo } from "react";

import { useAppStore } from "../store/useAppStore";

function BarChart({ data, label }: { data: Array<{ key: string; value: number }>; label: string }) {
  const max = Math.max(1, ...data.map((item) => item.value));

  return (
    <div className="chart-card">
      <div className="section-heading">{label}</div>
      <svg className="metric-chart" viewBox="0 0 420 220" role="img" aria-label={label}>
        {data.map((item, index) => {
          const barWidth = 56;
          const gap = 24;
          const x = 28 + index * (barWidth + gap);
          const height = (item.value / max) * 140;
          const y = 168 - height;
          return (
            <g key={item.key}>
              <rect className="chart-bar-bg" height="140" rx="2" width={barWidth} x={x} y={28} />
              <rect className="chart-bar" height={height} rx="2" width={barWidth} x={x} y={y} />
              <text className="chart-value" x={x + barWidth / 2} y={y - 8}>
                {item.value}
              </text>
              <text className="chart-label" x={x + barWidth / 2} y="198">
                {item.key.toUpperCase()}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}

export function AnalysisView() {
  const selectedRun = useAppStore((state) => state.selectedRun);
  const status = useAppStore((state) => state.status);
  const livePayloads = useAppStore((state) => state.payloads);
  const payloads = selectedRun?.payloads ?? livePayloads;
  const results = selectedRun?.results ?? [];
  const outcomes = selectedRun?.outcome_counts ?? status.outcome_counts;
  const totalRequests = results.length || status.current_iteration;
  const anomalies = selectedRun?.anomalies ?? results.filter((item) => item.outcome !== "success").length;
  const crashRate = totalRequests ? Math.round((((outcomes.crash ?? 0) + (outcomes.failure ?? 0)) / totalRequests) * 100) : 0;

  const sourceDistribution = useMemo(() => {
    const counts = payloads.reduce<Record<string, number>>((acc, payload) => {
      acc[payload.source] = (acc[payload.source] ?? 0) + 1;
      return acc;
    }, {});

    return (["baseline", "pcap", "llm", "mutation"] as const).map((key) => ({
      key,
      value: counts[key] ?? 0,
    }));
  }, [payloads]);

  const outcomeDistribution = useMemo(
    () =>
      ["success", "timeout", "failure", "target_unreachable", "crash"].map((key) => ({
        key,
        value: outcomes[key] ?? 0,
      })),
    [outcomes],
  );

  const sourceEffectiveness = useMemo(() => {
    const grouped = payloads.reduce<Record<string, { total: number; anomalies: number }>>((acc, payload) => {
      acc[payload.source] = acc[payload.source] ?? { total: 0, anomalies: 0 };
      acc[payload.source].total += 1;
      const matched = results.find((item) => item.payload_id === payload.id);
      if (matched && matched.outcome !== "success") acc[payload.source].anomalies += 1;
      return acc;
    }, {});

    return Object.entries(grouped).sort((a, b) => b[1].anomalies - a[1].anomalies);
  }, [payloads, results]);

  const bestSource = sourceEffectiveness[0]?.[0] ?? "NO DATA";

  return (
    <div className="workspace-stack">
      <div className="workspace-header">
        <div>
          <div className="workspace-kicker">RUN WORKFLOW</div>
          <h1 className="workspace-title">ANALYSIS</h1>
        </div>
      </div>

      <div className="stat-grid">
        <div className="stat-card">
          <div className="stat-label">TOTAL REQUESTS</div>
          <div className="stat-value">{totalRequests}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">ANOMALIES</div>
          <div className="stat-value">{anomalies}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">CRASH RATE</div>
          <div className="stat-value">{crashRate}%</div>
        </div>
      </div>

      <div className="two-column">
        <BarChart data={sourceDistribution} label="PAYLOAD SOURCE DISTRIBUTION" />
        <BarChart data={outcomeDistribution} label="OUTCOME DISTRIBUTION" />
      </div>

      <section className="console-card">
        <div className="console-card-header">
          <div className="section-heading">INSIGHTS PANEL</div>
        </div>
        <div className="console-card-content two-column">
          <div className="info-block">
            <div className="info-label">BEST PERFORMING SOURCE</div>
            <div className="info-text">{bestSource.toUpperCase()}</div>
            <div className="info-text">Based on anomaly yield across observed payload results.</div>
          </div>
          <div className="info-block">
            <div className="info-label">ANOMALY CLUSTERS</div>
            <div className="info-text">
              {sourceEffectiveness
                .map(([source, info]) => `${source.toUpperCase()}: ${info.anomalies}/${info.total}`)
                .join(" | ") || "No anomaly clusters detected yet."}
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
