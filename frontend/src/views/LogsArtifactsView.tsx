import { useMemo, useState } from "react";

import { OutcomeBadge, SourceBadge } from "../components/Badges";
import { api } from "../lib/api";
import { useAppStore } from "../store/useAppStore";

export function LogsArtifactsView() {
  const { logs, artifacts, selectedRun, selectedLogSubtab, setSelectedLogSubtab } = useAppStore((state) => ({
    logs: state.selectedRun?.logs ?? state.logs,
    artifacts: state.selectedRun?.artifacts ?? state.artifacts,
    selectedRun: state.selectedRun,
    selectedLogSubtab: state.selectedLogSubtab,
    setSelectedLogSubtab: state.setSelectedLogSubtab,
  }));

  const payloads = selectedRun?.payloads ?? useAppStore.getState().payloads;
  const results = selectedRun?.results ?? [];
  const [keyword, setKeyword] = useState("");

  const filteredLogs = useMemo(
    () => logs.filter((entry) => !keyword || entry.message.toLowerCase().includes(keyword.toLowerCase())),
    [keyword, logs],
  );

  const promptArtifacts = artifacts.filter((artifact) => artifact.kind === "prompt");
  const anomalies = results.filter((item) => item.outcome !== "success");

  return (
    <div className="workspace-stack">
      <div className="workspace-header">
        <div>
          <div className="workspace-kicker">RUN WORKFLOW</div>
          <h1 className="workspace-title">LOGS AND EVIDENCE</h1>
        </div>
        <input className="field search-field" placeholder="FILTER LOG SUMMARY" value={keyword} onChange={(event) => setKeyword(event.target.value)} />
      </div>

      <div className="filter-row">
        {(["logs", "prompts", "anomalies", "files"] as const).map((tab) => (
          <button
            key={tab}
            className={selectedLogSubtab === tab ? "filter-btn is-active" : "filter-btn"}
            onClick={() => setSelectedLogSubtab(tab)}
            type="button"
          >
            {tab.toUpperCase()}
          </button>
        ))}
      </div>

      <section className="console-card">
        <div className="console-card-content workspace-stack">
          {selectedLogSubtab === "logs"
            ? filteredLogs.map((entry, index) => (
                <details key={`${entry.timestamp}-${index}`} className="check-item" open={index === 0}>
                  <summary className="check-summary">
                    <span>{entry.timestamp}</span>
                    <span>{entry.level.toUpperCase()}</span>
                    <span>{entry.payload_label ?? "SYSTEM"}</span>
                    <span>{entry.message}</span>
                  </summary>
                  <div className="check-body">
                    <div className="info-text">Event: {entry.event ?? "N/A"}</div>
                    <div className="info-text">Payload: {entry.payload_label ?? "N/A"}</div>
                    <div className="info-text">Source: {entry.payload_source ?? "N/A"}</div>
                    <div className="info-text">Message: {entry.message}</div>
                  </div>
                </details>
              ))
            : null}

          {selectedLogSubtab === "prompts"
            ? promptArtifacts.map((artifact) => (
                <details key={artifact.path} className="check-item">
                  <summary className="check-summary">
                    <span>PROMPT</span>
                    <span>{artifact.label}</span>
                    <span>{artifact.kind.toUpperCase()}</span>
                    <span>{artifact.path}</span>
                  </summary>
                  <div className="check-body">
                    <a className="artifact-link" href={api.artifactUrl(artifact.path)} rel="noreferrer" target="_blank">
                      OPEN PROMPT ARTIFACT
                    </a>
                  </div>
                </details>
              ))
            : null}

          {selectedLogSubtab === "anomalies"
            ? anomalies.map((result) => {
                const payload = payloads.find((item) => item.id === result.payload_id);
                return (
                  <details key={result.payload_id} className="check-item">
                    <summary className="check-summary">
                      <span>{result.payload_id}</span>
                      <span>{result.outcome.toUpperCase()}</span>
                      <span>{payload?.source?.toUpperCase() ?? "UNKNOWN"}</span>
                      <span>{result.anomaly ?? "NO ANOMALY TEXT"}</span>
                    </summary>
                    <div className="check-body">
                      <div className="inspector-row">
                        <OutcomeBadge outcome={result.outcome} />
                        {payload ? <SourceBadge source={payload.source} /> : null}
                      </div>
                      <div className="info-text">Seed lineage: {payload?.seed_id ?? "ROOT"}</div>
                      <div className="info-text">Latency: {result.latency.toFixed(2)} MS</div>
                      {result.crash_path ? (
                        <a className="artifact-link" href={api.artifactUrl(result.crash_path)} rel="noreferrer" target="_blank">
                          OPEN REPLAY ASSET
                        </a>
                      ) : null}
                    </div>
                  </details>
                );
              })
            : null}

          {selectedLogSubtab === "files"
            ? artifacts.map((artifact) => (
                <details key={artifact.path} className="check-item">
                  <summary className="check-summary">
                    <span>{artifact.kind.toUpperCase()}</span>
                    <span>{artifact.label}</span>
                    <span>FILE</span>
                    <span>{artifact.path}</span>
                  </summary>
                  <div className="check-body">
                    <a className="artifact-link" href={api.artifactUrl(artifact.path)} rel="noreferrer" target="_blank">
                      OPEN FILE
                    </a>
                  </div>
                </details>
              ))
            : null}
        </div>
      </section>
    </div>
  );
}
