#!/usr/bin/env python3
"""Wait for a GitHub pull request to become ready, merged, closed, or blocked.

Usage:
    python3 wait_pr.py <PR> [-R OWNER/REPO] [--timeout-minutes 25]
        [--interval-seconds 60] [--no-required-checks]

Each poll runs `gh pr view` and `gh pr checks --required`, then `gh pr view`
again, and needs only the GitHub CLI, signed in with read access. It binds to
the head SHA seen on the first poll, prints
`waiting <PR> <sha9> <pending codes> [needs=<codes>]` when that changes (and at
least every 10 minutes), and ends with exactly one terminal line:

    READY <sha>                      ready, as defined below                exit 0
    MERGED <sha>                     the PR is merged                       exit 0
    CLOSED                           the PR was closed unmerged             exit 1
    HEAD_MOVED <old> <new>           the head changed since the first poll  exit 1
    BLOCKED <code,code>              not ready and waiting will not help    exit 1
    TIMEOUT <codes> [needs=<codes>]  still pending after --timeout-minutes  exit 1

READY means: the PR is open and not a draft, GitHub reports it MERGEABLE (no
conflicts), and every required check on the head has passed or was skipped
(GitHub counts a skipped required check as passing). It does not look at
review requirements, rulesets beyond required checks, or merge queues, which
`gh` does not report reliably to every reader: GitHub can still refuse a merge
the waiter calls READY.

A failed or cancelled required check ends the wait at once as
`BLOCKED failed_checks:<name>`. A draft (`draft`) or a merge conflict
(`conflicts`) is shown as `needs=` while checks are still pending and ends the
wait as BLOCKED once nothing is pending.

These keep it waiting: a required check still running (`pending_checks`),
mergeability GitHub has not computed yet (`mergeable_unknown`), a `gh` call
that failed or ran past its time limit (`lookup_error`), the PR changing while
its checks were read (`pr_changed`), and no required check
reported on the head (`no_required_checks`). The last happens while checks
register after a push, while a workflow waits for approval, and on a repository
that requires no checks; for such a repository pass --no-required-checks, which
treats "no required check reported" as all required checks passed. If a pending
state never clears, the wait ends at TIMEOUT, which prints it.

GitHub reports a required check only once it has started on the head, so a
required workflow that starts late is invisible until then, and the waiter can
print READY before it appears.

Read-only: it never changes the PR.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from dataclasses import dataclass
from typing import Any

PROGRESS_EVERY_SECONDS = 600
COMMAND_TIMEOUT_SECONDS = 120
PASSED = {"pass", "skipping"}
FAILED = {"fail", "cancel"}
NO_CHECKS = re.compile(r"no (?:required )?checks reported")
PR_FIELDS = "state,headRefOid,isDraft,mergeable"


@dataclass(frozen=True)
class Verdict:
    """One poll's result: a terminal line, or the codes still pending."""

    terminal: str | None = None
    exit_code: int = 1
    pending: tuple[str, ...] = ()
    needs: tuple[str, ...] = ()


def classify(
    pr: dict[str, Any] | None,
    checks: list[dict[str, Any]] | None,
    after: dict[str, Any] | None,
    bound_sha: str | None,
    none_required_ok: bool,
) -> Verdict:
    """Turn one poll's `gh` data into a verdict. `pr` and `after` are the PR
    before and after the checks lookup; `checks` is the required checks, [] when
    gh reported none, None when the lookup failed."""

    if pr is None:
        return Verdict(pending=("lookup_error",))
    head = str(pr.get("headRefOid") or "")
    if pr.get("state") == "CLOSED":
        return Verdict(terminal="CLOSED")
    if bound_sha and head != bound_sha:
        return Verdict(terminal=f"HEAD_MOVED {bound_sha} {head}")
    if pr.get("state") == "MERGED":
        return Verdict(terminal=f"MERGED {head}", exit_code=0)
    if checks is None or after is None:
        return Verdict(pending=("lookup_error",))
    if after.get("state") != "OPEN" or after.get("headRefOid") != head:
        # The PR changed while its checks were read, so they may describe
        # another head; the next poll sees the new state.
        return Verdict(pending=("pr_changed",))

    failed = [c.get("name") for c in checks if c.get("bucket") in FAILED]
    if failed:
        return Verdict(terminal=f"BLOCKED failed_checks:{','.join(map(str, failed))}")

    pending: list[str] = []
    if any(c.get("bucket") not in PASSED for c in checks):
        pending.append("pending_checks")
    if not checks and not none_required_ok:
        pending.append("no_required_checks")
    needs: list[str] = []
    mergeable = pr.get("mergeable")
    if mergeable == "CONFLICTING":
        needs.append("conflicts")
    elif mergeable != "MERGEABLE":
        pending.append("mergeable_unknown")
    if pr.get("isDraft"):
        needs.append("draft")

    if needs and not pending:
        return Verdict(terminal=f"BLOCKED {','.join(needs)}")
    if not pending and not needs:
        return Verdict(terminal=f"READY {head}", exit_code=0)
    return Verdict(pending=tuple(pending), needs=tuple(needs))


def _run(command: list[str]) -> subprocess.CompletedProcess[str] | None:
    """The finished command, or None when it ran past its time limit."""

    try:
        return subprocess.run(
            command,
            text=True,
            capture_output=True,
            stdin=subprocess.DEVNULL,
            timeout=COMMAND_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        return None


def view(pr: str, repo: list[str]) -> dict[str, Any] | None:
    proc = _run(["gh", "pr", "view", pr, *repo, "--json", PR_FIELDS])
    if proc is None or proc.returncode != 0:
        return None
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def required_checks(pr: str, repo: list[str]) -> list[dict[str, Any]] | None:
    """The required checks on the PR's head; [] when gh reports none."""

    proc = _run(
        ["gh", "pr", "checks", pr, *repo, "--required", "--json", "name,bucket"]
    )
    if proc is None:
        return None
    # gh exits 1 when a check failed and 8 while checks are pending, and still
    # prints the JSON, so the output decides.
    if proc.stdout.strip():
        try:
            data = json.loads(proc.stdout)
        except json.JSONDecodeError:
            return None
        return data if isinstance(data, list) else None
    return [] if NO_CHECKS.search(proc.stderr) else None


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__.split("\n")[0],
        epilog="Terminal lines and what keeps it waiting: see the module docstring "
        "at the top of this file.",
    )
    parser.add_argument("pr", help="pull request number, URL, or branch")
    parser.add_argument("-R", "--repo", help="OWNER/REPO (default: the current repository)")
    parser.add_argument("--timeout-minutes", type=float, default=25)
    parser.add_argument("--interval-seconds", type=float, default=60)
    parser.add_argument(
        "--no-required-checks",
        action="store_true",
        help="the repository requires no checks: treat 'no required check "
        "reported' as all required checks passed",
    )
    args = parser.parse_args()
    repo = ["--repo", args.repo] if args.repo else []

    deadline = time.monotonic() + args.timeout_minutes * 60
    bound_sha: str | None = None
    last_state: tuple[tuple[str, ...], tuple[str, ...]] | None = None
    last_progress = 0.0
    while True:
        pr = view(args.pr, repo)
        checks = after = None
        if pr is not None and pr.get("state") == "OPEN":
            checks = required_checks(args.pr, repo)
            after = view(args.pr, repo)
        if bound_sha is None and pr is not None:
            bound_sha = str(pr.get("headRefOid") or "") or None
        verdict = classify(pr, checks, after, bound_sha, args.no_required_checks)
        if verdict.terminal:
            print(verdict.terminal, flush=True)
            return verdict.exit_code
        now = time.monotonic()
        state = (verdict.pending, verdict.needs)
        codes = ",".join(verdict.pending) or "-"
        if verdict.needs:
            codes += f" needs={','.join(verdict.needs)}"
        if state != last_state or now - last_progress >= PROGRESS_EVERY_SECONDS:
            print(f"waiting {args.pr} {(bound_sha or '?')[:9]} {codes}", flush=True)
            last_state, last_progress = state, now
        remaining = deadline - now
        if remaining <= 0:
            print(f"TIMEOUT {codes}", flush=True)
            return 1
        time.sleep(min(args.interval_seconds, remaining))


if __name__ == "__main__":
    sys.exit(main())
