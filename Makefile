.PHONY: install lint pylint format typecheck test coverage check clean

install: ## Install dependencies
	uv sync

lint: ## Run ruff linter
	uv run ruff check src/ tests/

pylint: ## Run pylint code quality rating
	uv run pylint src/circular/

format: ## Run ruff formatter
	uv run ruff format src/ tests/

format-check: ## Check formatting without applying
	uv run ruff format --check src/ tests/

typecheck: ## Run pyright type checker
	uv run pyright src/

test: ## Run tests
	uv run pytest -x -v

coverage: ## Run tests with coverage report
	uv run pytest --cov=circular --cov-report=term-missing --cov-report=html -v

check: lint pylint format-check typecheck test ## Run all checks

clean: ## Remove build artifacts and caches
	rm -rf .pytest_cache .ruff_cache __pycache__ src/circular/__pycache__
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-15s\033[0m %s\n", $$1, $$2}'
