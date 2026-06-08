import { Button } from "./ui/button";
import { StatusPill } from "./Badges";
import { useAppStore } from "../store/useAppStore";

const globalNav = [
  { key: "run", label: "RUN" },
  { key: "history", label: "HISTORY" },
  { key: "settings", label: "SETTINGS" },
] as const;

export function TopBar() {
  const { ollamaConnected, status, loading, startRun, stopRun, selectedGlobalView, setSelectedGlobalView } = useAppStore((state) => ({
    ollamaConnected: state.ollamaConnected,
    status: state.status,
    loading: state.loading,
    startRun: state.startRun,
    stopRun: state.stopRun,
    selectedGlobalView: state.selectedGlobalView,
    setSelectedGlobalView: state.setSelectedGlobalView,
  }));

  return (
    <header className="topbar">
      <div className="page topbar-grid">
        <div className="topbar-brand">
          <div className="brand-mark">■ XMFuzz+</div>
          <div className="brand-subtitle">PYTHON FUZZING OPERATOR CONSOLE</div>
        </div>

        <nav className="topbar-nav" aria-label="Global navigation">
          {globalNav.map((item) => (
            <button
              key={item.key}
              className={selectedGlobalView === item.key ? "global-nav-item is-active" : "global-nav-item"}
              onClick={() => setSelectedGlobalView(item.key)}
              type="button"
            >
              {item.label}
            </button>
          ))}
        </nav>

        <div className="topbar-actions">
          <div className={ollamaConnected ? "status-chip badge-pass" : "status-chip badge-fail"}>
            <span className="status-chip-label">OLLAMA</span>
            <span>{ollamaConnected ? "CONNECTED" : "DISCONNECTED"}</span>
          </div>

          <div className="status-chip">
            <span className="status-chip-label">RUN</span>
            <StatusPill state={status.state} />
          </div>

          <Button className="btn btn-primary" disabled={loading || status.state === "running"} onClick={() => void startRun()}>
            START RUN
          </Button>
          <Button className="btn btn-danger" disabled={status.state !== "running"} onClick={() => void stopRun()}>
            STOP
          </Button>
        </div>
      </div>
    </header>
  );
}
