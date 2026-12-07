---
name: independent-review
description: Run a blind, independent code review of a change by separate reviewer models before it merges, with at most two rounds (a third only for a blocking defect on a risk path) and a fix check for corrections. Use when a change (pull request, branch, or commit range) is ready for review, when the fixes for earlier review findings need checking, or when you change the review prompts or a reviewer model and want to score that change against past defects.
---

# Independent review

A change gets reviewed by reviewers that did not write it and do not see what its author thinks of it. You, the orchestrator (the agent or person driving the change), fill a prompt, launch each reviewer as its own process, and settle what comes back. You never review the change in your own context and call that the independent review.

Two reviewers, run one after the other:

1. **Primary reviewer:** the pass-based prompt (full review, then fix checks).
2. **Second reviewer:** the two-phase prompt (find, then verify), ideally on a different model from the primary, so the two do not share blind spots.

The prompts are in [references/prompts.md](references/prompts.md). A starting set of engineering rules for their `[RULES]` field is in [references/engineering-defaults.md](references/engineering-defaults.md), the same file the agent-engineering-rules skill ships; point the prompt at your own rules file instead when you have one.

## The blind rule

The full review prompt carries the scope, the acceptance criteria, the engineering rules, and the diff (as a `git diff` command over the working tree). The fix check adds only the findings it corrects. Neither prompt carries:

- the author's test results, QA results, or CI status;
- the author's summary of what the change does or why it is correct;
- an earlier reviewer's verdict, apart from the findings a fix check corrects.

A reviewer told "tests pass and this fixes the race" tends to confirm it. A reviewer given only the criteria and the code forms its own view.

## Steps

1. **Fill the prompt fresh.** Fill each round's prompt from the current `references/prompts.md`, never from an earlier round's saved prompt or a helper that embeds a copy, and record the prompts file's version (commit or sha256) beside the SHA it reviewed. Fill:
   - the scope as the approver set it, including what is explicitly out of scope; it controls over the issue text;
   - the acceptance criteria, one per line;
   - the engineering rules, pasted in or named by their path in the repository;
   - your project's risk paths (the areas where a change needs QA before merge, such as auth, payments, migrations, encryption, deploy config), or "none defined";
   - whether the change gets QA before merge.
2. **Drop passes by path.** Use the "Passes by path" table in `prompts.md`: drop the UI sentences when the diff touches no user-interface code, and pass 11 when it touches no scripts, CI configuration, or build steps. Keep every other pass.
3. **Keep prompts and outputs outside the repository**, one directory per change (for example `~/code-reviews/<change>/`), so the reviewer never reads them as part of the diff and they never get committed.
4. **Run the primary reviewer** on the head (see "Running a reviewer").
5. **Run the second reviewer** after the primary reviewer, so a correction round reaches the second reviewer with the new code already reviewed.
6. **Check the output ran.** A reviewer that exits non-zero, runs past its time limit, or writes no `VERDICT:` line has not reviewed anything. Rerun it; do not count it as an approval.
7. **Settle the findings** (see "Settling findings"), correct, and run the next round within the caps.

## Round caps

Each reviewer runs at most two rounds per change:

- **Round 1:** the full review of the first candidate.
- **Round 2:** the fix check of the head that corrects round 1's findings. When the correction rewrites a reviewed surface instead of fixing a finding, round 2 is a full review instead.
- **Round 3, only when** round 2 finds a blocking defect in a file on a risk path: the fix check of the head that corrects those findings.

A fix check confirms that each finding is fixed and reviews only what changed since the last reviewed head.

The orchestrator settles the last round's findings without another review round:

- it corrects an in-scope defect that has a clear correction;
- it records a finding that is not a defect, with the reason;
- it files an out-of-scope finding worth fixing or investigating as an issue.

These go to the approver instead: a blocking finding from a third round, and a finding that would change what an acceptance criterion means or that cannot be settled without a scope decision. A correction made after the last round, including a correction for a QA failure, gets no further review round unless the approver asks for one.

The caps exist because review rounds have diminishing returns and each one invites scope creep: a third round of "while you're here" findings is how small changes become large ones.

## Blocking and non-blocking

**Blocking:**

- a correctness, security, privacy, data-loss, or acceptance-criteria defect in the diff;
- code beyond the criteria: an unnecessary abstraction, speculative robustness, behaviour no criterion asks for and the scope does not name as a discovered prerequisite. Over-engineering blocks;
- a defect in code the diff changes or makes reachable, even if the behaviour existed before;
- a risk path the diff touches while the change is not getting QA before merge.

**Non-blocking proposal:** everything else, including hardening, extra tests the criteria do not need, and a defect in code the diff neither touches nor exposes. Record proposals; file the ones worth fixing or investigating as separate issues. A review does not set scope.

**Tagging:** every finding and proposal is tagged `pre-existing` when the behaviour it describes already exists at the merge base (`git merge-base <base> HEAD`), whether it blocks or not, and `new` otherwise. A pre-existing defect the diff touches still blocks; the tag tells the approver it is not a regression.

## The 11 passes

The full review makes every pass over the whole diff; the fix check makes the applicable passes over the fix diff only. Their full wording is in `prompts.md`. In short:

1. **Text and accessibility:** every changed comment, log line, error message, and UI string is true on every path and variant (each platform, each workspace or tenant type); new controls have an accessibility label and a keyboard path.
2. **Async state:** every completion, callback, and retry is traced from start to where its result is applied, asking what happens if the state it started from changed while it waited.
3. **Siblings:** a value that changes meaning or gains a case is handled by every other caller, reader, and platform copy.
4. **Access:** every route, tool, query, and stored grant is limited to what the caller may reach, on every path, including reconnect and refresh.
5. **Partial data:** a capped, paginated, or failed fetch never counts as the complete set.
6. **Records:** retries reuse their idempotency key, distinct operations never share one, counts count what their name says.
7. **Tests:** each new test fails on the pre-change code through the path the bug is about.
8. **Unbounded work:** work that grows with data that can actually grow.
9. **Exemptions:** every allowlist or bypass matches only its exact case.
10. **Accounts and logs:** per-account state clears on sign-out and account switch; logs carry no content.
11. **Scripts:** private temp directories, cleanup on every exit path, real exit status, escaped delimiters.

The output format asks for one line per pass naming the path and scenario checked and what holds there, not "async state checked". That line is how you tell a pass that was made from one that was skipped.

## Running a reviewer

Run each reviewer non-interactively, read-only, in its own checkout of the head, with the prompt on stdin.

**Pin the model and effort.** Choose a reviewer model and pass it explicitly on every run. When you rely on the tool's default, an update to that default silently changes your review, and you lose the ability to compare one change's review with another's or to score the change with the eval harness.

### Codex as a reviewer

```bash
codex exec -m <review-model> -c model_reasoning_effort='"high"' -s read-only \
  -C <checkout of the head> -o <reviews>/<change>/round-1.md - < <reviews>/<change>/prompt-1.md
```

- `-s read-only` is the sandbox for the model's shell commands; it is also `codex exec`'s default.
- `-` reads the prompt from stdin; `-o` writes the final message to a file.
- **Close stdin.** When you pass the prompt as an argument instead, `codex exec` still reads stdin when stdin is not a terminal and appends it to the prompt. A background run whose stdin never closes then waits forever with no output. Redirect the prompt file into stdin as above, or add `< /dev/null`.

### Claude Code as a reviewer

```bash
claude -p --model <review-model> --effort high \
  --setting-sources "" --permission-mode dontAsk \
  --tools Read,Grep,Glob,Bash \
  --allowedTools "Read Grep Glob Bash(git diff:*) Bash(git show:*) Bash(git log:*) Bash(git merge-base:*) Bash(git ls-files:*) Bash(grep:*) Bash(rg:*) Bash(sed -n:*) Bash(head:*) Bash(tail:*) Bash(wc:*) Bash(ls:*) Bash(cat:*)" \
  --settings '{"sandbox":{"enabled":true,"allowUnsandboxedCommands":false,"failIfUnavailable":true}}' \
  < prompt.md > output.md
```

- `--tools` makes those four tools the only ones available, so the review is one pass with no sub-agents. Leaving a tool out of `--allowedTools` alone does not remove it.
- `--permission-mode dontAsk` denies anything not on the allowed list instead of prompting, since nobody is there to answer.
- `--setting-sources ""` loads no settings files, so the change's own `.claude` settings and hooks never apply. Without it, a change under review could add a hook that runs when the reviewer starts.
- The sandbox settings keep shell commands from writing outside the checkout and the temp directory, and refuse to start when the sandbox is unavailable.
- Put a time limit on the run (for example 20 minutes for a full review, 10 for a fix check) and treat a run that hits it as a failed review.

### Isolating the checkout

Run each reviewer in a throwaway standalone clone of the head, removed on exit:

```bash
clone=$(mktemp -d)
trap 'rm -rf "$clone"' EXIT
git clone -q --shared --no-checkout "$(git rev-parse --show-toplevel)" "$clone"
git -C "$clone" update-ref refs/remotes/origin/main "$(git rev-parse origin/main)"
git -C "$clone" checkout -q --detach <head SHA>
```

Use a standalone clone, not a linked worktree: a sandbox that allows writes inside a linked worktree also lets the reviewer write to the main repository's `.git`, which the worktree shares.

## Recording a round

Record each round where your team tracks the change (for example one comment on the pull request per round): the reviewer, the reviewed SHA, the prompts file's version, the verdict, and how each finding was settled. The round count comes from that record.

## Scoring a change to the prompts or reviewers

A change to `prompts.md`, to how a reviewer is run, or to a reviewer model is scored with the eval harness in this repository's `eval/` directory, against the same cases run on the unchanged version, and the two results go on the change. The harness runs each reviewer on past heads with known defects (did it find the defect at its file and line?) and on clean heads (did it block anything?), and reports recall and false positives. The repository README's "Eval harness" section describes how to run it.
