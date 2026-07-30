# AGENTS.md

# AI Agent Guidelines

This document provides instructions for AI coding agents (Claude Code, ChatGPT, GitHub Copilot, Cursor, Goose, etc.) when contributing to this repository.

The primary objective is to preserve the architectural principles of Circular while producing maintainable, well-tested code.

---

# Project Principles

Circular is a **local-first recursive agent runtime**.

Core design principles:

* Circular decides **how work executes**, not **which model executes it**.
* Model providers, agent harnesses, execution strategies, and storage backends are replaceable.
* Favor composition over inheritance.
* Keep orchestration independent from inference.
* Design APIs around protocols/interfaces whenever practical.
* Avoid introducing unnecessary framework coupling.

When making implementation decisions, prioritize:

1. Replaceability
2. Deterministic behavior
3. Local-first execution
4. Clear abstractions
5. Testability

---

# Package Management

* Use **uv** exclusively.
* Never generate `requirements.txt`, `pip install`, Poetry, or Pipenv commands.
* Add dependencies using:

```bash
uv add <package>
```

* Synchronize environments with:

```bash
uv sync
```

* Commit `uv.lock` whenever dependencies change.
* Never manually edit `uv.lock`.

---

# Python Version

* Minimum supported version: **Python 3.13**
* Do not introduce syntax or APIs incompatible with Python 3.13.

---

# Code Style

Before considering work complete, run:

```bash
make format
make lint
make pylint
make typecheck
make test
make check
```

Formatting:

* Use repository formatter only.
* Avoid manual formatting changes unrelated to the task.

Linting:

* Ruff
* Pylint

Type Checking:

* Pyright

Do not suppress warnings without justification.

---

# Architecture Guidelines

## Keep Components Replaceable

New features should avoid tightly coupling:

* model implementations
* execution runtimes
* storage layers
* agent harnesses

Prefer dependency injection or protocol-based interfaces.

Good:

* introduce a protocol
* register an implementation
* configure implementation

Avoid:

* hardcoded providers
* provider-specific logic leaking into orchestration
* large conditional chains selecting implementations

---

## Orchestration

Business logic belongs in orchestration components.

Model wrappers should only:

* translate requests
* invoke providers
* normalize responses

They should not contain workflow logic.

---

## State

Treat runtime state as explicit.

Avoid hidden globals.

State should be passed through clearly defined interfaces.

Long-running execution should preserve enough information for:

* retries
* recursion
* resumability
* debugging

---

## Recursion

Recursive execution should:

* make measurable forward progress
* terminate cleanly
* surface failures explicitly
* avoid unbounded recursion

Never assume a frontier model is available.

Local execution must remain a first-class path.

---

# Logging

Use **structlog**.

Never use `print()` in production code.

Logging levels:

* DEBUG
* INFO
* WARNING
* ERROR

Never log:

* secrets
* credentials
* API keys
* tokens

Prefer structured logging over formatted strings.

---

# Configuration

Configuration should be:

* YAML
* two-space indentation
* snake_case keys
* no tabs

Prefer configuration over hardcoded constants.

---

# Data Models

Use **Pydantic v2** for application models.

Avoid dataclasses unless there is a compelling performance or interoperability reason.

Validate external inputs.

Keep models immutable when practical.

---

# Error Handling

Raise meaningful exceptions.

Avoid bare `except:` blocks.

Preserve exception context when rethrowing.

Failures should provide enough context for debugging without exposing secrets.

---

# Testing

Framework:

* pytest

Tests belong in:

```text
tests/
```

Requirements:

* New functionality requires tests.
* Critical logic should have focused unit tests.
* Prefer deterministic tests.
* Avoid unnecessary sleeps or timing assumptions.
* Mock only true external boundaries.
* Keep tests readable and isolated.

---

# Performance

Prefer clear code first.

Optimize only after identifying a bottleneck.

Avoid unnecessary allocations or repeated model initialization.

Keep startup costs low.

---

# Dependencies

Before introducing a dependency:

* Prefer the standard library.
* Reuse existing project dependencies.
* Justify large frameworks.
* Minimize transitive dependencies.

---

# Security

Never:

* hardcode credentials
* commit secrets
* commit API keys

Read secrets from environment variables.

Use `.env.example` as the contract for required configuration.

---

# Docstrings

Use **Google-style docstrings** for all public modules, classes, functions, and methods.

Public APIs should document:

* Purpose of the object.
* Arguments.
* Return values.
* Raised exceptions (when relevant).
* Important implementation notes or side effects.

Example:

```python
def solve_task(task: Task, *, recursive: bool = False) -> TaskResult:
    """Execute a task using the configured execution strategy.

    Args:
        task: Task to execute.
        recursive: Whether recursive decomposition is enabled.

    Returns:
        The final task result.

    Raises:
        TaskExecutionError: If execution cannot be completed.
    """
```

Guidelines:

* Write docstrings as complete sentences.
* Keep implementation details in comments, not docstrings.
* Update docstrings whenever behavior changes.
* Avoid documenting information already obvious from type hints.
* Do not write redundant docstrings such as `"Returns True if successful."`

---

## Comments

Comments should explain **why**, not **what**.

Prefer expressive code over excessive comments.

Use comments for:

* Architectural decisions.
* Non-obvious algorithms.
* Performance trade-offs.
* Compatibility workarounds.
* References to papers or specifications.

Avoid comments that merely restate the code.

Good:

```python
# Persist checkpoints here so recursive execution can resume after interruption.
```

Avoid:

```python
# Increment i
i += 1
```

---

# Git

Follow Conventional Commits.

Examples:

* feat:
* fix:
* docs:
* refactor:
* test:
* chore:
* ci:

Keep commits focused on one logical change.

---

# Pull Requests

Before opening a PR:

* Read `.github/pull_request_template.md`.
* Complete every section.
* Describe how the change was verified.
* Do not leave placeholder text.
* Include AI tooling used.

---

# What Agents Should Avoid

Do not:

* manually edit `uv.lock`
* introduce provider-specific assumptions into orchestration
* bypass abstractions for convenience
* add unnecessary dependencies
* disable linting or type checking to make code pass
* leave TODOs without context or tracking

---

# When Unsure

When multiple implementations are possible, prefer the solution that:

1. preserves replaceability
2. minimizes coupling
3. keeps orchestration independent of inference
4. improves testability
5. maintains local-first execution
