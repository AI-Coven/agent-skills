---
name: evidence-qa
description: Run acceptance QA and scoped web exploration as evidence gathering plus a separate blind assessment. One agent records timestamped, full-resolution evidence without judging it; a separate read-only session decides whether the evidence establishes each acceptance criterion; the approver sees judgement calls and disagreements. Use for running-app or browser journeys, screenshots, accessibility reads, console/network observations and backend correlation, or to assemble or assess a QA packet. Browser guidance is tool-neutral; the capture helpers in scripts/ are macOS-only.
---

# Evidence QA

QA here is two jobs done by two different sessions:

- **Gathering evidence.** The **executor** runs each check against the exact candidate and records what happened: timestamped actions, full-resolution screenshots, accessibility-tree reads, diagnostics, and backend extracts. It reports what it saw and does not decide pass or fail.
- **Judging evidence.** The **assessor**, a fresh read-only session that did not implement the change or run the checks, decides from the evidence alone whether each acceptance criterion is established.

The **orchestrator** (the agent that delivered the change) writes the packet of checks, runs them as the executor or hands the UI steps to a separate driver agent, correlates the observations with backend evidence, sorts each check as clear-cut or a judgement call, and assembles one evidence packet. The **approver** (the person who accepts the change) sees a decision sheet with only the judgement calls and any check the two agents still disagree on; clear-cut checks sit in a digest below it.

The assessment is a readiness verdict, not acceptance. The approver accepts.

For web applications, read [references/web.md](references/web.md) before writing or executing the packet. It adds scoped exploration, browser console/network evidence, an [observation template](templates/web-observation.md) and an [issue taxonomy](references/issue-taxonomy.md) without changing the executor/assessor split. The executor records observations; final severity and deduplication follow independent assessment. Exploratory findings do not silently become acceptance criteria. The bundled capture scripts remain macOS-only; browser capture uses the available browser tooling.

**Pin the models.** Choose the model for a driver and for the assessor, and pass each explicitly on every run. If you rely on a tool's default, an update to that default silently changes your QA, and two candidates' QA stop being comparable.

## Clear-cut or judgement call

Mark every check as one or the other when you write the packet:

- **Clear-cut:** a binary, observable outcome. The button is present or not; the request was cancelled on the server or not; the screenshot shows the error text or not.
- **Judgement call:** look and feel, motion, density, reading a platform's design guidelines, what a criterion means, a trade-off, or anything the spec does not settle. A judgement call also gets its question, the options, and your recommendation, for the decision sheet.

The approver's attention goes to judgement calls. Spending it on checks with an unambiguous result is what this split exists to stop.

## Run directories

Every run gets a new directory, for example `~/qa-evidence/<change>/run-K/` (K = 1, 2, …), holding its packet, log, report, screenshots, and observation logs. Never reuse a run directory; a rerun is a new `run-K`. Do not put evidence in `/tmp`, which is cleared on reboot. Keep the run directories after acceptance: they are the original evidence.

## Standing rules for the executor

These apply to every run, whether the orchestrator executes the checks itself or hands them to a driver. The packet adds its target, safety limits, and checks.

1. **Evidence only.** Report exactly what you observe, including anything unexpected. Do not judge pass or fail.
2. **One target.** For a native app, act only on the instance the packet names by path and process id; verify both. For a web app, verify the named origin, environment, browser tab/session and role. The orchestrator binds the target to the candidate SHA/build and backend, using process identity locally or deployment evidence remotely. If that binding is missing, flag it rather than assuming the URL proves a candidate.
3. **Timestamps.** Run `date -u +%H:%M:%S` immediately **before and after** every action, and report both. The server clock is the reference for timing; your timestamps only locate the action.
4. **Screenshots.** Capture full-resolution images of the app window with the capture helper ([references/macos.md](references/macos.md) on macOS). Menus and popovers open over the window are included, so capture a menu while it is open. Anything drawn outside the window's rectangle is cut off; if a menu extends past the window edge, say so and quote the cut-off items from the accessibility tree. Do not save a computer-use tool's own screenshots as evidence: they are downscaled. For browser targets, export original-resolution captures and record dimensions, viewport, device-pixel ratio and capture type as described in [references/web.md](references/web.md); do not use downscaled previews. If a capture fails, report the error and quote the relevant accessibility text instead. **Never overwrite a file:** if the name is taken, add `-2`, `-3`, … and report the name you used.
5. **Quote UI text exactly** as shown, from the live accessibility tree where possible.
6. **Check 0 first.** If any Check 0 item does not match the packet, stop the run and report it.
7. **Stop rather than improvise.** If a step cannot be done within the safety limits, stop and report it.
8. **Flag weak checks.** If a check's steps cannot produce an observation that tells its named outcomes apart, say so under **Run issues**.
9. **Final reply.** One heading per check, then each report item with its before and after timestamps and the screenshot filenames. End with **Run issues**: tool errors, retries, permission prompts, and any ambiguity you resolved.
10. **Read the live accessibility tree.** A computer-use tool's view of the tree can be stale (missing menus, controls it cannot open). Read identifiers, labels, values, state, and menus from the live tree with the accessibility helper, and save each raw read to the run directory beside the captures. For browser targets, use live DOM/accessibility inspection and semantic locators, and refresh references after rerenders. Use a computer-use tool only to click elements it lists by name and to type. **Never click by screen coordinates.**

Save every raw observation the report relies on (accessibility dumps, clipboard reads, diagnostics) as a file in the run directory, so the assessor reads the same thing you did.

## Writing the packet (orchestrator)

- **Target:** the exact app path and pid for native apps, or origin, environment, browser tab/session and role for web apps; the candidate SHA/build binding, backend origin, and run directory. For web apps also record browser/version, viewport and device-pixel ratio.
- **Safety limits:** what may be clicked, sent, or changed. List the one message or write each check may make; everything else is read or cancel.
- **Check 0 (preflight):** confirm the native pid/path or web target identity, walk the navigation every check uses without sending anything, and verify an original-resolution capture. For web targets also confirm live DOM, console and network instrumentation required by the packet.
- **Per check:** preconditions, exact steps, screenshot points with filenames, and the named alternative outcomes (A, B, C, …) the executor reports against. Outcomes describe visible state only; time limits and ordering come from the server clock, never from the executor's timestamps.
- **Qualifying condition:** the backend state that must hold for the check to count at all, such as a terminal `cancelled` state for a cancel check, or a job still running after relaunch for a reattach check. The executor cannot see it; the orchestrator evaluates it.
- **Executor permissions:** for native apps, list the allowed capture/accessibility helpers, timestamp commands, clipboard-diagnostic writes and run-directory reads. For web apps, allow only the packet's scoped browser navigation and semantic interactions, live DOM/accessibility reads, console/network observation, original-resolution screenshot export, timestamp reads and evidence writes to the run directory. Browser permissions do not imply unrestricted shell or access to unrelated tabs, origins or files.
- **Decisive observation:** name the screenshot or accessibility read that settles the criterion. If nothing the executor can observe settles it, change the check.
- **Design for the executor's latency:** an agent's action or read takes 10 to 35 seconds. Make the window for the scenario far longer than that (for example, a response long enough that a cancel lands mid-run). Never ask for "immediately". Sub-second targets belong to instrumentation or a post-merge smoke test, not to an agent driving the UI.
- **Timing-critical screenshots** are the orchestrator's: watch the backend for the triggering event (first stored output, a cancel request) and capture the same target at that moment, while the driver drives the journey. Use the capture helper against the named pid for native apps, or an original-resolution browser capture of the named tab/session for web apps. Record any capture delay; if the available instrumentation cannot resolve the required timing, report the check as unexercised rather than inferring it from a later frame.
- **Fresh state:** use new records and accounts where a stale earlier state could mask the result.
- **Kind:** mark each check clear-cut or judgement call; a judgement call gets its question, options, and recommendation.
- **Shared views:** for a view shared across platforms, run every check on one platform and the main state on the others, and list the remaining combinations under "Not exercised".

## Confirming each check (orchestrator)

Correlate every check with backend evidence (server logs, database state, event records) by server time, then confirm both:

1. the qualifying condition was met; and
2. the decisive observation exists.

If either fails, fix the packet and rerun that check in a new run directory. The approver never has to ask for a rerun, and hears of a failed check only if its fix changes scope. After two reruns of the same check, record it as **not exercised**, with the cause and what would make it reachable.

## Building the evidence packet (orchestrator)

Write one HTML file per candidate, `evidence-<short SHA>.draft.html`, beside the run directories, with screenshots referenced by their paths (`run-K/<name>.png`), so the assessment reads the same content the approver will. Write it by hand; it is a report, not a template. Sections, in order:

1. **Decision sheet.** Only the judgement calls and any check the agents still disagree on. Each entry gives the question, the captures, the options, and your recommendation; a disagreement entry also gives both verdicts. When there is none, the packet opens with "No decisions: digest only".
2. **Digest.** One entry per clear-cut check with its status, and its evidence in a collapsed `<details>` section. The approver should be able to decide from the sheet and the digest; everything below supports them.
3. **Completion summary.**
4. **Acceptance table:** each criterion with its status.
5. **Evidence per criterion.**
6. **Candidate identity:** the SHA, the build, and the backend it ran against.
7. **Gates:** CI and review results for this candidate.
8. **Agent agreement:** both verdicts, added after the assessment.
9. **Sign-off.**
10. **Not exercised:** each check or combination not run, and why.

Rules for the contents:

- **Each criterion** gets its kind, its expected behaviour, the observed result, the decisive evidence, and a status: passed, failed, not exercised, deferred (with its scope decision), or verified after merge (with the verification still owed). Name how each result was established: seen in the UI, confirmed from backend state, measured, or covered by a regression test.
- **Each screenshot** has a caption saying what it establishes. Anything it cannot show is backed by the backend extract next to it.
- **Backend extracts** hold IDs, statuses, counts, sizes, timestamps, and hashes; never message text, tool payloads, tokens, keys, or other content.
- **Detail goes in `<details>` sections:** the clear-cut checks' evidence, action-by-action timestamps, full diagnostics, gate output, and the reruns behind a check.
- **Changed candidate:** a new packet for the new SHA. Repeat the checks the change affects; for evidence carried over, say which candidate it came from and why it still applies.
- **Presentation:** dark theme, system fonts, inline CSS, no network requests. Screenshots show as thumbnails at full resolution; a few lines of inline script may enlarge one on click.

When both verdicts are READY, add them to the agent-agreement section and write the final `evidence-<short SHA>.html` by replacing each image path with a `data:image/png;base64,…` URI, so the file opens anywhere with nothing beside it. Open it once offline to check every image renders. Give the approver its absolute path and, for a change not yet merged, ask for acceptance naming the exact change and head SHA.

A batch of merged changes QA'd together is one candidate, its merged SHA: its runs and packet live in one batch directory, and its acceptance table groups the criteria by change.

## Independent assessment

Run the assessment in a new session, never one that drove the UI, read-only over the QA directory. With Codex:

```bash
QA=~/qa-evidence/<change>
codex exec -m <assessor-model> -c model_reasoning_effort='"high"' -s read-only --skip-git-repo-check \
  -C "$QA" -o "$QA/assessment-<short SHA>-K.md" - < "$QA/assessment-prompt-K.md"
```

`--skip-git-repo-check` is there because the QA directory is not a git repository. When you pass a prompt as an argument instead of `-`, `codex exec` still reads stdin when stdin is not a terminal and appends it, so a background run whose stdin never closes waits with no output; close it with `< /dev/null`. With Claude Code, run `claude -p --model <assessor-model>` from the QA directory with only read tools allowed and the prompt on stdin.

The prompt:

```text
You are assessing the acceptance evidence for [CHANGE] at candidate [SHA]. You did not implement the change or run the QA. The current directory holds the QA runs (run-1, run-2, …) and the draft evidence packet [draft file]. Read-only: do not edit anything.

ACCEPTANCE CRITERIA (set by the approver):
[criteria, with any authorized deferral or criterion verified after merge and its scope decision]

First, from the run directories alone (screenshots, accessibility reads, diagnostics, backend extracts), decide for each criterion below. Only then read the draft packet and compare its claims with your findings.
1. Did the scenario the evidence relies on actually occur on this candidate? (A screenshot taken after pressing Cancel does not prove cancellation if the job had already completed.)
2. Does the evidence establish the claimed result, by a means that can establish it? Visible behaviour needs a screenshot or accessibility read; persistence, cancellation, access, and timing need backend state, ordered events, tests, or measurements.
3. Is every criterion accounted for, with failed, unexercised, and deferred ones stated as such?
4. Do the candidate identity and gate results in the packet name this candidate, and does each claim in the packet match what you found?

Judge only whether the evidence establishes the criteria. Do not add criteria, checks, or scope. A missing platform combination is a gap only where the platforms' code differs.

Output:
VERDICT: READY or NOT READY
CRITERIA: one line per criterion: established, not established, or explicitly not exercised/deferred, naming the decisive evidence
GAPS: for NOT READY, each gap, and whether it needs a rerun of a named check or a correction to the packet
```

The assessor works from the run directories first and reads the packet's claims only afterwards, so the orchestrator's framing cannot set what it looks for.

**Blind to your verdict.** Write your own verdict before the assessment, but add it to the packet only afterwards, so the assessment never sees it. Copy the assessor's verdict into the packet unchanged from its output file.

### Rounds

On NOT READY, correct the packet or rerun the named check in a new run directory, then run the assessment again as round K+1 on the updated draft, in a new session. **Stop after two assessment rounds.** Then settle each remaining finding yourself:

- disclose a gap as not exercised, with the reason; or
- put the question to the approver on the decision sheet.

A check the agents still disagree on goes on the decision sheet marked **not agreed**, with both verdicts and the disagreement stated as the decision asked. A gap that needs something outside the candidate (a prerequisite, an environment, a scope decision) is a blocker reported to the approver, not a reason to keep iterating.

## Handing the UI steps to a driver

By default the orchestrator executes the checks itself, in its own session, with permissions limited to the packet's executor permissions above. Native execution uses the named helper scripts, timestamps, clipboard-diagnostic writes and run-directory reads. Browser execution uses only the scoped browser operations and artifact access; do not require native helpers or a local app pid for a remote site. Keep the agent's permission system in force for every operation.

You can instead hand the UI steps to a separate driver session, which returns an observation record (its report and screenshots) and nothing else. The driver reads the standing rules above, then the packet. For a browser driver, provide the exact tab/session, scoped operations, allowed writes and evidence directory; verify the browser and recording capabilities at Check 0. Do not borrow native sandbox-bypass flags to enable browser access. For a native macOS driver running as a background `codex exec`, [references/macos.md](references/macos.md) has the command, why extra access is needed, and the warning that comes with it. Read that section before choosing the native route.

## Optional: an app diagnostics command

A development-only command in the app (for example a Debug menu item) that copies a plain-text diagnostics record to the clipboard makes checks much easier to bind and correlate. A useful record holds the app version and build, the embedded source SHA, the environment and backend origin (scheme, host, and port only), the IDs of the latest request or job the app observed in the current view, and the app's observations of it oldest first, each labelled by source (local action, request returned, server reported, client rendered) with client-clock times. It never contains message text, titles, credentials, keys, or request and response bodies. The executor saves it to the run directory with `pbpaste > <run directory>/<name>.txt`.

Diagnostics corroborate screenshots and backend facts; they replace neither. Visible text, layout, and anything in a menu still need a screenshot; timing, the terminal outcome, and anything the server did while the app was not watching still need backend facts.

## Lessons behind the rules

Each rule above came from a run that went wrong:

- A driver timestamped just before acting; the server saw the action 33 seconds later. Hence before-and-after timestamps, with the server clock as the reference.
- Screenshots from the computer-use tool were downscaled JPEGs, and an open menu could not be captured. Hence the full-resolution window capture helper.
- The capture helper once took the app's first on-screen window, a tiny auxiliary window, and the run still exited 0. Hence the minimum-size rule in the helper and checking capture dimensions in every report.
- A packet expected a control the app no longer had; the run stopped at the first check. Hence Check 0.
- A driver reported every check as "timing boundary indeterminate" and a later capture overwrote an earlier one. Hence outcomes that describe visible state only, run directories, and no overwrites.
- A cancel check's job completed before the cancel landed, and a relaunch check's job finished while the app was closed; both reached the approver before they were rerun. Hence qualifying conditions, the orchestrator confirming each check before presenting it, long-running scenarios, and backend-triggered captures.
- Two instances of the same app were running and the computer-use tool read the wrong one's menu bar; even with one instance, its tree was stale. Hence one target by pid, and the live accessibility helper.
- Ruling on each check one at a time took too much of the approver's time, and a whole-packet sign-off still spent it on unambiguous checks. Hence one evidence packet, an independent assessment, and a decision sheet that shows only judgement calls and disagreements.
