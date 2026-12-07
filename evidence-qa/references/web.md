# Web application exploration

Use this extension for browser-based checks and exploratory QA. The executor gathers observations; a separate, blind, read-only assessor decides what they establish. Discovery does not authorize new acceptance criteria or mutating actions.

## Plan the scope (orchestrator)

Record the entry URL, allowed origins, environment, candidate/build identity, browser/version, viewport and device-pixel ratio, authentication role and a new run directory. Bind a local app to its process/build when available; for a remote site use deployment/build evidence. A URL alone does not identify a candidate. If the deployed candidate cannot be established, record that limit and do not claim candidate-specific acceptance.

Write a small coverage map: navigation, primary journeys, forms, empty/loading/error states and the relevant responsive/keyboard combinations. Map acceptance checks to approved criteria. Mark exploratory paths separately; a discovered problem is an observation until assessed, not a new acceptance gate.

State allowed test accounts/fixtures and exact permitted writes. Testing a checkout does not authorize a purchase; testing a form does not authorize sending messages or changing production records. Use synthetic data in a permitted environment. Stop on an authentication, payment, permission or safety boundary that the packet does not cover. Use the environment's secure authentication mechanism; never put credentials or session tokens in the report.

## Check 0 (executor)

Confirm the target origin, environment/build evidence, browser tab/session, role and viewport match the packet. Enable console/network recording before the navigation being assessed, verify it is recording, then walk the named navigation without writes. Confirm live DOM/accessibility inspection; save a test screenshot and verify its dimensions. Distinguish a recorded empty log from unavailable or late-started recording. Record missing instrumentation and stop if it prevents a required check. Do not silently substitute another deployment or browser account.

## Explore and preserve observations (executor)

For each named page or permitted flow:

1. Record UTC timestamps immediately before and after the action, the URL and relevant preconditions. Keep tokens, private query values and personal data out of saved URLs.
2. Inspect the live DOM/accessibility tree, visible labels, focus state and control state. Use semantic locators, labels or accessible names; re-read after navigation or rerender rather than trusting stale element references.
3. Save relevant console output and network metadata after navigation and significant interactions. Capture a baseline first, distinguish pre-existing from newly observed entries, and preserve relevant output before clearing logs. If clearing/resetting is needed, record when it happened. Browser console silence does not establish network success.
4. Exercise the packet's valid, invalid, empty, boundary and keyboard interactions. Test responsive viewports and longer content only where planned and safe. Record loading, disabled, error and recovery states rather than inspecting only the initial page.
5. Save screenshots and the raw DOM/accessibility reads needed to understand the observation. Capture transient menus or feedback while visible. For a multi-step or nonvisual result, retain a sequence or approved backend correlation, not only the final frame.
6. Record expected behavior from the criterion or stated source separately from actual observations. If there is no established expectation, label it a question; do not invent a requirement. Record retries and attempts, including failures to reproduce.

Use [the observation template](../templates/web-observation.md). The executor does not assign pass/fail, final severity or an overall readiness verdict. Console exceptions, failed requests and unusual visuals are evidence to investigate, not automatic product failures.

## Evidence quality and privacy

Export original-resolution browser captures rather than downscaled tool previews. Save the capture type (viewport, full page or element), pixel dimensions, viewport and device-pixel ratio. A full-page screenshot does not prove a fixed-position overlay or menu was visible at the same scroll position; preserve the decisive viewport too. Do not upscale previews and call them full resolution.

Never overwrite evidence; use unique action/attempt filenames in each new run directory. Keep observations and media linked by stable IDs. Verify every referenced file exists and is readable. If capture fails, preserve the error and live DOM text; do not claim text proves layout, contrast or animation.

Network evidence should normally contain method, redacted URL, status, duration and permitted correlation IDs, not headers, cookies, bodies or full HAR exports. Console text, DOM dumps and screenshots can also expose secrets or personal content. Prefer synthetic accounts, collect only needed fields and inspect artifacts before sharing. Use approved restricted storage for necessary sensitive originals, if any; share redacted copies with an explicit redaction note. Evidence requirements never authorize capturing or publishing secrets.

Browser timestamps locate actions; use server events or appropriate instrumentation to establish server ordering and latency. Report instrumentation gaps. Do not infer persistence, authorization or cancellation from a screenshot alone.

## Reconcile observations (orchestrator and assessor)

Give the assessor the raw run records first, without the orchestrator's verdict or proposed severity. The assessor then compares them with the draft packet under the parent skill's independent-assessment procedure.

After independent assessment, use [the issue taxonomy](issue-taxonomy.md) for assessed findings. Deduplicate only with evidence of a shared defect; retain all observation IDs and affected routes. A shared error message alone does not establish one root cause. Mark suspected duplicates as such rather than discarding them.

For each assessed issue retain location, preconditions, ordered reproduction steps, expected/actual behavior, reproducibility, decisive evidence, observed impact and category. Keep hypotheses separate from observations. Sort by assessed severity, compute totals from the deduplicated issue list, and account separately for open questions and unexercised paths. Zero findings means only that none were established in the exercised scope.

Use the existing evidence packet, decision sheet and assessment-round limits. Put exploration coverage and blockers under the packet's completion summary and Not exercised section; do not create a competing sign-off report. Only approved criteria drive acceptance assessment. Newly discovered scope proposals go to the approver without silently expanding the run.
