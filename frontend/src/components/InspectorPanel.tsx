import { OutcomeBadge, SourceBadge } from "./Badges";
import { useAppStore } from "../store/useAppStore";
import { formatDate, toTitleCase } from "../lib/utils";

function PayloadInspector() {
  const { selectedPayloadId, payloads, selectedRun, status, artifacts } = useAppStore((state) => ({
    selectedPayloadId: state.selectedPayloadId,
    payloads: state.payloads,
    selectedRun: state.selectedRun,
    status: state.status,
    artifacts: state.artifacts,
  }));

  const activePayloads = selectedRun?.payloads ?? payloads;
  const activeResults = selectedRun?.results ?? [];
  const payload =
    activePayloads.find((item) => item.id === selectedPayloadId) ??
    status.current_payload ??
    activePayloads[0] ??
    null;
  const result =
    activeResults.find((item) => item.payload_id === payload?.id) ??
    (status.current_result?.payload_id === payload?.id ? status.current_result : null);

  return (
    <>
      <div className="inspector-card">
        <div className="section-heading">PAYLOAD INSPECTOR</div>
        {payload ? (
          <div className="workspace-stack">
            <div className="inspector-row">
              <SourceBadge source={payload.source} />
              <span className="mono-label">{payload.id}</span>
            </div>
            <div className="info-block">
              <div className="info-label">PROVENANCE</div>
              <div className="info-text">Seed lineage: {payload.seed_id ?? "ORIGINAL BASELINE"}</div>
              <div className="info-text">PCAP origin: {payload.source === "pcap" ? "CAPTURE-DERIVED PAYLOAD" : "NO PCAP ORIGIN"}</div>
            </div>
            <div className="inspector-tabs">
              <div className="mini-tab is-active">RAW</div>
              <div className="mini-tab">HEX</div>
            </div>
            <pre className="terminal-panel inspector-pre">{payload.content}</pre>
          </div>
        ) : (
          <div className="empty-panel">Select a payload to inspect raw content and lineage.</div>
        )}
      </div>

      <div className="inspector-card">
        <div className="section-heading">CURRENT RESULT</div>
        {result ? (
          <div className="workspace-stack">
            <div className="inspector-row">
              <OutcomeBadge outcome={result.outcome} />
              <span className="mono-label">{result.latency.toFixed(2)} MS</span>
            </div>
            <div className="info-text">{result.response ?? "No response preview captured."}</div>
            <div className="info-text">{result.anomaly ? `Anomaly: ${toTitleCase(result.anomaly)}` : "No anomaly text recorded."}</div>
          </div>
        ) : (
          <div className="empty-panel">Result details appear here during execution or when reviewing a run.</div>
        )}
      </div>

      <div className="inspector-card">
        <div className="section-heading">RUN CONTEXT</div>
        <div className="workspace-stack">
          <div className="info-block">
            <div className="info-label">RUN ID</div>
            <div className="info-text">{selectedRun?.run_id ?? status.current_run_id ?? "NO ACTIVE RUN"}</div>
          </div>
          <div className="info-block">
            <div className="info-label">LAST UPDATE</div>
            <div className="info-text">{formatDate(selectedRun?.completed_at ?? status.completed_at ?? status.started_at)}</div>
          </div>
          <div className="info-block">
            <div className="info-label">ARTIFACT COUNT</div>
            <div className="info-text">{(selectedRun?.artifacts ?? artifacts).length}</div>
          </div>
        </div>
      </div>
    </>
  );
}

function HistoryInspector() {
  const { selectedRun } = useAppStore((state) => ({ selectedRun: state.selectedRun }));

  return (
    <div className="inspector-card">
      <div className="section-heading">RUN SNAPSHOT</div>
      {selectedRun ? (
        <div className="workspace-stack">
          <div className="info-block">
            <div className="info-label">TARGET</div>
            <div className="info-text">
              {selectedRun.config?.target_host}:{selectedRun.config?.target_port}
            </div>
          </div>
          <div className="info-block">
            <div className="info-label">PROTOCOL</div>
            <div className="info-text">{selectedRun.config?.protocol ?? "-"}</div>
          </div>
          <div className="info-block">
            <div className="info-label">RESULTS</div>
            <div className="info-text">{selectedRun.results.length}</div>
          </div>
          <div className="info-block">
            <div className="info-label">ANOMALIES</div>
            <div className="info-text">{selectedRun.anomalies}</div>
          </div>
        </div>
      ) : (
        <div className="empty-panel">Load a historical run to inspect its target, outcomes, and artifacts.</div>
      )}
    </div>
  );
}

function SettingsInspector() {
  const { protocols, interfaces, models } = useAppStore((state) => ({
    protocols: state.protocols,
    interfaces: state.interfaces,
    models: state.models,
  }));

  return (
    <div className="inspector-card">
      <div className="section-heading">RESOURCE INVENTORY</div>
      <div className="workspace-stack">
        <div className="info-block">
          <div className="info-label">PROTOCOL PROFILES</div>
          <div className="info-text">{protocols.map((item) => item.name).join(", ") || "NONE"}</div>
        </div>
        <div className="info-block">
          <div className="info-label">INTERFACES</div>
          <div className="info-text">{interfaces.map((item) => item.name).join(", ") || "NONE"}</div>
        </div>
        <div className="info-block">
          <div className="info-label">OLLAMA MODELS</div>
          <div className="info-text">{models.join(", ") || "NONE"}</div>
        </div>
      </div>
    </div>
  );
}

export function InspectorPanel() {
  const { selectedGlobalView } = useAppStore((state) => ({ selectedGlobalView: state.selectedGlobalView }));

  return (
    <aside className="inspector-panel">
      {selectedGlobalView === "history" ? <HistoryInspector /> : null}
      {selectedGlobalView === "settings" ? <SettingsInspector /> : null}
      {selectedGlobalView === "run" ? <PayloadInspector /> : null}
    </aside>
  );
}
