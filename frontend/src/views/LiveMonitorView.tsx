import { useEffect, useRef } from "react";

import { OutcomeBadge, SourceBadge } from "../components/Badges";
import { useAppStore } from "../store/useAppStore";

function outcomeValue(map: Record<string, number>, key: string) {
  return map[key] ?? 0;
}

export function LiveMonitorView() {
  const { status, logs, autoScroll, toggleAutoScroll, selectPayload } = useAppStore((state) => ({
    status: state.status,
    logs: state.logs,
    autoScroll: state.autoScroll,
    toggleAutoScroll: state.toggleAutoScroll,
    selectPayload: state.selectPayload,
  }));

  const currentPayload = status.current_payload;
  const currentResult = status.current_result;
  const terminalRef = useRef<HTMLDivElement | null>(null);
  const progress = status.total_iterations ? (status.current_iteration / status.total_iterations) * 100 : 0;

  useEffect(() => {
    if (!autoScroll || !terminalRef.current) return;
    terminalRef.current.scrollTop = terminalRef.current.scrollHeight;
  }, [autoScroll, logs]);

  return (
    <div className="workspace-stack">
      <div className="workspace-header">
        <div>
          <div className="workspace-kicker">RUN WORKFLOW</div>
          <h1 className="workspace-title">LIVE MONITOR</h1>
        </div>
        <button className={autoScroll ? "filter-btn is-active" : "filter-btn"} onClick={toggleAutoScroll} type="button">
          AUTO-SCROLL {autoScroll ? "ON" : "OFF"}
        </button>
      </div>

      <section className="console-card">
        <div className="console-card-content workspace-stack">
          <div className="progress-meta">
            <span>PROGRESS</span>
            <span>
              {status.current_iteration} / {status.total_iterations || 0}
            </span>
          </div>
          <div className="progress-bar">
            <div className="progress-fill" style={{ width: `${progress}%` }} />
          </div>
        </div>
      </section>

      <div className="live-grid">
        <section className="console-card">
          <div className="console-card-header">
            <div className="section-heading">TERMINAL STREAM</div>
          </div>
          <div ref={terminalRef} className="console-card-content terminal-panel terminal-stream">
            {logs.length ? (
              logs.map((entry, index) => (
                <button
                  key={`${entry.timestamp}-${index}`}
                  className="terminal-line"
                  onClick={() => {
                    if (entry.payload_label) selectPayload(entry.payload_label);
                  }}
                  type="button"
                >
                  <span className="terminal-time">{entry.timestamp}</span>
                  <span className="terminal-id">{entry.payload_label ?? "SYSTEM"}</span>
                  <span className="terminal-source">{entry.payload_source ?? "OPERATOR"}</span>
                  <span className="terminal-message">{entry.message}</span>
                </button>
              ))
            ) : (
              <div className="empty-panel">Terminal output will stream here during fuzzing.</div>
            )}
          </div>
        </section>

        <div className="workspace-stack">
          <div className="stat-grid">
            <div className="stat-card">
              <div className="stat-label">SUCCESS</div>
              <div className="stat-value">{outcomeValue(status.outcome_counts, "success")}</div>
            </div>
            <div className="stat-card">
              <div className="stat-label">FAIL</div>
              <div className="stat-value">{outcomeValue(status.outcome_counts, "failure")}</div>
            </div>
            <div className="stat-card">
              <div className="stat-label">TIMEOUT</div>
              <div className="stat-value">{outcomeValue(status.outcome_counts, "timeout")}</div>
            </div>
            <div className="stat-card">
              <div className="stat-label">UNREACHABLE</div>
              <div className="stat-value">{outcomeValue(status.outcome_counts, "target_unreachable")}</div>
            </div>
            <div className="stat-card">
              <div className="stat-label">CRASH</div>
              <div className="stat-value">{outcomeValue(status.outcome_counts, "crash")}</div>
            </div>
          </div>

          <section className="console-card">
            <div className="console-card-header">
              <div className="section-heading">CURRENT PAYLOAD</div>
            </div>
            <div className="console-card-content workspace-stack">
              {currentPayload ? (
                <>
                  <div className="inspector-row">
                    <SourceBadge source={currentPayload.source} />
                    {currentResult ? <OutcomeBadge outcome={currentResult.outcome} /> : null}
                  </div>
                  <pre className="terminal-panel inspector-pre">{currentPayload.content}</pre>
                  <div className="info-block">
                    <div className="info-label">MUTATION LINEAGE</div>
                    <div className="info-text">{currentPayload.seed_id ?? "ROOT PAYLOAD"}</div>
                    <div className="info-text">Payload ID: {currentPayload.id}</div>
                    <div className="info-text">Latency: {currentResult ? `${currentResult.latency.toFixed(2)} MS` : "PENDING"}</div>
                  </div>
                </>
              ) : (
                <div className="empty-panel">Waiting for the first payload to execute.</div>
              )}
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}
