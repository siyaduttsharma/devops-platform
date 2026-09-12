# Postmortem: <title>

- **Incident:** INC-YYYYMMDD-<slug>
- **Severity:** SEV<N>
- **Date / duration:** YYYY-MM-DD, HH:MM-HH:MM UTC (<N> minutes of impact)
- **Authors:**
- **Status:** Draft | In review | Final

> Postmortems are blameless. We look for how the system and process allowed
> the failure, not for who made a mistake.

## Summary

Two or three sentences: what happened, impact, how it was resolved.

## Impact

- Who was affected (teams, environments, customers)?
- Error budget consumed (from the SLO dashboard):
- Deployments blocked / failed:

## Timeline (UTC)

| Time  | Event |
|-------|-------|
| HH:MM | Change merged / deployed |
| HH:MM | Alert `<name>` fired |
| HH:MM | Incident declared, IC: |
| HH:MM | Mitigation applied |
| HH:MM | Resolved |

## Root cause and contributing factors

Use "5 whys" or a causal diagram. Include the trigger, the underlying cause,
and why our safeguards (tests, canary analysis, alerts) did not stop it.

## Detection

How long from start of impact to alert? Was the alert actionable? Did the
runbook help?

## What went well / what went poorly / where we got lucky

## Action items

| Action | Type (prevent/detect/mitigate) | Owner | Ticket | Due |
|--------|--------------------------------|-------|--------|-----|
|        |                                |       |        |     |
