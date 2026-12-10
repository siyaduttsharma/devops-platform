# Internal DevOps & Cloud Platform - developer entrypoint.
# Run `make help` to list targets.

SHELL        := /usr/bin/env bash
.SHELLFLAGS  := -eu -o pipefail -c
.DEFAULT_GOAL := help

ENV          ?= dev
TF_DIR       := terraform/envs/$(ENV)
SERVICE_DIR  := services/control-plane
CHART_DIR    := deploy/helm/control-plane
IMAGE_REPO   ?= ghcr.io/siyaduttsharma/platform-control-plane
IMAGE_TAG    ?= $(shell git rev-parse --short HEAD 2>/dev/null || echo dev)

.PHONY: help
help: ## Show this help
	@awk 'BEGIN {FS = ":.*##"; printf "Usage: make \033[36m<target>\033[0m [ENV=dev|staging|prod]\n\n"} \
	  /^[a-zA-Z0-9_.-]+:.*?##/ { printf "  \033[36m%-22s\033[0m %s\n", $$1, $$2 }' $(MAKEFILE_LIST)

## ---------- Tooling ----------
.PHONY: bootstrap
bootstrap: ## Install pre-commit hooks and Python dev deps
	pre-commit install --install-hooks
	cd $(SERVICE_DIR) && python -m pip install -e ".[dev]"

.PHONY: lint
lint: ## Run all linters via pre-commit
	pre-commit run --all-files

## ---------- Terraform ----------
.PHONY: tf-fmt
tf-fmt: ## Format all Terraform code
	terraform fmt -recursive terraform/

.PHONY: tf-init
tf-init: ## terraform init for ENV
	terraform -chdir=$(TF_DIR) init -input=false

.PHONY: tf-validate
tf-validate: tf-init ## terraform validate for ENV
	terraform -chdir=$(TF_DIR) validate

.PHONY: tf-plan
tf-plan: tf-init ## terraform plan for ENV (writes tfplan)
	terraform -chdir=$(TF_DIR) plan -input=false -out=tfplan

.PHONY: tf-apply
tf-apply: ## Apply a previously generated plan for ENV
	terraform -chdir=$(TF_DIR) apply -input=false tfplan

## ---------- Control-plane service ----------
.PHONY: test
test: ## Run unit tests for the control-plane API
	cd $(SERVICE_DIR) && pytest -q

.PHONY: run
run: ## Run the control-plane API locally with reload
	cd $(SERVICE_DIR) && uvicorn app.main:app --reload --port 8080

.PHONY: docker-build
docker-build: ## Build the control-plane container image
	docker build -t $(IMAGE_REPO):$(IMAGE_TAG) $(SERVICE_DIR)

## ---------- Kubernetes ----------
.PHONY: helm-lint
helm-lint: ## Lint the Helm chart against every environment values file
	helm lint $(CHART_DIR)
	@for f in $(CHART_DIR)/values-*.yaml; do helm lint $(CHART_DIR) -f $$f; done

.PHONY: helm-template
helm-template: ## Render the Helm chart for ENV
	helm template control-plane $(CHART_DIR) -f $(CHART_DIR)/values-$(ENV).yaml

.PHONY: clean
clean: ## Remove local build and cache artifacts
	find . -type d \( -name __pycache__ -o -name .pytest_cache -o -name .ruff_cache \) -prune -exec rm -rf {} +
	find terraform -name tfplan -delete
