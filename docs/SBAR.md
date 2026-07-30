# Circular SBAR: Local-First Recursive Agent Runtime

**Date:** July 28, 2026   
**Project:** Circular   
**Status:** Early-stage implementation with a phased roadmap

## Executive Value Proposition

Circular enables organizations to run capable, governed agentic workflows in local, on-premises, disconnected, or air-gapped environments by separating execution strategy, agent harnesses, and model inference into replaceable components.

## 

Its core design principle is:

> **Circular decides how work executes, not which model must execute it.**

Rather than depending on a specific frontier model, hosted agent product, or third-party API, Circular provides an execution runtime that can recursively decompose complex work, route subtasks to available local models or agent harnesses, preserve execution state, validate outputs, and synthesize an auditable result.

The business opportunity is not simply to create another coding agent. It is to create a reusable **local agent execution control plane** for environments where external AI services are unavailable, prohibited, unreliable, or undesirable.

## 

## ---

## S — Situation

Organizations increasingly want to apply AI agents to complex software-engineering and knowledge-work tasks. However, many operational environments cannot depend on third-party models or cloud-hosted agent services.

These environments may have:

* Disconnected or air-gapped networks.  
* Sensitive source code, operational data, or intellectual property that cannot leave the environment.  
* Security, compliance, sovereignty, or accreditation requirements.  
* Unreliable or restricted network connectivity.  
* Cost and procurement barriers associated with hosted model APIs.  
* Vendor lock-in caused by agent systems that tightly couple orchestration, tools, memory, and model inference.

Local models address data control and availability, but they may not reliably complete long-horizon tasks through a single prompt. They can struggle with large codebases, multi-step investigations, context limits, error recovery, validation, and maintaining coherence throughout a lengthy task.

Circular addresses this gap by treating recursion and orchestration as runtime responsibilities. A complex task can be divided into bounded subtasks, executed through interchangeable agents or models, checked, retried, and synthesized into a final result.

The project is therefore positioned to answer a strategic enterprise question:

> How can an organization obtain useful agentic automation when it must operate entirely on infrastructure and models it controls?

## ---

## B — Background

Circular is a local-first runtime for recursive agent execution. It separates three concerns that are often bundled together in existing agent products:

1. **Task orchestration** — how work is decomposed, routed, retried, validated, and synthesized.  
2. **Execution environments and agent harnesses** — replaceable programmable environments that expose tools, files, shells, repositories, scoped context, or domain-specific capabilities. The initial RLM implementation may use a Python REPL, but the runtime contract is not defined by Python or REPL semantics.  
3. **Model inference** — the local or remote model endpoint used for a task or subtask.

This separation allows each layer to evolve independently. A team could replace Ollama with vLLM, replace a custom coding harness with Goose or another executor, or replace one recursive strategy with another without redesigning the entire system.

The current repository establishes the initial local-runtime foundation. Its v0.1 scope includes:

* A command-line interface.  
* Local provider mappings for Ollama, vLLM, and llama.cpp-compatible endpoints.  
* Provider health checks.  
* Structured tracing.  
* JSONL session persistence.

In the initial implementation, the RLM library's REPL is a programmable working environment, not the authoritative store for task state or artifacts. Durable task state must remain in Circular's `StateStore`, while source context and material outputs should be persisted through an `ArtifactStore` and exposed to executors through scoped workspace operations.

The roadmap expands that foundation toward containerized execution, custom tools, multi-model routing, planner/solver/validator roles, streaming, OpenTelemetry, and a local API and dashboard. These later capabilities are planned and should not yet be represented as complete.

The intended architecture builds on several recursive-runtime principles:

* Keep the original task and durable execution state outside both the model context and ephemeral execution environments.  
* Treat the RLM-provided REPL as an initial execution adapter, not a permanent architectural requirement.  
* Keep artifacts and large source context in durable stores and expose them through bounded, auditable workspace operations.  
* Recursively split work when a task exceeds the capability or context available to one model call.  
* Execute smaller subtasks with bounded and relevant context.  
* Persist intermediate artifacts instead of relying on conversational memory alone.  
* Use validators or critics to identify incomplete or incorrect work.  
* Retry or re-plan only an affected branch instead of restarting the entire task.  
* Allow heterogeneous models and harnesses to participate in the same execution tree.

Circular is therefore distinct from a single agent framework. A coding agent or agent framework may be one executor inside Circular, while Circular remains responsible for the broader execution policy, state transitions, routing, recursion limits, recovery, and final synthesis.

---

## A — Assessment

### Strategic Fit

Circular is most valuable where cloud-first agent products are a poor operational fit.

Its primary differentiator is not simply that it can call a local model. Many tools can connect to local inference endpoints. Its differentiator is that it can make **local inference operationally useful for complex work** through decomposition, persistence, validation, recovery, and interchangeable execution components.

This creates a potential platform capability rather than a one-off assistant.

### Business Value Proposition

#### 1\. Mission and Operational Resilience

Circular can continue operating when internet access or third-party model services are unavailable.

This makes agentic workflows viable for disconnected engineering sites, secure environments, remote operations, regulated networks, and continuity scenarios.

**Business value:** AI-assisted work becomes an internally controlled capability rather than an externally dependent service.

#### 2\. Data Sovereignty and Reduced Exposure

Prompts, source code, logs, retrieved documents, intermediate artifacts, and generated outputs can remain inside the organization’s environment.

The runtime can be configured to use only approved models, tools, storage systems, and network boundaries.

**Business value:** Teams can apply agentic automation to workloads that would otherwise be excluded from cloud AI because of data-handling restrictions.

#### 3\. Vendor and Model Independence

Because the model provider is an adapter rather than the architectural center of the system, organizations can evaluate and replace models without rewriting the workflow layer.

The same principle applies to agent harnesses and execution strategies.

**Business value:** Reduced vendor lock-in, greater negotiating leverage, and lower migration costs as models and agent frameworks change.

#### 4\. Better Utilization of Smaller Local Models

A local model may be weaker than a frontier model when asked to solve an entire complex task at once.

Circular can compensate by:

* Assigning smaller, focused subtasks.  
* Providing only the context needed for each step.  
* Routing work to specialized models.  
* Using deterministic tools when possible.  
* Validating intermediate outputs.  
* Re-executing failed branches selectively.

This does not guarantee frontier-model performance. Instead, it creates a structured way to improve the reliability and usefulness of the models an organization is permitted and able to run.

**Business value:** Existing local compute and approved-model investments can support more sophisticated workflows than isolated chat or single-pass generation.

#### 5\. Controlled Compute and Resource Allocation

Circular can route different parts of a task to different models.

For example, a larger local model could handle planning and synthesis, while smaller or specialized models handle:

* Extraction.  
* Classification.  
* Code inspection.  
* Test generation.  
* Documentation retrieval.  
* Output validation.

**Business value:** Compute can be allocated according to task complexity and business importance instead of applying the largest available model to every step.

#### 6\. Auditability and Governance

Recursive execution naturally produces a task tree showing:

* What was planned.  
* Which executor performed each step.  
* Which model was used.  
* What tools were called.  
* What artifacts were produced.  
* What validation occurred.  
* Why a branch was retried, rejected, or escalated.

With durable state and tracing, Circular could provide an auditable record for debugging, evaluation, incident review, approval workflows, and compliance evidence.

**Business value:** Agent behavior becomes inspectable and governable rather than being represented only by a final response or opaque chat transcript.

#### 7\. Reusable Internal Agent Platform

Without a shared runtime, individual teams may independently build model clients, tool adapters, retry loops, recursive planners, state stores, evaluation hooks, and observability.

Circular can centralize these capabilities behind stable interfaces.

**Business value:** Reduced engineering duplication, faster experimentation, consistent controls, and a shared path from proof of concept to a supported internal platform.

### Priority Use Cases

#### Software Investigation and Root-Cause Analysis

Circular can divide an investigation by repository, service, log source, dependency, or hypothesis.

Agents can inspect evidence locally, compare findings, validate conclusions, and produce a traceable root-cause package.

This is especially valuable when a failure originates in an earlier workflow step and propagates downstream. Because Circular can preserve branch-level inputs, outputs, errors, and artifacts, an investigator can trace the failure back to the point where incorrect state first entered the execution tree.

#### Large Codebase Change Planning

The runtime can analyze affected modules, dependencies, tests, documentation, and deployment configuration before producing an implementation plan.

Execution can initially remain human-approved rather than fully autonomous.

#### Code Review and Validation

Separate solver and validator agents can inspect a proposed change, run local tests and static analysis, compare results against requirements, and escalate unresolved findings.

#### Internal Documentation and RAG Workflows

Circular can recursively search internal documentation, retrieve relevant evidence, compare sources, identify missing information, and synthesize a response without sending proprietary content outside the environment.

Recursive execution can also enhance RAG by allowing the runtime to:

* Break broad questions into targeted retrieval queries.  
* Retrieve evidence independently for each subproblem.  
* Validate whether the retrieved context actually supports the answer.  
* Re-query when evidence is incomplete.  
* Preserve citations and intermediate retrieval artifacts.  
* Synthesize across multiple internal sources.

#### Disconnected Developer Assistant

Engineers in restricted environments can use an approved local coding harness and model while Circular manages task decomposition, checkpoints, retries, and session continuity.

#### Evaluation of Local Models and Agent Harnesses

Because models and harnesses are replaceable, the same task suite can be executed across multiple combinations and compared using:

* Task success.  
* Correctness.  
* Latency.  
* Resource consumption.  
* Tool-use reliability.  
* Human intervention.  
* Recovery from failure.

This may become one of Circular’s most strategically useful capabilities: it can serve both as an execution runtime and as an evaluation harness for determining which local stack is suitable for a particular workload.

### Architectural Differentiation

Circular should be positioned as a **runtime and execution control plane**, not as a model, chatbot, or replacement for every agent framework.

A target architecture should expose stable contracts such as:

* `ExecutionStrategy` — direct, recursive, plan-solve-validate, or policy-driven execution.  
* `ExecutionEnvironment` — the lifecycle and isolation boundary for programmable execution, initially implemented by local and containerized RLM REPL adapters.  
* `AgentHarness` — Goose, a custom CLI agent, a sandboxed coding agent, or another tool-enabled executor that may run within or alongside an execution environment.  
* `ContextWorkspace` — scoped, auditable access to the artifacts and source context assigned to a task branch.  
* `ModelProvider` — Ollama, vLLM, llama.cpp, or another approved endpoint.  
* `StateStore` — local JSONL for development, followed by a durable database or workflow backend.  
* `ToolRegistry` — internal APIs, filesystems, source control, search, test runners, and MCP tools.  
* `Evaluator` or `Validator` — deterministic checks, model-based review, policy checks, and human approval.  
* `ArtifactStore` — plans, patches, logs, evidence, test results, summaries, and escalation packages.

Storage alone does not replace a programmable execution environment. A filesystem, JSONL file, database, or object store may hold context and artifacts, but an executor still requires bounded operations to inspect, search, transform, delegate, and persist results. This separation prevents transient REPL variables from becoming hidden workflow state and allows future non-REPL harnesses to participate without redesigning the runtime.

This preserves Circular’s central design rule:

> Circular owns execution semantics while remaining neutral about the model and harness used to perform the work.

### Risks and Trade-Offs

#### Recursive Cost and Latency

Recursive execution can multiply model calls and extend runtime, particularly when local GPU or CPU capacity is limited.

Mitigations:

* Recursion-depth limits.  
* Model-call budgets.  
* Execution timeouts.  
* Branch pruning.  
* Batched subtasks.  
* Result caching.  
* Explicit direct-versus-recursive routing.

#### Error Propagation

An incorrect early subtask can contaminate downstream synthesis.

Mitigations:

* Evidence-linked outputs.  
* Typed task-result contracts.  
* Branch-level validation.  
* Confidence thresholds.  
* Independent validators.  
* Selective branch re-execution.

#### Local Model Capability Limits

Decomposition cannot fully compensate for a model that lacks the necessary reasoning, domain knowledge, tool-use ability, or context capacity.

Mitigations:

* Benchmark approved models by task category.  
* Support heterogeneous model routing.  
* Prefer deterministic tools for verifiable operations.  
* Escalate when confidence or validation criteria are not met.  
* Keep humans in approval paths for high-impact actions.

#### Orchestration Complexity

A recursive runtime introduces state management, concurrency, recovery, observability, and policy complexity.

Mitigations:

* Begin with a narrow execution contract.  
* Persist every meaningful state transition.  
* Apply deterministic execution limits.  
* Keep artifacts separate from conversational context.  
* Delay broad multi-agent autonomy until execution traces and evaluations are reliable.

#### Security of Tool-Enabled Agents

Local execution does not automatically make agent actions safe. Shell, file, network, repository, and build-system access can create operational risk.

Mitigations:

* Containerized sandboxes.  
* Least-privilege tool scopes.  
* Read-only defaults.  
* Network restrictions.  
* CPU, memory, and execution limits.  
* Human approval gates.  
* Immutable audit logs.

#### Early Project Maturity

Circular is currently an early-stage implementation. Several enterprise capabilities in the roadmap are planned rather than complete.

**Mitigation:** Position Circular as an incubation project and validate its architecture through a bounded proof of concept before presenting it as production infrastructure.

## ---

## R — Recommendation

Proceed with Circular as a focused proof of concept for a **disconnected, local-first recursive software-engineering runtime**.

The proof of concept should determine whether recursive orchestration materially improves the usefulness, reliability, and governability of approved local models.

### Recommended Initial Workflow

Use one high-value, bounded software-engineering scenario:

> Given a software defect or engineering investigation, inspect a local repository and supporting artifacts, decompose the investigation, execute evidence-gathering subtasks, validate the findings, and produce a structured root-cause or change-plan report.

This workflow is suitable because it:

* Requires multiple related steps.  
* Benefits from parallel evidence gathering.  
* Produces artifacts that can be independently validated.  
* Has clear opportunities for human review.  
* Can be tested against known defects or historical incidents.  
* Demonstrates value without requiring fully autonomous code changes.

### Proof-of-Concept Scope

The first proof of concept should include:

1. A direct-versus-recursive task router.  
2. A durable recursive task tree with explicit states.  
3. One replaceable local-model provider adapter.  
4. One replaceable agent harness or tool-enabled executor.  
5. Containerized or otherwise isolated execution.  
6. Artifact-based handoffs between subtasks.  
7. A validator step with deterministic checks where possible.  
8. Configurable recursion, time, token, and compute budgets.  
9. Structured tracing of models, tools, prompts, artifacts, retries, and outcomes.  
10. An evaluation suite comparing direct execution with recursive execution.

### Success Measures

The proof of concept should be evaluated through measurable outcomes rather than demo quality alone.

Recommended measures include:

* Task-completion rate.  
* Correctness against a known answer or reviewer rubric.  
* Percentage of tasks completed without cloud access.  
* Human intervention and escalation rate.  
* Average execution time.  
* Model calls and tokens per successful task.  
* Local CPU, memory, and GPU consumption.  
* Percentage of failed branches recovered without restarting the complete run.  
* Reproducibility across repeated executions.  
* Ability to switch models without changing the workflow definition.  
* Ability to switch harnesses without changing the recursive strategy.  
* Quality improvement over a direct, single-pass local-model call.  
* Completeness of the execution trace and supporting evidence.

### Phased Delivery

#### Phase 1 — Runtime Foundation

Complete the baseline provider, configuration, state, tracing, and direct-execution interfaces.

Formalize the initial abstractions for:

* Model provider.  
* Execution strategy.  
* State store.  
* Artifact store.  
* Context workspace.  
* Execution environment.  
* Agent harness.  
* Task and result contracts.

Wrap the RLM library behind these contracts so its REPL remains the first implementation rather than Circular's permanent public abstraction.

#### Phase 2 — Safe Recursive Execution

Add:

## 

* Recursive task decomposition.  
* Depth and resource budgets.  
* Artifact passing.  
* Branch-level recovery.  
* Container isolation.  
* Direct-versus-recursive routing.

#### Phase 3 — Validation and Evaluation

Add:

* Planner, solver, and validator roles.  
* Deterministic tool checks.  
* Benchmark task suites.  
* Comparative reporting across models, harnesses, and strategies.  
* Failure classification and recovery metrics.

#### Phase 4 — Enterprise Integration

Add:

* Approved internal tools.  
* MCP integration.  
* Durable database or workflow-backed state.  
* OpenTelemetry.  
* Policy enforcement.  
* Human approval.  
* Escalation and investigation packages.

#### Phase 5 — Local Agent Platform

Expose Circular through a local API and operational dashboard so multiple approved applications, developer tools, or internal workflows can use the same governed runtime.

### Decision Requested

Approve Circular as an incubation project and authorize a bounded proof of concept focused on one disconnected software-engineering workflow.

The proof of concept should validate three core hypotheses:

1. Recursive execution materially improves selected local-model task outcomes compared with direct execution.  
2. Models, harnesses, and execution strategies can be replaced independently through stable interfaces.  
3. The system can operate with useful observability, safety limits, and reproducibility without access to third-party models or cloud services.

If these hypotheses are demonstrated, Circular can evolve into a strategic internal platform for secure, resilient, and vendor-neutral agentic automation.

## 

## ---

### Recommended Positioning Statement

> Circular is a local-first execution control plane for recursive agents. It enables organizations to run complex, auditable AI workflows on infrastructure and models they control while keeping orchestration independent from any specific model provider or agent harness.

### Concise Business Pitch

> Most agent systems assume continuous access to a powerful hosted model. Circular is designed for environments where that assumption fails. It combines replaceable local models, tool-enabled agent harnesses, durable state, recursive decomposition, and validation to execute complex work without making a third-party model the architectural center of the system.

> ## 

## 