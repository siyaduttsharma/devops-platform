# 0005. Python/FastAPI for the platform control plane

- **Status:** Accepted
- **Date:** 2026-12-10
- **Deciders:** platform-team

## Context

The platform needs an internal API that exposes a service catalog and lets
teams trigger deployments without needing direct Git or cluster access.
The team's strongest language is Python; most tooling (scripts, Lambdas)
is already Python.

## Decision

Build the control plane with FastAPI + Pydantic v2, served by Uvicorn,
packaged as a distroless-style multi-stage container running as non-root.

## Consequences

- Typed request/response models give us OpenAPI docs for free.
- Async I/O fits the workload (mostly waiting on Git/Argo APIs).
- Python startup and memory footprint are larger than Go; acceptable for an
  internal service at our request volumes.
