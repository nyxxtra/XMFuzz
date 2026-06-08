import { useMemo } from "react";

import { Button } from "../components/ui/button";
import { Input, Select, Textarea } from "../components/ui/form";
import { useAppStore } from "../store/useAppStore";

export function RunConfigurationView() {
  const { configDraft, interfaces, models, protocols, setConfigDraft, startRun, status } = useAppStore((state) => ({
    configDraft: state.configDraft,
    interfaces: state.interfaces,
    models: state.models,
    protocols: state.protocols,
    setConfigDraft: state.setConfigDraft,
    startRun: state.startRun,
    status: state.status,
  }));

  const selectedProtocol = useMemo(
    () => protocols.find((item) => item.name.toUpperCase() === configDraft.protocol.toUpperCase()),
    [configDraft.protocol, protocols],
  );

  const payloadEstimate = configDraft.iterations;
  const pcapContribution = configDraft.enable_pcap ? (status.pcap_payload_count || "PENDING") : "DISABLED";
  const canStart = Boolean(configDraft.target_host && configDraft.target_port && configDraft.interface_name && configDraft.ollama_model);
  const selectedPcapName = configDraft.pcap_path ? configDraft.pcap_path.split(/[\\/]/).pop() : "";

  return (
    <div className="workspace-stack">
      <div className="workspace-header">
        <div>
          <div className="workspace-kicker">RUN WORKFLOW</div>
          <h1 className="workspace-title">CONFIGURATION</h1>
        </div>
        <Button className="btn btn-primary" disabled={!canStart || status.state === "running"} onClick={() => void startRun()}>
          START RUN
        </Button>
      </div>

      <div className="workspace-main-grid">
        <div className="workspace-stack">
          <section className="console-card">
            <div className="console-card-header">
              <div className="section-heading">TARGET</div>
            </div>
            <div className="console-card-content grid-2">
              <label className="form-group grid-span-2">
                <span className="field-label">TARGET HOST</span>
                <Input value={configDraft.target_host} onChange={(event) => setConfigDraft({ target_host: event.target.value })} />
              </label>
              <label className="form-group">
                <span className="field-label">TARGET PORT</span>
                <Input type="number" value={configDraft.target_port} onChange={(event) => setConfigDraft({ target_port: Number(event.target.value) })} />
              </label>
              <label className="form-group">
                <span className="field-label">TRANSPORT</span>
                <Select value={configDraft.transport} onChange={(event) => setConfigDraft({ transport: event.target.value as "TCP" | "UDP" })}>
                  <option value="TCP">TCP</option>
                  <option value="UDP">UDP</option>
                </Select>
              </label>
            </div>
          </section>

          <section className="console-card">
            <div className="console-card-header">
              <div className="section-heading">PROTOCOL</div>
            </div>
            <div className="console-card-content grid-2">
              <label className="form-group grid-span-2">
                <span className="field-label">PROFILE</span>
                <Select
                  value={configDraft.protocol}
                  onChange={(event) => {
                    const protocol = event.target.value;
                    const details = protocols.find((item) => item.name === protocol);
                    setConfigDraft({
                      protocol,
                      transport: details?.transport ?? configDraft.transport,
                      target_port: details?.default_port ?? configDraft.target_port,
                    });
                  }}
                >
                  {protocols.map((protocol) => (
                    <option key={protocol.name} value={protocol.name}>
                      {protocol.name}
                    </option>
                  ))}
                  <option value="CUSTOM">CUSTOM</option>
                </Select>
              </label>

              {configDraft.protocol === "CUSTOM" ? (
                <>
                  <label className="form-group grid-span-2">
                    <span className="field-label">MESSAGE FORMAT</span>
                    <Textarea
                      rows={7}
                      value={configDraft.custom_protocol?.message_format ?? ""}
                      onChange={(event) =>
                        setConfigDraft({
                          custom_protocol: {
                            ...(configDraft.custom_protocol ?? { encoding: "utf-8", message_format: "" }),
                            message_format: event.target.value,
                          },
                        })
                      }
                    />
                  </label>
                  <label className="form-group">
                    <span className="field-label">ENCODING</span>
                    <Input
                      value={configDraft.custom_protocol?.encoding ?? "utf-8"}
                      onChange={(event) =>
                        setConfigDraft({
                          custom_protocol: {
                            ...(configDraft.custom_protocol ?? { encoding: "utf-8", message_format: "" }),
                            encoding: event.target.value,
                          },
                        })
                      }
                    />
                  </label>
                </>
              ) : (
                <div className="info-block grid-span-2">
                  <div className="info-label">PROFILE SUMMARY</div>
                  <div className="info-text">{selectedProtocol?.description ?? "Built-in protocol profile loaded."}</div>
                </div>
              )}
            </div>
          </section>

          <section className="console-card">
            <div className="console-card-header">
              <div className="section-heading">EXECUTION</div>
            </div>
            <div className="console-card-content grid-3">
              <label className="form-group grid-span-2">
                <span className="field-label">NETWORK INTERFACE</span>
                <Select value={configDraft.interface_name} onChange={(event) => setConfigDraft({ interface_name: event.target.value })}>
                  {interfaces.map((item) => (
                    <option key={item.name} value={item.name}>
                      {item.name} {item.ipv4 ? `(${item.ipv4})` : ""}
                    </option>
                  ))}
                </Select>
              </label>
              <label className="form-group">
                <span className="field-label">ITERATIONS</span>
                <Input type="number" value={configDraft.iterations} onChange={(event) => setConfigDraft({ iterations: Number(event.target.value) })} />
              </label>
              <label className="form-group grid-span-3">
                <span className="field-label">OLLAMA MODEL</span>
                <Select value={configDraft.ollama_model} onChange={(event) => setConfigDraft({ ollama_model: event.target.value })}>
                  {models.map((model) => (
                    <option key={model} value={model}>
                      {model}
                    </option>
                  ))}
                </Select>
              </label>
            </div>
          </section>

          <section className="console-card">
            <div className="console-card-header">
              <div className="section-heading">PCAP</div>
            </div>
            <div className="console-card-content workspace-stack">
              <label className="toggle-row">
                <input
                  checked={configDraft.enable_pcap}
                  onChange={(event) => setConfigDraft({ enable_pcap: event.target.checked })}
                  type="checkbox"
                />
                <span>ENABLE PCAP / PCAPNG CONVERSATION SEEDING</span>
              </label>
              <label className="form-group">
                <span className="field-label">CAPTURE PATH</span>
                <div className="file-upload-shell">
                  <label className={configDraft.enable_pcap ? "file-upload" : "file-upload is-disabled"}>
                    <input
                      accept=".pcap,.pcapng,.cap"
                      className="file-upload-input"
                      disabled={!configDraft.enable_pcap}
                      type="file"
                      onChange={(event) => {
                        const file = event.target.files?.[0];
                        setConfigDraft({ pcap_path: file?.name ?? null });
                      }}
                    />
                    <span>{selectedPcapName || "UPLOAD PCAP OR PCAPNG"}</span>
                  </label>
                  <div className="file-upload-note">{configDraft.enable_pcap ? "Accepted: .pcap, .pcapng, .cap" : "Enable PCAP seeding to attach a capture file."}</div>
                </div>
              </label>
            </div>
          </section>
        </div>

        <aside className="workspace-aside">
          <section className="console-card sticky-panel">
            <div className="console-card-header">
              <div className="section-heading">LIVE CONFIG SUMMARY</div>
            </div>
            <div className="console-card-content workspace-stack">
              <div className="summary-row">
                <span className="summary-key">TARGET</span>
                <span className="summary-value">
                  {configDraft.target_host}:{configDraft.target_port}
                </span>
              </div>
              <div className="summary-row">
                <span className="summary-key">PROTOCOL</span>
                <span className="summary-value">{configDraft.protocol}</span>
              </div>
              <div className="summary-row">
                <span className="summary-key">TRANSPORT</span>
                <span className="summary-value">{configDraft.transport}</span>
              </div>
              <div className="summary-row">
                <span className="summary-key">PAYLOAD ESTIMATE</span>
                <span className="summary-value">{payloadEstimate}</span>
              </div>
              <div className="summary-row">
                <span className="summary-key">PCAP CONTRIBUTION</span>
                <span className="summary-value">{pcapContribution}</span>
              </div>
              <div className="summary-row">
                <span className="summary-key">RUN STATE</span>
                <span className="summary-value">{status.state.toUpperCase()}</span>
              </div>
            </div>
          </section>
        </aside>
      </div>
    </div>
  );
}
