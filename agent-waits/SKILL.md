---
name: agent-waits
description: Rules for an agent that waits on CI, a review, a sub-agent, a test run, or a deploy - every wait has a known end and a tracked wake source, each pending wake is named before a turn ends, and every waiter ends on one terminal line. Includes a GitHub pull request waiter (scripts/wait_pr.py, needs only the gh CLI). Use when an agent starts work it will have to wait for, when a turn is about to end with something still running, or when writing a script that waits on a gate.
---

# Agent waits

A delivery run stalls most often not on a failure but on a wait nobody is watching: a job that finished silently, or a turn that ended on "waiting" with nothing set to wake it. These rules close that gap.

## The rules

1. **Every wait has a known end and a tracked wake source.** Start work you will wait on as something your agent harness tracks and wakes you from when it ends: a sub-agent, a background command, or a monitor. Know when it ends at the latest: its own timeout, or the harness's limit on it.
2. **Never background with the shell.** A job started with `&`, `nohup`, or `( … ) &` runs outside the harness. It finishes silently, nothing wakes you, and the run stalls behind it.
3. **A gate longer than one waiter's limit is a re-check you schedule**, not one long waiter: start a new waiter when the first ends without a terminal result.
4. **Name the wake before the turn ends.** A turn that ends while something is still pending lists each pending item with its wake source, and schedules a one-shot fallback wake-up 20 to 30 minutes out, in case a wake source fails. A turn with nothing in flight to wake it ends with a report or a question, never on "waiting".
5. **Every waiter ends on exactly one terminal line**, and you act on that line. A waiter prints progress while it waits and one final line that says what happened and what has to happen next.
6. **A gate with no ready-made waiter gets one that lists its terminal states before it runs.** Write the states down first, and make the waiter recognize each:
   - **done**: success, and failure with its reason;
   - **already done**: the gate finished before you started waiting, so there is nothing new to see;
   - **skipped**: the gate will never run for this input (a filtered CI job, a deploy superseded by a newer one);
   - **no output yet**: nothing has started, which is not the same as running;
   - **moved on**: the thing you were waiting for was replaced (a new head, a newer build);
   - **timeout**: the waiter's own limit, printing what was still pending.
   Bind the waiter to one identity (a commit SHA, a run ID) when it starts, so a result for something newer is never read as the result you were waiting for.
7. **Close stdin for agents that read it.** `codex exec` reads its prompt from stdin with `-`, as in `codex exec … - < prompt.md`. With a prompt argument instead, it still reads stdin when stdin is not a terminal and appends it to the prompt, so a background run whose stdin never closes waits forever with no output. Redirect the prompt into stdin, or add `< /dev/null`.

## In Claude Code

From the Claude Code tools reference:

- **Background commands:** the Bash tool's `run_in_background: true` starts a command as a background task, and Claude is told when it ends. In a local interactive session (terminal, desktop app, IDE extension) background commands have no time limit. In an unattended session (a `-p` run, an Agent SDK application, CI, a cloud session) each gets 30 minutes, or the `timeout` passed with it, up to 2 hours; in a `-p` run given a text prompt the default is 10 minutes. A command that reaches its limit is stopped and Claude is told why.
- **Foreground commands** time out after 2 minutes by default (up to 10). One that reaches its timeout is moved to the background instead of stopped, unless it starts with `sleep`.
- **Monitor** runs a command in the background and feeds each output line back as it arrives. Each watch has a deadline: 5 minutes by default, 30 at most, and 10 at most in a `-p` run given a single prompt.
- **Sub-agents** run in the background by default, and Claude is told when each finishes.
- **CronCreate** schedules a one-shot or recurring prompt within the current session: use it for the fallback wake-up in rule 4.

For a waiter script, use a background command with a `timeout` that covers the script's own timeout plus one slow last poll.

In other agents, use the equivalent the harness tracks. If it has none, run the waiter in the foreground with a timeout and re-check rather than backgrounding it with the shell.

## Waiting on a GitHub pull request

`scripts/wait_pr.py` waits on one pull request using only the GitHub CLI (`gh`, signed in with read access). It is read-only.

```bash
python3 scripts/wait_pr.py <PR> [-R OWNER/REPO] [--timeout-minutes 25] [--interval-seconds 60] [--no-required-checks]
```

In Claude Code, run it as a background command with a `timeout` of 45 minutes (2700000 ms): 25 minutes of polling plus a slow last poll.

It binds to the head SHA it sees on the first poll, prints `waiting <PR> <sha9> <pending codes> [needs=<codes>]` when that changes (and at least every 10 minutes), and ends with exactly one terminal line:

| Line | Meaning | Exit |
| --- | --- | --- |
| `READY <sha>` | open, not a draft, mergeable, and every required check passed or was skipped | 0 |
| `MERGED <sha>` | merged | 0 |
| `CLOSED` | closed without merging | 1 |
| `HEAD_MOVED <old> <new>` | the head changed since the first poll: start a new wait for the new head | 1 |
| `BLOCKED <codes>` | waiting will not help: `failed_checks:<names>`, `conflicts`, `draft` | 1 |
| `TIMEOUT <codes>` | still pending at the time limit; the codes say on what | 1 |

What READY does not cover: review requirements, rulesets beyond required checks, and merge queues, which `gh` does not report reliably to every reader, so GitHub can still refuse a merge the waiter calls READY. GitHub reports a required check only once it has started on the head, so a required workflow that starts late is invisible until then. When no required check is reported at all, the waiter keeps waiting (`no_required_checks`), because that also happens while checks register after a push and while a workflow waits for approval; on a repository that requires no checks, pass `--no-required-checks`. The script's docstring lists every code.
