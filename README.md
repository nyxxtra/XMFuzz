# XMFuzz+

XMFuzz+ is a local, operator-driven network fuzzing prototype. It combines protocol-aware seed payloads, optional PCAP-derived payloads, Ollama-generated payload ideas, and a boofuzz-based runner. The project includes both an interactive CLI and a FastAPI + React GUI for configuring runs, monitoring live results, and browsing generated artifacts.

Use XMFuzz+ only for authorized security testing against systems you own or have explicit permission to assess.

## Features

- Built-in protocol profiles for HTTP, MQTT, DNS, SMTP, FTP, and CoAP.
- Custom TCP/UDP protocol support.
- Local Ollama integration for LLM-assisted malformed payload generation.
- Optional PCAP/PCAPNG payload extraction for seed mutations.
- FastAPI backend with live WebSocket updates.
- React/Vite frontend for run setup, live monitoring, history, logs, payloads, and artifacts.
- Runtime output capture for logs, summaries, boofuzz databases, and crash samples.

## Project Structure

```text
api/                FastAPI app, API models, runtime services
frontend/           React + TypeScript + Vite operator console
fuzzing/            Payload generation, PCAP loading, boofuzz runner
llm/                Ollama client integration
network/            Local network interface discovery
protocols/          Built-in protocol definitions and prompts
utils/              Logging and artifact helpers
config.py           Shared runtime configuration models
main.py             Interactive CLI entrypoint
start_xmfuzz.ps1    CLI startup helper for Windows
start_xmfuzz_gui.ps1 GUI startup helper for Windows
```

## Prerequisites

- Python 3.10 or newer.
- Node.js and npm.
- Ollama installed and available on `PATH`.
- A local Ollama model, such as `mistral`.
- Network permissions appropriate for sending traffic to your test target.

On Windows, some network interface discovery and packet operations may require running the terminal with elevated privileges.

## Setup

Install Python dependencies:

```powershell
python -m pip install -r requirements.txt
```

Install frontend dependencies:

```powershell
cd frontend
npm install
cd ..
```

Start Ollama and make sure the model you want is available:

```powershell
ollama serve
ollama pull mistral
```

## Run The GUI

From the repository root, start both backend and frontend with the helper script:

```powershell
.\start_xmfuzz_gui.ps1
```

Or run them manually in separate terminals:

```powershell
python -m uvicorn api.app:app --host 127.0.0.1 --port 8000 --reload
```

```powershell
cd frontend
npm run dev -- --host 127.0.0.1 --port 5173
```

Open the frontend at:

```text
http://127.0.0.1:5173
```

The frontend expects the backend at `http://127.0.0.1:8000`.

## Run The CLI

Use the startup helper:

```powershell
.\start_xmfuzz.ps1 -Model mistral
```

To install Python dependencies before launching:

```powershell
.\start_xmfuzz.ps1 -Model mistral -InstallDeps
```

Or run the CLI directly:

```powershell
python main.py
```

## Build Frontend

```powershell
npm run build
```

After building, the FastAPI backend can serve `frontend/dist` from `http://127.0.0.1:8000/`.

## Runtime Artifacts

Fuzzing runs create local output under:

- `logs/` for run logs, prompts, and JSON summaries.
- `crashes/` for captured anomalous payloads.
- `boofuzz-results/` for boofuzz session databases.

These files are ignored by Git because they can be large, environment-specific, and may contain sensitive target data.

## API Overview

Useful backend endpoints include:

- `GET /api/health`
- `GET /api/protocols`
- `GET /api/interfaces`
- `GET /api/ollama/models`
- `POST /api/run/start`
- `POST /api/run/stop`
- `GET /api/run/status`
- `GET /api/run/history`
- `GET /api/logs`
- `GET /api/artifacts`
- `WS /ws`

## Development Notes

- Keep dependency lockfiles committed.
- Do not commit generated runtime artifacts, packet captures, crash files, or local environment files.
- Add new protocol support in `protocols/` and register it in `protocols/__init__.py`.
- The GUI uses relative `/api` requests, so run it through Vite during development or through the built frontend served by FastAPI.
