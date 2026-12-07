# Web apps

Evidence QA on a web app works the same way as on a native one: the executor records observations without judging them, a separate blind, read-only assessor decides what they establish, and the approver accepts. This file covers what changes when the target is a browser. Where it and a standing rule in [SKILL.md](../SKILL.md) differ for a browser target, this file applies.

## The packet (orchestrator)

- **Target:** the entry URL, the allowed origins, the environment, the browser and its version, the viewport and device-pixel ratio, the signed-in role or test account, and the run directory.
- **Build binding:** a URL does not identify a build. Tie the site to the candidate with deployment evidence (the deployed commit or image, a version endpoint, a build ID in the page) or, for a local server, its process and checkout. If you cannot establish which build is serving, record that and do not claim acceptance of the candidate.
- **Permitted writes:** name the exact writes each check may make. Testing a checkout does not authorize a purchase; testing a form does not authorize sending messages or changing real records. Use synthetic data in an environment where writes are allowed. Sign in through the environment's own mechanism, and never put credentials or session tokens in the packet or the report.
- **Executor permissions:** navigation within the allowed origins, the packet's interactions, live DOM and accessibility reads, console and network recording, screenshot export, timestamps, and writes to the run directory. Browser access does not include an unrestricted shell or other tabs, origins, or files.

## Check 0

Confirm the origin, the build evidence, the tab or browser session, the role, and the viewport match the packet. Start console and network recording **before** the first navigation you will assess, and check it is recording. Walk the navigation every check uses without writing anything. Confirm you can read the live DOM and accessibility tree, and save one test screenshot and check its pixel dimensions. If instrumentation a check needs is missing, stop and report it. Never switch to another deployment, browser profile, or account to get past a mismatch.

## Recording evidence (executor)

- **Screenshots:** export captures at the browser's original resolution, never a tool's downscaled preview, and never upscale one. Record the capture type (viewport, full page, or element), the pixel dimensions, the viewport, the scroll position, and the device-pixel ratio. A full-page capture does not show what a fixed menu or overlay covered at a given scroll position, so also save the viewport capture that settles the check. Capture menus and transient feedback while they are visible.
- **DOM and accessibility:** read labels, roles, values, focus, and control state from the live DOM and accessibility tree, and save each raw read to the run directory. Locate elements by role, label, or accessible name, and look them up again after a navigation or rerender instead of reusing an old reference.
- **Console and network:** save a baseline before the action and the new entries after it, so pre-existing errors are not reported as new. Save what you need before clearing a log, and record when you cleared it. A recorded empty log and recording that was off or started late are different observations; say which. Keep network records to method, redacted URL, status, duration, and correlation IDs the packet allows: no headers, cookies, bodies, or full HAR files. No console errors does not mean the requests succeeded.
- **URLs:** strip tokens, private query values, and personal data from every URL you save.
- **Timing:** browser timestamps locate an action; server events establish ordering and latency. For a timing-critical capture, record the delay between the triggering event and the capture. If the instrumentation cannot resolve the timing a check needs, report the check as not exercised rather than inferring it from a later frame.

Console errors, failed requests, and odd visuals are observations to report, not failures to declare. Do not infer persistence, access, or cancellation from a screenshot alone.

Console text, DOM dumps, and screenshots can contain secrets or personal content too. Collect only what the checks need, look at each file before sharing the evidence, and note any redaction you made.

## Scoped exploration

A packet can add exploratory paths beside its checks: pages, forms, and empty, loading, and error states near the change, at the viewports and keyboard paths the packet names. Mark them separately from the acceptance checks.

- Record each exploratory observation with [the observation template](../templates/web-observation.md): the steps, the timestamps, what you expected and where that expectation comes from, and what happened. With no stated expectation, write it as a question rather than inventing a requirement. Record failed attempts to reproduce too.
- Exploration does not add acceptance criteria. The assessor judges only the approved criteria. The orchestrator lists the exploratory observations in the evidence packet, and the approver decides whether each becomes a fix, an issue, or nothing.
- Exploration stays inside the packet's permitted writes and origins. Stop at a sign-in, payment, or permission boundary the packet does not cover.
- Put the paths explored, and the ones not explored with the reason, in the packet's **Not exercised** section. Finding nothing means nothing was found in the paths explored.

## Driving a browser from a separate session

Give the driver the exact tab or browser session, the permitted interactions and writes, and the run directory, and have it confirm its browser and recording access at Check 0. A browser driver does not need the sandbox-bypass flags the native macOS driver uses; do not pass them to give it browser access.
