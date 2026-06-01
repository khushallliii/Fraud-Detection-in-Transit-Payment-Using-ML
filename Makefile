IMAGE_NAME := fraud-detection-lab

export PYTHONDONTWRITEBYTECODE := 1
export PYTHONUNBUFFERED := 1

.DEFAULT_GOAL := help

.PHONY: help lint format typecheck test fix check build run

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}'

lint: ## Run ruff linter
	uv run ruff check .

format: ## Run black formatter (check mode)
	uv run black --check .

typecheck: ## Run mypy type checker
	uv run mypy src/

fix: ## Auto-fix ruff violations and reformat with black
	uv run ruff check --fix .
	uv run black .

test: ## Run tests with coverage
	uv run pytest

check: lint format typecheck test ## Run all checks (lint, format, typecheck, test)

build: ## Build the Docker image
	docker build -t $(IMAGE_NAME) .

run: ## Run the Docker container
	docker run --rm $(IMAGE_NAME)
