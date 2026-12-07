# Web observation record

This is an executor's evidence record, not a pass/fail or severity report. Repeat the observation section for each action or finding. Use synthetic placeholders below; never insert credentials or private record bodies.

## Run identity

Run ID and evidence directory:
Candidate/build and binding evidence:
Environment and redacted origin:
Browser/version, tab/session, role (no credentials):
Viewport, device-pixel ratio and capture capability:
Allowed scope and writes:
Criterion/check IDs and separately marked exploratory paths:

## Observation <ID>

Check/criterion or exploratory path:
Redacted URL/location:
Preconditions and synthetic fixture references:
Expectation and its source, or open question:

| Step | Action | UTC before | UTC after | Actual observation | Evidence files |
| --- | --- | --- | --- | --- | --- |
| 1 | <exact action> | <timestamp> | <timestamp> | <observed state only> | <relative paths> |

Reproduction attempts and differing outcomes:
Console baseline and new relevant entries (redacted):
Network method/status/timing and allowed correlation IDs (no headers/bodies):
Screenshot type, pixel dimensions, viewport/scroll state and filenames:
Live DOM/accessibility excerpt filename:
Capture/tool failures, retries and evidence limits:
Privacy/redaction notes:
Possible related observation IDs (not a deduplication verdict):

## Coverage and run issues

Pages/flows exercised:
Inputs, keyboard and viewport combinations exercised:
Not exercised and why:
Safety/authentication/instrumentation blockers:
Unresolved expectation questions:

## Handoff

The independent assessor reads raw observations first, then the draft packet. Assessed findings, severity, deduplication and readiness belong to that later stage and must not be prefilled in this executor record. The orchestrator incorporates the results in the parent skill's evidence packet and decision sheet.
