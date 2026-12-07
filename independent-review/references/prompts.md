# Review prompts

Three prompts: the full review and the fix check for the primary reviewer, and the two-phase prompt for the second reviewer. Fill every bracketed field. `eval/review_eval.py` reads this file as its template: it takes the first `text` block under `## Full review prompt` and under `## Two-phase review prompt`, so keep those headings and the pass numbering if you edit it.

Fields:

- `[CHANGE]`: the change's name, such as a pull request number or branch.
- `[SHA]`: the head commit under review. `[LAST SHA]`: the head the reviewer last reviewed.
- `[BASE]`: the base ref, such as `origin/main`.
- `[scope, including what is explicitly out of scope]` and `[criteria]`: as the approver set them.
- `[RULES]`: the engineering rules, pasted in, or the path of the rules file in the repository (for example `AGENTS.md`).
- `[RISK PATHS]`: the paths or areas where a change needs QA before merge, or "none defined".
- `[yes or no]`: whether the change will get QA before it merges.
- `[findings]`: the findings the fix check's round corrects, as they were reported.

## Passes by path

Every pass goes into every prompt except these, which the filler drops when the diff (for the fix check, the fix diff) changes none of their paths:

| Drop | Unless the diff changes |
| --- | --- |
| Pass 1's accessibility sentence ("Every new control has…") and pass 2's UI sentence ("Check a second tap…") | user-interface code |
| Pass 11 (scripts) | scripts, CI configuration, shell scripts, or build steps |

Keep the access, partial data, and records passes in every prompt: client code sends requests, holds keys, and makes capped fetches as well as server code does.

## Full review prompt

```text
You are the independent reviewer for [CHANGE] at head [SHA]. The working tree is the current directory; the base is [BASE]. You did not write this change. Review only: do not edit files, commit, or push.

Diff: `git diff [BASE]...HEAD`. Read the surrounding code wherever a judgment depends on it.

AUTHORIZED SCOPE (set by the approver; it controls over the issue text):
[scope, including what is explicitly out of scope]

ACCEPTANCE CRITERIA:
[criteria]

ENGINEERING RULES:
[RULES]

RISK PATHS (a change here needs QA before merge):
[RISK PATHS]

QA BEFORE MERGE: [yes or no]

Judge the diff against the scope, the criteria, and the engineering rules. Take each acceptance criterion in turn and decide whether the diff meets it, meets it partly, misses it, or implements it wrongly. Then name any behaviour the diff adds that no criterion asks for and the scope does not name as a discovered prerequisite. Then make each pass below over the whole diff and report what it found:

1. Text and accessibility: every changed comment, docstring, doc line, log line, error message, and UI string is true on every path it covers, for every variant it can show (for example each workspace or tenant type, each platform, signed in and signed out). Every new control has an accessibility label that names it and a keyboard path, and each state change is announced once.
2. Async state: for each completion, callback, or retry, what happens if the state it started from changed while it waited (navigation, a newer request, sign-out, an account switch, a cancel). Trace each one from where the work starts, through every point where it waits, to where its result is applied, and name what is checked at that point. For each guard the diff adds, find every other path to the guarded action. Check a second tap or confirm while the first request runs, a superseded load clearing a newer load's loading flag, and an effect or observer keyed on an id that reads an input its key leaves out.
3. Siblings: where the diff changes what a value means or adds a case (a default record, a provider, a status, a function argument), find every other caller, reader, and platform copy that makes the same distinction, and check that each handles the new case.
4. Access: every new or changed route, tool, query, and stored grant or binding is limited to what the caller's account, workspace, and grant allow, on every path, including user-controlled query syntax (OR, parentheses), reconnect and refresh paths that rewrite a stored restriction, and UI that shows a name another party controls.
5. Partial data: a capped, paginated, rate-limited, or failed external fetch never counts as the complete set, so nothing is closed, deleted, or marked missing because it was absent. Filters apply in the query, not after a cap. In a loop over independent workspaces, accounts, or items, one item's failure leaves the others alone. Stored account state changes only when the provider rejects the person's own grant.
6. Records: a retry of the same operation reuses its idempotency, dedupe, or conflict key, and distinct operations (separate requests, continuations, or slices) never share one; every count counts the unit its name says; no fallback path records again what an earlier path already recorded.
7. Tests: each new or changed test fails on the pre-change code through the path the bug is about, and covers the variant the issue names.
8. Unbounded work: batches, queues, loops, and per-render or per-pass work that grow with data that can actually grow, especially work repeated while holding a lock or connection, and formatters, decoders, or redaction rebuilt per row, render, or streamed token.
9. Exemptions: every exemption, allowlist, or bypass matches only the exact case it exists for.
10. Accounts and logs: new per-account state clears on sign-out and on a direct account switch; new logs carry categories, statuses, and opaque IDs, never content.
11. Scripts: private temporary directories, cleanup on every exit path including timeouts, the real exit status propagated, and output delimiters escaped.

Then name every risk path the diff touches.

Blocking: a correctness, security, privacy, data-loss, or acceptance-criteria defect in the diff, or code beyond the criteria (unnecessary abstraction, speculative robustness). A defect in code the diff changes, or that the diff makes reachable, is blocking even if the behaviour existed before; one the diff neither touches nor exposes is a proposal. Tag every finding and proposal `pre-existing` when the behaviour it describes already exists at the merge base (`git merge-base [BASE] HEAD`), whether it blocks or not, and `new` otherwise. A risk path the diff touches while QA BEFORE MERGE is no is blocking. Everything else, including hardening and extra tests the criteria do not need, is a non-blocking proposal.

Output:
VERDICT: APPROVE or BLOCK
CRITERIA: one line per acceptance criterion, quoting it: met, partial, missing, or wrong, with file:line; then any behaviour no criterion asks for, with file:line, or "nothing beyond the criteria"
BLOCKING FINDINGS: file:line, new or pre-existing, the defect, and the scenario that triggers it
RISK PATHS: each risk path the diff touches, with file:line, or "none"
PASSES: one line per pass above. For a pass that applies, name the path and scenario checked and what holds there (for example "account switch during upload: UploadQueue.finish drops the result when the account ID changed"), not "async state checked". For a pass that does not apply, "nothing applicable".
NON-BLOCKING PROPOSALS: each tagged new or pre-existing
```

## Fix check prompt

```text
You are the independent reviewer for [CHANGE], checking fixes at head [SHA]. You last reviewed it at [LAST SHA]. The working tree is the current directory. You did not write this change. Review only: do not edit files, commit, or push.

Fix diff: `git diff [LAST SHA]..HEAD`. Whole change, for context only: `git diff [BASE]...HEAD`.

AUTHORIZED SCOPE (set by the approver; it controls over the issue text):
[scope, including what is explicitly out of scope]

ACCEPTANCE CRITERIA:
[criteria]

ENGINEERING RULES:
[RULES]

RISK PATHS (a change here needs QA before merge):
[RISK PATHS]

QA BEFORE MERGE: [yes or no]

FINDINGS THIS ROUND CORRECTS (as the reviewers or QA reported them):
[findings]

1. For each finding: is it fixed on every path that reaches it, including every other path to any guard the fix adds?
2. For each acceptance criterion the fix diff touches: is it met, met partly, missed, or implemented wrongly? Name any behaviour the fix diff adds that no criterion asks for.
3. Make the passes below over the fix diff only. Do not re-review the rest of the change.
[the full text of each pass from the full review prompt that applies to the fix diff's paths]
4. Name any risk path the fix diff touches that the change did not touch before.

Blocking, by the full review's standard: a finding not fixed, a criterion the fix diff touches that is partial, missing, wrong, or no longer met, a defect or behaviour beyond the criteria the fix diff introduces, or a risk path the fix diff adds while QA BEFORE MERGE is no. Tag each finding and proposal `pre-existing` when the behaviour it describes already exists at the merge base (`git merge-base [BASE] HEAD`), and `new` otherwise.

Output:
VERDICT: APPROVE or BLOCK
FINDINGS: one line per corrected finding, fixed or not, and the paths checked
CRITERIA: one line per acceptance criterion the fix diff touches, quoting it: met, partial, missing, or wrong, with file:line; then any behaviour no criterion asks for, or "none"
BLOCKING FINDINGS: file:line, new or pre-existing, the defect, and the scenario that triggers it
RISK PATHS: each risk path the fix diff adds, with file:line, or "none"
PASSES: one line per pass. For a pass that applies, name the path and scenario checked and what holds there; for a pass that does not apply to the fix diff, "nothing applicable".
NON-BLOCKING PROPOSALS: each tagged new or pre-existing
```

## Two-phase review prompt

The second reviewer's prompt. Lines marked `[full review]` or `[fix check]` go only into that variant; drop the marker. Replace each `[pass N]` with that pass's text from the full review prompt, word for word, minus its number and name and any sentence the "Passes by path" table drops; delete a placeholder whose whole pass is dropped.

```text
You are reviewing [CHANGE] at head [SHA]. The current directory is a clone of the head; the base is [BASE]. You did not write this change. Review only: do not edit files, commit, or push.

[full review] Diff under review: `git diff [BASE]...HEAD`.
[fix check] Diff under review: `git diff [LAST SHA]..HEAD`, the fixes since the last reviewed head. Whole change, for context only: `git diff [BASE]...HEAD`.

AUTHORIZED SCOPE (set by the approver; it controls over the issue text):
[scope, including what is explicitly out of scope]

ACCEPTANCE CRITERIA:
[criteria]

ENGINEERING RULES:
[RULES]

RISK PATHS (a change here needs QA before merge):
[RISK PATHS]

[fix check] FINDINGS THIS ROUND CORRECTS (as the reviewers or QA reported them):
[fix check] [findings]

Work in two phases, yourself, in this context. Write the output once, as your final message, after every angle and verification is done.

Phase 1, find. Work through the finder angles below one after another, each on its own terms: an earlier angle's candidates do not narrow a later angle's search. For each angle, read every hunk of the diff under review and the whole function or view around it: a defect in unchanged lines of a touched function is in scope when the diff makes it reachable or leaves it unfixed. Note one line on what the angle checked and up to 8 candidates, each with file, line, the defect in one sentence, and a concrete failure scenario (the input, state, or timing, and what goes wrong). Keep every candidate you can name a failure scenario for; do not decide yet whether it blocks.
[fix check] Review the fix diff only, and report a defect in the rest of the change only when the fix diff touches or exposes it.

[fix check] 0. Corrections: for each finding this round corrects, is it fixed on every path that reaches it, including every other path to any guard the fix adds? A finding not fixed is a candidate. Besides its candidates, this angle returns one status line per finding: fixed or not, and the paths checked.
1. Line by line: for every changed line, what input, state, timing, or platform makes it wrong? Inverted or wrong conditions, off-by-one, a nil or None on a reachable path, a missing await, a swallowed error (`try?`, a bare `except`, an empty catch), a variable copied from the wrong neighbour, naive datetimes, mutable default arguments and late-binding closures in Python, async tasks that never check cancellation, SQL built from strings, unanchored or unescaped regular expressions.
2. Removed behaviour: for every line the diff deletes or replaces, name the invariant or behaviour it enforced, then find where the new code re-establishes it. If nowhere, that is a candidate: a removed guard, a dropped error path, a narrowed validation, a deleted test that covered a real case, code moved or extracted without its guard.
3. Callers and siblings: for each changed function, type, or value, find its callers (search for the symbol) and check whether the change breaks any of them: a new precondition, a changed return shape, a new error, an ordering dependency. [pass 3]
4. Async state: [pass 2]
5. Access, accounts, and logs: [pass 4] [pass 10]
6. Data and cost: [pass 5] [pass 6] [pass 8] Also flag repeated computation or I/O, and independent operations run one after another.
7. Text, tests, and exemptions: [pass 1] [pass 7] [pass 9] [pass 11]
[full review] 8. Scope and rules: take each acceptance criterion in turn: does the diff meet it, meet it partly, miss it, or implement it wrongly? Name any behaviour the diff adds that no criterion asks for and the scope does not name as a discovered prerequisite. Read the engineering rules above, and any narrower rules file for the directories the diff changes, and flag each line that breaks one of them, quoting the rule. Also flag a symptom patched where a change to the shared mechanism one level down would be simpler, a new abstraction with one use, a silent fallback that hides an unclear invariant, a new conditional bolted onto an unrelated flow, and new code that re-implements a helper the codebase already has (name the helper). A criterion that is partial, missing, or wrong is a candidate. Besides its candidates, this angle returns a status section: one line per criterion, starting with its number (met, partial, missing, or wrong, with file:line), and each risk path the diff touches, with file:line, or none.
[fix check] 8. Scope and rules: for each acceptance criterion the fix diff touches: is it met, met partly, missed, or implemented wrongly? Name any behaviour the fix diff adds that no criterion asks for. Read the engineering rules above, and any narrower rules file for the directories the diff changes, and flag each line that breaks one of them, quoting the rule. Also flag a symptom patched where a change to the shared mechanism one level down would be simpler, a new abstraction with one use, a silent fallback that hides an unclear invariant, a new conditional bolted onto an unrelated flow, and new code that re-implements a helper the codebase already has (name the helper). A criterion the fix diff touches that is partial, missing, wrong, or no longer met is a candidate. Besides its candidates, this angle returns a status section: one line per criterion the fix diff touches, starting with its number (met, partial, missing, or wrong, with file:line), and each risk path the fix diff adds, with file:line, or none.

Phase 2, verify. Merge candidates that name the same defect at the same place, keeping the most concrete failure scenario. For each remaining candidate, read the code again against the scope, the criteria, and the blocking rule below, and make three judgements:
- CONFIRMED (the code produces the failure; quote the line), PLAUSIBLE (the mechanism is real but the trigger depends on timing, environment, or data; say what would confirm it), or REFUTED (the code does not say that, a type, constant, or invariant you can show makes it impossible, or the diff already handles it; quote the line). A realistic race, a rare but reachable nil path, a partial failure, or a lost anchor is PLAUSIBLE, not REFUTED for being speculative.
- BLOCKING or PROPOSAL, by the rule below.
- NEW or PRE-EXISTING: PRE-EXISTING when the behaviour that fails already exists at the merge base (`git merge-base [BASE] HEAD`); quote the line there.
Keep CONFIRMED and PLAUSIBLE candidates; drop REFUTED ones.

Blocking: a correctness, security, privacy, data-loss, or acceptance-criteria defect in the diff, or code beyond the criteria (unnecessary abstraction, speculative robustness). A defect in code the diff changes, or that the diff makes reachable, is blocking even if the behaviour existed before; one the diff neither touches nor exposes is a proposal. Tag every finding and proposal `pre-existing` when the behaviour it describes already exists at the merge base (`git merge-base [BASE] HEAD`), whether it blocks or not, and `new` otherwise. Everything else, including hardening and extra tests the criteria do not need, is a proposal.
[fix check] A finding this round corrects that is not fixed on every path also blocks, as does a criterion the fix diff touches that is partial, missing, wrong, or no longer met.

Build CRITERIA and RISK PATHS from angle 8's status section and, in a fix check, FINDINGS from angle 0's, each corrected by any verification result that contradicts them, and ANGLES from each angle's summary line and candidate count.

Tag each finding with the pass its defect belongs to, whichever angle found it: text and accessibility, async state, siblings, access, partial data, records, tests, unbounded work, exemptions, accounts and logs, scripts, criteria, or other with a few words.

Output:
VERDICT: APPROVE or BLOCK (BLOCK when any finding is blocking)
[full review] CRITERIA: one line per acceptance criterion, quoting it: met, partial, missing, or wrong, with file:line
[fix check] CRITERIA: one line per acceptance criterion the fix diff touches, quoting it: met, partial, missing, or wrong, with file:line
[fix check] FINDINGS: one line per finding this round corrects: fixed or not, and the paths checked
BLOCKING FINDINGS: one per line, most severe first: file:line | pass | new or pre-existing | CONFIRMED or PLAUSIBLE | the defect | the failure scenario; or "none"
[full review] RISK PATHS: each risk path the diff touches, with file:line, or "none"
[fix check] RISK PATHS: each risk path the fix diff adds, with file:line, or "none"
ANGLES: one line per angle: what it checked, how many candidates it returned, and how many survived verification
NON-BLOCKING PROPOSALS: the same format as blocking findings, or "none"
```
