import { formatDate } from "../lib/utils";
import { useAppStore } from "../store/useAppStore";

export function RunHistoryView() {
  const { runHistory, selectedRun, loadRun } = useAppStore((state) => ({
    runHistory: state.runHistory,
    selectedRun: state.selectedRun,
    loadRun: state.loadRun,
  }));

  return (
    <div className="workspace-stack">
      <div className="workspace-header">
        <div>
          <div className="workspace-kicker">GLOBAL VIEW</div>
          <h1 className="workspace-title">RUN HISTORY</h1>
        </div>
      </div>

      <div className="workspace-main-grid">
        <section className="console-card">
          <div className="console-card-header">
            <div className="section-heading">RUN TABLE</div>
          </div>
          <div className="console-card-content table-shell">
            <table className="data-table">
              <thead>
                <tr>
                  <th>RUN ID</th>
                  <th>TARGET</th>
                  <th>PROTOCOL</th>
                  <th>DATE</th>
                  <th>RESULT</th>
                </tr>
              </thead>
              <tbody>
                {runHistory.map((run) => (
                  <tr key={run.run_id} className={selectedRun?.run_id === run.run_id ? "is-selected" : ""} onClick={() => void loadRun(run.run_id)}>
                    <td>{run.run_id}</td>
                    <td>
                      {run.config?.target_host}:{run.config?.target_port}
                    </td>
                    <td>{run.config?.protocol}</td>
                    <td>{formatDate(run.completed_at ?? run.started_at)}</td>
                    <td>{run.state.toUpperCase()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <aside className="workspace-aside">
          <section className="console-card sticky-panel">
            <div className="console-card-header">
              <div className="section-heading">SELECTED RUN</div>
            </div>
            <div className="console-card-content workspace-stack">
              {selectedRun ? (
                <>
                  <div className="summary-row">
                    <span className="summary-key">RUN ID</span>
                    <span className="summary-value">{selectedRun.run_id}</span>
                  </div>
                  <div className="summary-row">
                    <span className="summary-key">TARGET</span>
                    <span className="summary-value">
                      {selectedRun.config?.target_host}:{selectedRun.config?.target_port}
                    </span>
                  </div>
                  <div className="summary-row">
                    <span className="summary-key">PROTOCOL</span>
                    <span className="summary-value">{selectedRun.config?.protocol ?? "-"}</span>
                  </div>
                  <div className="summary-row">
                    <span className="summary-key">RESULTS</span>
                    <span className="summary-value">{selectedRun.results.length}</span>
                  </div>
                  <div className="summary-row">
                    <span className="summary-key">ANOMALIES</span>
                    <span className="summary-value">{selectedRun.anomalies}</span>
                  </div>
                </>
              ) : (
                <div className="empty-panel">Select a run row to load its configuration, results, logs, and artifacts.</div>
              )}
            </div>
          </section>
        </aside>
      </div>
    </div>
  );
}
