import { useEffect } from "react";

import { InspectorPanel } from "./components/InspectorPanel";
import { TopBar } from "./components/TopBar";
import { AnalysisView } from "./views/AnalysisView";
import { LiveMonitorView } from "./views/LiveMonitorView";
import { LogsArtifactsView } from "./views/LogsArtifactsView";
import { PayloadStrategyView } from "./views/PayloadStrategyView";
import { RunConfigurationView } from "./views/RunConfigurationView";
import { RunHistoryView } from "./views/RunHistoryView";
import { useAppStore, type WorkflowTab } from "./store/useAppStore";

const workflowTabs: Array<{ key: WorkflowTab; label: string }> = [
  { key: "config", label: "CONFIG" },
  { key: "payloads", label: "PAYLOADS" },
  { key: "live", label: "LIVE" },
  { key: "logs", label: "LOGS" },
  { key: "analysis", label: "ANALYSIS" },
];

function WorkflowTabs() {
  const { selectedWorkflowTab, setSelectedWorkflowTab } = useAppStore((state) => ({
    selectedWorkflowTab: state.selectedWorkflowTab,
    setSelectedWorkflowTab: state.setSelectedWorkflowTab,
  }));

  return (
    <div className="workflow-bar">
      <div className="page workflow-strip">
        {workflowTabs.map((tab) => (
          <button
            key={tab.key}
            className={selectedWorkflowTab === tab.key ? "workflow-tab is-active" : "workflow-tab"}
            onClick={() => setSelectedWorkflowTab(tab.key)}
            type="button"
          >
            {tab.label}
          </button>
        ))}
      </div>
    </div>
  );
}

function SettingsView() {
  const { protocols, interfaces, models, ollamaConnected, status } = useAppStore((state) => ({
    protocols: state.protocols,
    interfaces: state.interfaces,
    models: state.models,
    ollamaConnected: state.ollamaConnected,
    status: state.status,
  }));

  return (
    <div className="workspace-stack">
      <section className="console-card">
        <div className="section-heading">SYSTEM STATUS</div>
        <div className="stat-grid">
          <div className="stat-card">
            <div className="stat-label">OLLAMA</div>
            <div className="stat-value">{ollamaConnected ? "CONNECTED" : "DISCONNECTED"}</div>
          </div>
          <div className="stat-card">
            <div className="stat-label">RUN STATE</div>
            <div className="stat-value">{status.state.toUpperCase()}</div>
          </div>
          <div className="stat-card">
            <div className="stat-label">PROTOCOLS</div>
            <div className="stat-value">{protocols.length}</div>
          </div>
          <div className="stat-card">
            <div className="stat-label">INTERFACES</div>
            <div className="stat-value">{interfaces.length}</div>
          </div>
          <div className="stat-card">
            <div className="stat-label">MODELS</div>
            <div className="stat-value">{models.length}</div>
          </div>
        </div>
      </section>

      <section className="console-card">
        <div className="section-heading">OPERATOR NOTES</div>
        <div className="two-column">
          <div className="info-block">
            <div className="info-label">API SURFACE</div>
            <div className="info-text">FastAPI endpoints drive run control, history, payload inventory, logs, and artifact retrieval.</div>
          </div>
          <div className="info-block">
            <div className="info-label">LIVE TELEMETRY</div>
            <div className="info-text">WebSocket events feed the live console, update counters, and preserve run context across workflow tabs.</div>
          </div>
          <div className="info-block">
            <div className="info-label">OPERATOR MODEL</div>
            <div className="info-text">Use CONFIG to prepare runs, PAYLOADS to inspect provenance, LIVE to monitor execution, and ANALYSIS to review outcomes.</div>
          </div>
          <div className="info-block">
            <div className="info-label">DISPLAY INTENT</div>
            <div className="info-text">The console favors monochrome data density, green accents, and transparent lineage over decorative dashboard styling.</div>
          </div>
        </div>
      </section>
    </div>
  );
}

function MainWorkspace() {
  const { selectedGlobalView, selectedWorkflowTab } = useAppStore((state) => ({
    selectedGlobalView: state.selectedGlobalView,
    selectedWorkflowTab: state.selectedWorkflowTab,
  }));

  if (selectedGlobalView === "history") {
    return <RunHistoryView />;
  }

  if (selectedGlobalView === "settings") {
    return <SettingsView />;
  }

  if (selectedWorkflowTab === "config") return <RunConfigurationView />;
  if (selectedWorkflowTab === "payloads") return <PayloadStrategyView />;
  if (selectedWorkflowTab === "live") return <LiveMonitorView />;
  if (selectedWorkflowTab === "logs") return <LogsArtifactsView />;
  return <AnalysisView />;
}

export default function App() {
  const { initialize, loading, error, selectedGlobalView } = useAppStore((state) => ({
    initialize: state.initialize,
    loading: state.loading,
    error: state.error,
    selectedGlobalView: state.selectedGlobalView,
  }));

  useEffect(() => {
    void initialize();
  }, [initialize]);

  return (
    <div className="app-shell">
      <TopBar />
      {selectedGlobalView === "run" ? <WorkflowTabs /> : null}
      <div className="workspace-frame">
        <main className="page workspace-grid">
          <section className="workspace-main">
            {loading ? (
              <div className="console-card status-card">Loading operator console...</div>
            ) : error ? (
              <div className="console-card status-card status-card-error">{error}</div>
            ) : (
              <MainWorkspace />
            )}
          </section>
          <InspectorPanel />
        </main>
      </div>
    </div>
  );
}
