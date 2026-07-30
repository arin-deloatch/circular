# Circular Roadmap

This document tracks the planned evolution of Circular from a baseline CLI tool (v0.1)
through a full local agent system. Each milestone builds on the previous ones and
includes acceptance criteria so any contributor can pick it up.

Source of truth: `docs/SBAR.md`. If this roadmap conflicts with the SBAR, the SBAR wins.
This roadmap should translate the SBAR into implementable milestones, not redefine the
strategy.

---

## SBAR-derived roadmap principles

These are the non-negotiable product constraints carried over from the SBAR:

- Local-first by default, including disconnected, air-gapped, or restricted networks.
- Separate task orchestration, execution environments or harnesses, and model inference into replaceable layers.
- Treat programmable execution environments as replaceable adapters; the initial RLM backend may use a Python REPL, but Circular's contracts must not depend on REPL-specific semantics.
- Keep durable execution state outside both the model context and any ephemeral execution environment.
- Keep artifacts and source context in durable stores, exposed to executors through bounded, auditable workspace operations.
- Represent work as a task tree with explicit state transitions.
- Preserve artifacts, evidence, prompts, outputs, and validation results at the branch level.
- Use bounded recursion, time limits, token limits, and compute limits.
- Prefer deterministic tools and validators when a result can be checked mechanically.
- Support human approval paths for high-impact or risky actions.
- Treat auditability and replayability as first-class requirements.
- Compare recursive execution against a direct baseline so the runtime earns its complexity.

The milestones below are ordered to satisfy those constraints without pretending the
system is more complete than it is today.

---

## Delivery phases

The milestones are grouped into four delivery phases:

- Foundation: v0.1, v0.1.5
- Secure execution: v0.2, v0.3
- Orchestration and routing: v0.4, v0.5
- Observability and product surface: v0.6, v0.7, v0.8

These phases are not separate releases so much as dependency bands. The intent is to
keep the build order obvious and to prevent later work from assuming capabilities that
do not yet exist.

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
    environments.py  — planned execution-environment adapter boundary (v0.1.5)
    logging.py       — structlog setup
```

**Provider routing:** All three providers use `backend="vllm"` in rlm's client registry,
differentiated only by `base_url` and `api_key`. No rlm modifications needed.

**Environment boundary:** In v0.1, the RLM library's local REPL remains the initial
programmable execution backend. JSONL is the durable session store; REPL variables are
ephemeral working state and are not Circular's source of truth.

---

## v0.1.5 — Execution Contract, Task Tree, and Evaluation Harness

**Theme:** Make the recursive runtime explicit before expanding capability.

**Why:** The SBAR treats recursion, durable state, artifact handoffs, validation, and
comparative evaluation as core product requirements. Before adding more agent features,
Circular needs a stable execution contract that makes those requirements concrete.

**Scope:**
- Define a task tree schema with explicit parent/child links, states, budgets, and artifacts
- Define an `ExecutionEnvironment` or `AgentHarness` protocol so the RLM REPL is an adapter rather than a permanent architecture requirement
- Define a `ContextWorkspace` containing scoped references to artifacts and source context available to each task node
- Separate durable task state, durable artifacts, and ephemeral environment state
- Persist every meaningful state transition for each task node
- Add direct vs. recursive execution modes for the same prompt or job
- Store branch-level artifacts, intermediate outputs, validation results, and retries
- Add typed task-result contracts so subtasks can be validated mechanically where possible
- Require material environment outputs to cross the runtime boundary as typed results or persisted artifacts, not arbitrary REPL variables
- Record the executor, environment implementation, model, and provider used for each task node
- Define environment lifecycle hooks for start, execute, snapshot metadata, restore where supported, and close
- Add configurable recursion, token, time, and compute budgets at the runtime boundary
- Introduce a minimal evaluation harness that compares direct execution against recursive execution
- Expose a report summarizing success rate, latency, retries, and validation outcomes

**Key files to modify:** `engine.py`, `state.py`, `config.py`, `cli.py`

**New files:** `src/circular/contracts.py`, `src/circular/environments.py`, and optionally
`src/circular/artifacts.py` once artifact persistence is separated from run metadata.

**Dependencies:** v0.1 complete.

**Acceptance criteria:**
`circular run --mode direct "task"` and `circular run --mode recursive "task"` both work,
produce durable traces, and emit comparable outputs that can be evaluated against each
other. Task trees and artifacts are persisted in a form that can be replayed or inspected.
The same execution contract can run through the initial RLM REPL adapter without exposing
RLM-specific objects as Circular's public result or state schema.

---

## v0.2 — Containerized Execution

**Theme:** Sandboxed execution environments via containers (Docker or Podman)

**Why:** The `local` environment runs code via `exec()` with restricted builtins, but it's
still in-process. For untrusted prompts, agents need true isolation. The rlm library already has a `DockerREPL` environment, which should be surfaced as the
first container-backed `ExecutionEnvironment` adapter. Circular should preserve the option
to add non-REPL container harnesses later and support whichever container runtime the user
has (Docker or Podman).

**Scope:**
- Add `environment: "container"` support to `ExecutionConfig` through the environment adapter registry
- Implement `RLMContainerEnvironment` without exposing `DockerREPL` as a public Circular contract
- Auto-detect container runtime: prefer `podman` if available, fall back to `docker`
- Add `circular run --environment container` CLI option
- Runtime health check (`podman info` / `docker info`) in provider listing
- Build a minimal OCI image with Python + rlm dependencies (Containerfile in repo)
- Wire `environment_kwargs` through config (image name, resource limits, network mode)
- Default to read-only mounts and least-privilege execution where possible
- Support network restrictions, CPU/memory caps, and approval gates for elevated actions
- Preserve the task-tree and artifact model defined in v0.1.5

**Key files to modify:** `config.py`, `engine.py`, `providers.py`, `cli.py`

**Dependencies:** v0.1.5 complete. Docker or Podman installed on host.

**Acceptance criteria:**
`circular run --provider ollama --environment container "list files in /tmp"` executes through the container environment adapter, not the host process. It works with
both `podman` and `docker`, respects configured isolation limits, and persists declared
outputs as Circular artifacts.

---


## v0.3 — Custom Tools & Plugin System

**Theme:** User-defined capabilities exposed through execution-environment adapters

**Why:** The rlm library supports `custom_tools` — callable functions and data objects
injected into its REPL namespace. Circular should define a harness-neutral capability
contract and map it to `custom_tools` in the RLM adapter. Other harnesses may map the same
capabilities to MCP, native tool declarations, CLI commands, or restricted APIs. This
keeps domain tools replaceable without collapsing the harness layer into the model layer.

**Scope:**
- Add `[tools]` section to `circular.toml` config
- Support two tool types:
  - **Inline tools**: Python callables in a `tools/` directory, auto-discovered by
    convention (`tools/*.py`, each exports a `tool` dict)
  - **Data tools**: Static data (JSON/YAML files) injected as context variables
- Validate tools against rlm's reserved names (`llm_query`, `answer`, `context`, etc.)
- Define a harness-neutral capability descriptor and permission model
- Map capability descriptors to `custom_tools` and `custom_sub_tools` inside the RLM adapter
- Add `circular tools list` and `circular tools validate` CLI commands
- Treat tool declarations as capability-scoped interfaces with explicit permissions metadata
- Keep read-only tools separate from tools that can mutate files, invoke shells, or reach the network

**Key files to modify:** `config.py`, `engine.py`, `cli.py`

**New files:** `src/circular/tools.py`

**Dependencies:** v0.1.5 complete.

**Acceptance criteria:** User creates `tools/search.py` with a function, adds `[tools]`
to config, and the RLM adapter can call `search()` inside REPL blocks while the same logical capability
remains portable to other execution environments.

---

## v0.4 — Multi-Model Routing

**Theme:** Use different models for different recursion depths

**Why:** The rlm library supports `other_backends` / `other_backend_kwargs` for routing
depth-1 sub-calls to a different model. This enables cost/speed optimization: use a large
model for orchestration at depth 0, and a smaller model for sub-tasks at depth 1.
It also matches the SBAR requirement to benchmark and route across heterogeneous models
instead of assuming one model can handle every part of the task.

**Scope:**
- Add `[provider.sub]` config section for secondary provider/model
- Wire `other_backends` and `other_backend_kwargs` through to RLM constructor
- Add `--sub-provider` and `--sub-model` CLI options
- Health check both providers on startup
- Log which model handled each call in tracing output
- Support routing by task category, recursion depth, and validation confidence
- Keep provider choice visible in persisted traces and evaluation output

**Key files to modify:** `config.py`, `providers.py`, `engine.py`, `cli.py`

**Dependencies:** v0.1.5 complete.

**Acceptance criteria:**
`circular run --provider vllm --model llama3.1-70b --sub-provider ollama --sub-model llama3.2 "complex task"`
uses 70B for orchestration and 3B for sub-calls, with logs showing model routing.

---

## v0.5 — Planning & Validation Agents

**Theme:** Multi-agent orchestration with concurrent planning and validation

**Why:** Complex tasks benefit from separation of concerns: a planning agent decomposes
the task, a solver agent executes each sub-task, and a validation agent checks results.
The rlm library's recursive sub-call mechanism (`rlm_query`) supports this at the REPL
level. Circular should make it ergonomic while keeping the branch-level state and
evidence model from earlier milestones intact.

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
- Allow validators to emit typed findings and confidence thresholds
- Support selective branch re-execution instead of restarting the full task tree
- Preserve evidence-linked outputs so validator decisions are auditable

**Key files to modify:** `config.py`, `engine.py`, `state.py`

**New files:** `src/circular/agents.py`

**Dependencies:** v0.1.5 (execution contract), v0.3 (custom tools), v0.4 (multi-model routing).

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

**Dependencies:** v0.1.5 complete. May require rlm upstream changes.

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
- Ensure trace exports capture task-tree transitions, tool calls, artifacts, retries, and approvals

**Key files to modify:** `logging.py`, `config.py`, `engine.py`

**Dependencies:** v0.1.5 (execution contract), v0.2 (containerized execution), v0.5 (multi-agent).

**Acceptance criteria:**
`circular run --trace --provider ollama "task"` exports spans to a local Jaeger
instance showing the full agent execution tree.

---

## v0.8 — Web UI / API Server

**Theme:** REST API and web dashboard for local monitoring

**Why:** A lightweight local API server exposes circular's engine as HTTP endpoints,
and a simple web UI shows run history and live progress — useful for monitoring
long-running agent tasks. The SBAR also calls out auditability and governance, so the UI
should emphasize inspection and approval rather than just presentation.

**Scope:**
- FastAPI server: `POST /run`, `GET /sessions`, `GET /runs/{id}`, `GET /health`
- WebSocket endpoint for streaming (builds on v0.6)
- Simple web UI (htmx or static HTML) for run history, live progress, health dashboard
- Add `circular serve` CLI command
- Surface task trees, artifacts, validation results, and approval history in the UI
- Expose direct-vs-recursive evaluation results for inspection

**New files:** `src/circular/server.py`, `src/circular/static/`

**Dependencies:** v0.1.5 (execution contract), v0.5 (multi-agent), v0.6 (streaming).

**Acceptance criteria:**
`circular serve --port 8000` starts a local web server.
`curl -X POST localhost:8000/run -d '{"prompt": "hello", "provider": "ollama"}'`
returns a completion.