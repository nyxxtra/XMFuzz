import { SourceBadge } from "../components/Badges";
import { useAppStore } from "../store/useAppStore";
import type { PayloadFilter } from "../store/useAppStore";

const filters: PayloadFilter[] = ["all", "baseline", "pcap", "llm", "mutation"];

export function PayloadStrategyView() {
  const { payloads, payloadFilter, setPayloadFilter, selectedPayloadId, selectPayload } = useAppStore((state) => ({
    payloads: state.payloads,
    payloadFilter: state.payloadFilter,
    setPayloadFilter: state.setPayloadFilter,
    selectedPayloadId: state.selectedPayloadId,
    selectPayload: state.selectPayload,
  }));

  const counts = payloads.reduce<Record<string, number>>((acc, payload) => {
    acc[payload.source] = (acc[payload.source] ?? 0) + 1;
    return acc;
  }, {});

  const filteredPayloads = payloadFilter === "all" ? payloads : payloads.filter((payload) => payload.source === payloadFilter);
  const selectedPayload = payloads.find((payload) => payload.id === selectedPayloadId) ?? filteredPayloads[0] ?? null;

  const stats = [
    { label: "BASELINE", value: counts.baseline ?? 0 },
    { label: "PCAP", value: counts.pcap ?? 0 },
    { label: "LLM", value: counts.llm ?? 0 },
    { label: "MUTATION", value: counts.mutation ?? 0 },
    { label: "TOTAL", value: payloads.length },
  ];

  return (
    <div className="workspace-stack">
      <div className="workspace-header">
        <div>
          <div className="workspace-kicker">RUN WORKFLOW</div>
          <h1 className="workspace-title">PAYLOAD INVENTORY</h1>
        </div>
      </div>

      <div className="stat-grid">
        {stats.map((item) => (
          <div key={item.label} className="stat-card">
            <div className="stat-label">{item.label}</div>
            <div className="stat-value">{item.value}</div>
          </div>
        ))}
      </div>

      <div className="workspace-main-grid">
        <div className="workspace-stack">
          <div className="filter-row">
            {filters.map((filter) => (
              <button
                key={filter}
                className={payloadFilter === filter ? "filter-btn is-active" : "filter-btn"}
                onClick={() => setPayloadFilter(filter)}
                type="button"
              >
                {filter.toUpperCase()}
              </button>
            ))}
          </div>

          <section className="console-card">
            <div className="console-card-header">
              <div className="section-heading">PAYLOAD TABLE</div>
            </div>
            <div className="console-card-content table-shell">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>SOURCE</th>
                    <th>PREVIEW</th>
                    <th>SEED</th>
                    <th>PROTOCOL</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredPayloads.map((payload) => (
                    <tr
                      key={payload.id}
                      className={payload.id === selectedPayloadId ? "is-selected" : ""}
                      onClick={() => selectPayload(payload.id)}
                    >
                      <td>{payload.id}</td>
                      <td>
                        <SourceBadge source={payload.source} />
                      </td>
                      <td className="cell-preview">{payload.content}</td>
                      <td>{payload.seed_id ?? "ROOT"}</td>
                      <td>{payload.protocol}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </div>

        <aside className="workspace-aside">
          <section className="console-card sticky-panel">
            <div className="console-card-header">
              <div className="section-heading">PAYLOAD INSPECTOR</div>
            </div>
            <div className="console-card-content workspace-stack">
              {selectedPayload ? (
                <>
                  <div className="inspector-row">
                    <SourceBadge source={selectedPayload.source} />
                    <span className="mono-label">{selectedPayload.id}</span>
                  </div>
                  <div className="inspector-tabs">
                    <div className="mini-tab is-active">RAW</div>
                    <div className="mini-tab">HEX</div>
                  </div>
                  <pre className="terminal-panel inspector-pre">{selectedPayload.content}</pre>
                  <div className="info-block">
                    <div className="info-label">PROVENANCE BREAKDOWN</div>
                    <div className="info-text">Source: {selectedPayload.source.toUpperCase()}</div>
                    <div className="info-text">Seed lineage: {selectedPayload.seed_id ?? "ROOT PAYLOAD"}</div>
                    <div className="info-text">Protocol: {selectedPayload.protocol}</div>
                  </div>
                </>
              ) : (
                <div className="empty-panel">No payloads available yet. Start a run or load history to inspect provenance.</div>
              )}
            </div>
          </section>
        </aside>
      </div>
    </div>
  );
}
