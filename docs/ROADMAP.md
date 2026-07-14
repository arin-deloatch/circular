# Circular Roadmap

This document tracks the planned evolution of Circular from a baseline CLI tool (v0.1)
through a full local agent system. Each milestone builds on the previous ones and
includes acceptance criteria so any contributor can pick it up.

---

## Current: v0.1 — Baseline CLI

**Status:** In development

**Theme:** Minimum viable RLM agent system for local providers

**What ships:**
- Typer CLI with `circular run`, `circular config`, `circular providers` commands
- Provider registry mapping Ollama, vLLM, and llama.cpp to rlm's OpenAI-compatible backend
- Pydantic v2 configuration with TOML file + environment variable + CLI arg precedence
- JSONL-based session state persistence (~/.local/share/circular/sessions/)
- structlog tracing with console and optional JSON file output
- Provider health checks via /v1/models endpoint

**Architecture:**
```
src/circular/
    __init__.py      — version
    cli.py           — Typer app + all commands
    config.py        — Pydantic v2 config models + loader
    providers.py     — Provider → rlm backend mapping + health check
    engine.py        — RLM wrapper: config → RLM → completion
    state.py         — JSONL session persistence
    logging.py       — structlog setup
```

**Provider routing:** All three providers use `backend="vllm"` in rlm's client registry,
differentiated only by `base_url` and `api_key`. No rlm modifications needed.

---

## v0.2 — Containerized Execution

**Theme:** Sandboxed agent REPL via containers (Docker or Podman)

**Why:** The `local` environment runs code via `exec()` with restricted builtins, but it's
still in-process. For untrusted prompts, agents need true isolation. The rlm library
already has a `DockerREPL` environment — circular needs to surface it and support
whichever container runtime the user has (Docker or Podman).

**Scope:**
- Add `environment: "container"` support to `ExecutionConfig`
- Auto-detect container runtime: prefer `podman` if available, fall back to `docker`
- Add `circular run --environment container` CLI option
- Runtime health check (`podman info` / `docker info`) in provider listing
- Build a minimal OCI image with Python + rlm dependencies (Containerfile in repo)
- Wire `environment_kwargs` through config (image name, resource limits, network mode)

**Key files to modify:** `config.py`, `engine.py`, `providers.py`, `cli.py`

**Dependencies:** v0.1 complete. Docker or Podman installed on host.

**Acceptance criteria:**
`circular run --provider ollama --environment container "list files in /tmp"` executes
code in a container, not the host process. Works with both `podman` and `docker`.

---

## v0.3 — Custom Tools & Plugin System

**Theme:** User-defined tools injected into the agent REPL

**Why:** The rlm library supports `custom_tools` — callable functions and data objects
injected into the REPL namespace. Circular should let users define tools in config or as
Python modules, making agents domain-aware (e.g., query a database, call an internal API,
read local files).

**Scope:**
- Add `[tools]` section to `circular.toml` config
- Support two tool types:
  - **Inline tools**: Python callables in a `tools/` directory, auto-discovered by
    convention (`tools/*.py`, each exports a `tool` dict)
  - **Data tools**: Static data (JSON/YAML files) injected as context variables
- Validate tools against rlm's reserved names (`llm_query`, `answer`, `context`, etc.)
- Pass `custom_tools` and `custom_sub_tools` through to RLM constructor
- Add `circular tools list` and `circular tools validate` CLI commands

**Key files to modify:** `config.py`, `engine.py`, `cli.py`

**New files:** `src/circular/tools.py`

**Dependencies:** v0.1 complete.

**Acceptance criteria:** User creates `tools/search.py` with a function, adds `[tools]`
to config, and the agent can call `search()` inside REPL blocks.

---

## v0.4 — Multi-Model Routing

**Theme:** Use different models for different recursion depths

**Why:** The rlm library supports `other_backends` / `other_backend_kwargs` for routing
depth-1 sub-calls to a different model. This enables cost/speed optimization: use a large
model for orchestration at depth 0, and a smaller model for sub-tasks at depth 1.

**Scope:**
- Add `[provider.sub]` config section for secondary provider/model
- Wire `other_backends` and `other_backend_kwargs` through to RLM constructor
- Add `--sub-provider` and `--sub-model` CLI options
- Health check both providers on startup
- Log which model handled each call in tracing output

**Key files to modify:** `config.py`, `providers.py`, `engine.py`, `cli.py`

**Dependencies:** v0.1 complete.

**Acceptance criteria:**
`circular run --provider vllm --model llama3.1-70b --sub-provider ollama --sub-model llama3.2 "complex task"`
uses 70B for orchestration and 3B for sub-calls, with logs showing model routing.

---

## v0.5 — Planning & Validation Agents

**Theme:** Multi-agent orchestration with concurrent planning and validation

**Why:** Complex tasks benefit from separation of concerns: a planning agent decomposes
the task, a solver agent executes each sub-task, and a validation agent checks results.
The rlm library's recursive sub-call mechanism (`rlm_query`) supports this at the REPL
level. Circular should make it ergonomic.

**Scope:**
- Define agent roles as configuration: `planner`, `solver`, `validator` — each with its
  own provider/model, system prompt, and max_iterations
- Implement an orchestration loop in circular (outside rlm):
  1. Planner agent decomposes prompt into sub-tasks
  2. Solver agent(s) execute sub-tasks (potentially parallel via `rlm_query_batched`)
  3. Validator agent reviews results, flags issues, triggers re-execution
- Use rlm's `custom_tools` to inject orchestration callbacks
- Add `circular run --mode plan-solve-validate` CLI option
- Store full orchestration trace in JSONL state files

**Key files to modify:** `config.py`, `engine.py`, `state.py`

**New files:** `src/circular/agents.py`

**Dependencies:** v0.3 (custom tools), v0.4 (multi-model routing).

**Acceptance criteria:**
`circular run --mode plan-solve-validate "refactor this module"` produces a plan,
executes it, and validates the result — with each phase logged and persisted.

---

## v0.6 — Streaming Support

**Theme:** Token-by-token streaming for responsive CLI output

**Why:** Long-running RLM completions can take minutes. Streaming shows progress in
real-time. The rlm library does NOT currently support streaming, so this requires either
upstream changes or a local workaround.

**Scope:**
- Investigate rlm's `OpenAIClient` for streaming feasibility
- Option A (preferred): Contribute streaming support upstream to rlm
- Option B (fallback): Subclass `OpenAIClient` with streaming
- Add `--stream` CLI flag
- Rich live display for iteration progress and streaming LLM output

**Dependencies:** v0.1 complete. May require rlm upstream changes.

**Acceptance criteria:**
`circular run --stream --provider ollama --model llama3.2 "explain recursion"`
displays tokens as they arrive with a live progress indicator.

---

## v0.7 — OpenTelemetry Export

**Theme:** Distributed tracing for multi-agent and containerized scenarios

**Why:** Once agents run in containers (v0.2) and multiple agents orchestrate
concurrently (v0.5), structlog alone isn't sufficient. OpenTelemetry provides trace
propagation across process boundaries and export to backends like Jaeger or Grafana Tempo.

**Scope:**
- Add `opentelemetry-sdk`, `opentelemetry-exporter-otlp` as optional dependencies
- Add `[tracing.otlp]` config section
- Instrument: RLM completion calls, provider health checks, state writes
- Propagate trace context into container environments
- Add structlog processor that attaches OTel trace/span IDs to log entries
- Add `--trace` CLI flag

**Key files to modify:** `logging.py`, `config.py`, `engine.py`

**Dependencies:** v0.2 (containerized execution), v0.5 (multi-agent).

**Acceptance criteria:**
`circular run --trace --provider ollama "task"` exports spans to a local Jaeger
instance showing the full agent execution tree.

---

## v0.8 — Web UI / API Server

**Theme:** REST API and web dashboard for local monitoring

**Why:** A lightweight local API server exposes circular's engine as HTTP endpoints,
and a simple web UI shows run history and live progress — useful for monitoring
long-running agent tasks.

**Scope:**
- FastAPI server: `POST /run`, `GET /sessions`, `GET /runs/{id}`, `GET /health`
- WebSocket endpoint for streaming (builds on v0.6)
- Simple web UI (htmx or static HTML) for run history, live progress, health dashboard
- Add `circular serve` CLI command

**New files:** `src/circular/server.py`, `src/circular/static/`

**Dependencies:** v0.6 (streaming), v0.5 (multi-agent).

**Acceptance criteria:**
`circular serve --port 8000` starts a local web server.
`curl -X POST localhost:8000/run -d '{"prompt": "hello", "provider": "ollama"}'`
returns a completion.
