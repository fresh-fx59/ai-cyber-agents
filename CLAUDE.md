# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Multi-Agent Threat Detection System that uses LangChain/LangGraph and various LLMs to analyze Windows/Linux VMs for security threats. The system is organized into 5 tracks, each implementing a different security analysis capability using coordinated AI agents.

## Setup and Installation

```bash
# Upgrade pip first
pip install --upgrade pip

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # macOS/Linux

# Install dependencies
pip install -r requirements.txt
```

### Environment Configuration

1. Create a `.env` file with required API keys
2. Configure `src/resources/config.yaml` with:
   - SSH connection details (host, port, username, password)
   - LLM configuration (type, api-key)
   - Track-specific settings

### LLM Options

Configure `llm.type` in config.yaml to one of:
- `GEMINI` / `GEMINI_CUSTOM` - Google Gemini (requires GEMINI_API_KEY)
- `TOGETHERAI` - Together.ai (60 RPM free tier)
- `LOCAL` - Local LM Studio (default port 1235)
- `GIGACHAT` - Sber GigaChat

For GEMINI_CUSTOM, custom parameters are: temperature=0.56, top_p=0.75, top_k=32

### Government Certificates (if using GigaChat)

```powershell
Invoke-WebRequest -Uri "https://gu-st.ru/content/lending/russian_trusted_root_ca_pem.crt" -OutFile "russian_trusted_root_ca_pem.crt"
$certifiPath = python -c "import certifi; print(certifi.where())"
Get-Content "russian_trusted_root_ca_pem.crt" | Add-Content $certifiPath
```

## Running Tracks

```bash
# Track 1: Password Policy Analysis
python -m src.track1-password-policy.main

# Track 2: Network Security Assessment
python -m src.track2_network_security.main

# Track 3: Code Security Analysis (Semgrep)
python -m src.track3-semgrep.main

# Track 4: Vulnerability Management
python -m src.track4-vulnerability-management.main

# Track 5: RAG-based Certificate Q&A
python -m src.track5-rag.main
```

## Architecture

### Core Agent Framework

All tracks use a **LangGraph-based multi-agent architecture** with:

1. **GraphState** (`src/commons/model/graph_state.py`) - Unified state shared between agents
   - Contains fields for agent outputs, validation results, retry counts, and track-specific data
   - Agents communicate by reading/writing to this shared state

2. **BaseAgent** (`src/commons/model/base_agent.py`) - Abstract base class for all agents
   - Provides `run()` method with exception handling and execution time logging
   - Subclasses implement `private_run(state: GraphState) -> GraphState`

3. **Graph Builder Pattern** - Each track has a `graph_builder.py` that:
   - Defines nodes (agents) and edges (execution flow)
   - Sets entry/exit points
   - Compiles into executable LangGraph

4. **LLM Initialization** - `utils.get_threadsafe_llm()` provides thread-safe LLM instances based on config

### Track Descriptions

**Track 1: Password Policy Analysis**
- Discovers and bruteforces weak passwords via SMB and Unix
- Requires John the Ripper and rockyou.txt wordlist
- Configure: `bruteforce.john-path`, `bruteforce.wordlist-path`, `bruteforce.num-cores`, `bruteforce.timeout`
- Note: SMB and UNIX run sequentially to avoid connection resets

**Track 2: Network Security Assessment**
- 4-agent workflow: NetworkScan → ActionPlanner → ActionExecutor → Validation
- **Action execution is not gated.** `agent3_action_executor.py` runs the LLM-generated commands (`ufw ...`, with sudo where the plan asks for it) over SSH on the configured host, on every run. No code reads `TRACK2_ENABLE_ACTIONS` or any other `TRACK2_*` variable (they appear only in `src/track2_network_security/README.md`), and the code has no risk classification, backups, or port/service exclusions.
- Output files in `src/resources/results/track2/`

**Track 3: Code Security Analysis**
- Uses Semgrep for static analysis
- Configure: `semgrep.remote-path` (source to analyze), `semgrep.local-path` (local copy destination)
- Agents scan folders → scan files → search solutions → summarize

**Track 4: Vulnerability Management**
- 5-agent workflow: Scan → CVE Search → CVE Analyze → Action Executor → Validation
- Uses OSV Scanner and custom vulnerability database
- Configure: `retry.limit.track4` for retry behavior

**Track 5: RAG-based Q&A**
- Vector store using ChromaDB with embeddings from `intfloat/multilingual-e5-base`
- Configure: `llm.embedder.chunk-size` (default 1200), `llm.embedder.chunk-overlap` (default 200)
- Processes Excel files with certificate data

### Common Utilities

**SSH Clients** (`src/commons/`)
- `SyncSshClient` - Synchronous SSH operations
- `PersistentSSHClient` - Long-running persistent connections
- `multi_thread_ssh.py` - Multi-threaded SSH operations
- Configuration from `config.yaml` under `ssh` key (host, port, username, password, timeout)

**Configuration Loading**
- `config_loader.py` loads `src/resources/config.yaml` as singleton
- Access via `config_loader.load_config()`

**Utilities** (`src/commons/util/utils.py`)
- `get_threadsafe_llm()` - Initialize LLM based on config
- `get_ssh_client()` / `get_persistent_ssh()` - SSH client factories
- `write()` / `write_str()` - Write reports to `src/resources/results/track{N}/`
- `@log_execution_time` - Decorator for performance monitoring

### Why LangGraph?

The project uses LangGraph over vanilla LangChain because it:
- Simplifies asynchronous agent execution with result merging
- Supports conditional nodes for branching logic
- Reduces code complexity for multi-agent coordination

### Output Files

Results are written to `src/resources/results/track{N}/` with track-specific naming:
- Markdown reports for human review
- JSON files for structured data
- Each agent typically writes its own output file

## Development Commands

```bash
# Update requirements.txt after adding dependencies
pipreqs . --force --encoding=UTF8 --ignore "venv"

# Copy files from remote server (example)
scp admin@10.62.7.10:/home/admin/'file.xlsx' /local/path
```

## Important Notes

- **Track 2 Actions**: the executor always runs the planned commands; there is no switch to turn it off. Point `ssh` in `config.yaml` at a test VM first (`docker-compose.yaml` builds one, service `linuxvm`, SSH on port 2222).
- **Track 1 Bruteforce**: Kill old john.exe processes before restarting to avoid conflicts
- **Config Credentials**: Never commit real credentials in config.yaml or .env
- **SSH Timeouts**: Configure `timeout.ssh` (default 30s) and `timeout.llm` (default 300s) for your environment
- **Input Limits**: `llm.input.limit` (default 10000) controls max input tokens to LLM
