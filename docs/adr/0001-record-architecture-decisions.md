# 0001. Record architecture decisions

- **Status:** Accepted
- **Date:** 2026-12-10
- **Deciders:** platform-team

## Context

The platform is shared infrastructure for every product team. Decisions made
here (network topology, cluster runtime, deployment model) are expensive to
reverse and are frequently questioned by new engineers months later.

## Decision

We will keep Architecture Decision Records in `docs/adr/`, numbered
sequentially, reviewed through normal pull requests.

## Consequences

- Rationale is discoverable next to the code it governs.
- Small overhead for each significant change; trivial changes do not need ADRs.
