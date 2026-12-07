#!/usr/bin/env python3
"""Score review prompts and reviewers against past heads with known defects.

Usage:
    python3 review_eval.py --repo PATH --cases FILE --template FILE --rules FILE \\
        --out DIR --reviewer NAME VARIANT COMMAND [--reviewer ...] [options]

The cases file lists positives (a head that holds a confirmed defect at a file
and line range) and negatives (a clean head). For each case, the runner fills a
prompt from --template (independent-review/references/prompts.md or your
edited copy): VARIANT `full` takes the first text block under
"## Full review prompt", VARIANT `two-phase` the one under
"## Two-phase review prompt" (its full review lines, with each [pass N]
replaced by that pass's text). It then runs each --reviewer COMMAND in a
throwaway standalone clone of the case's head, with the filled prompt on stdin
and stdout saved as the reviewer's output. Up to --jobs cases run at a time; a
case's reviewers run together, each in its own clone.

Each clone keeps only one ref, --base-ref set to the case's base, so
`git log --all` and remote branches in the clone do not reach later commits
such as the fix. The clone borrows objects from --repo, so a reviewer that
reads --repo directly, or lists every object, still can.

Scoring is mechanical. The findings are in the output's last BLOCKING FINDINGS
section, up to the next known section header: a finding starts at a bullet or
number line, or at a line with the two-phase prompt's " | " separator, and
takes the lines after it that start no finding (a section with no such line has
one finding per paragraph). A positive is caught when a finding cites the
case's file (its path, or its bare name) followed by a line (`file:N`,
`file:~N`, `file:N-M`, `file:LN`, `file#LN`, `file, line N`, also inside a
markdown link) inside the case's line range widened by --window lines on each
side. When no finding does, the positive is unreadable if a finding names the
file but cites no line in it in one of those forms, and missed otherwise; while
any positive is unreadable, the reviewer's recall is withheld, so a change in
the scorer cannot pass for a change in the reviewer. On a negative, every
finding is a false positive. A reviewer run that fails, times out, writes no
VERDICT line, or has no BLOCKING FINDINGS section is an error for that case,
not a miss; so is a case whose setup fails.

Outputs, filled prompts and summary.json go under DIR/<run id>/.
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

VARIANTS = ("full", "two-phase")

# The sentences the "Passes by path" table drops, by their first words.
UI_SENTENCES = {1: "Every new control has", 2: "Check a second tap"}
SCRIPTS_PASS = 11


def git(*args: str, cwd: Path) -> str:
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    ).stdout.strip()


# Filling the prompts


def code_block_after(template: str, heading: str) -> str:
    """The first ```text block after `heading` (a line of the template)."""
    start = template.index(f"\n{heading}\n")
    match = re.search(r"```text\n(.*?)\n```", template[start:], re.S)
    if match is None:
        raise ValueError(f"no text block under {heading!r}")
    return match.group(1)


def matches_any(path: str, patterns: list[str]) -> bool:
    return any(fnmatch.fnmatch(path, p) for p in patterns)


def passes_to_drop(
    paths: list[str], ui_globs: list[str] | None, script_globs: list[str] | None
) -> tuple[bool, bool]:
    """(drop the UI sentences, drop pass 11) for a diff's changed paths. With no
    globs given for a kind, its text stays in every prompt."""
    drop_ui = ui_globs is not None and not any(matches_any(p, ui_globs) for p in paths)
    drop_scripts = script_globs is not None and not any(
        matches_any(p, script_globs) for p in paths
    )
    return drop_ui, drop_scripts


def drop_sentence(text: str, start: str) -> str:
    """`text` without the sentence that begins with `start`."""
    begin = text.index(start)
    end = re.compile(r"\.(\s|$)").search(text, begin)
    after = text[end.end() :] if end else ""
    return (text[:begin] + after).rstrip()


def full_passes(
    full_block: str, drop_ui: bool, drop_scripts: bool
) -> dict[int, str | None]:
    """Pass number -> its line in the full review prompt with the table's drops
    applied (None when the whole pass is dropped)."""
    passes: dict[int, str | None] = {}
    for line in full_block.splitlines():
        match = re.match(r"(\d+)\. ", line)
        if match is None:
            continue
        number = int(match.group(1))
        if drop_ui and number in UI_SENTENCES:
            line = drop_sentence(line, UI_SENTENCES[number])
        passes[number] = None if drop_scripts and number == SCRIPTS_PASS else line
    return passes


def fill_full(template: str, passes: dict[int, str | None]) -> str:
    block = code_block_after(template, "## Full review prompt")
    lines = []
    for line in block.splitlines():
        match = re.match(r"(\d+)\. ", line)
        if match is None:
            lines.append(line)
        elif passes[int(match.group(1))] is not None:
            lines.append(passes[int(match.group(1))])
    return "\n".join(lines)


def fill_two_phase(template: str, passes: dict[int, str | None]) -> str:
    lines = []
    for line in code_block_after(template, "## Two-phase review prompt").splitlines():
        if line.startswith("[fix check]"):
            continue
        lines.append(line.removeprefix("[full review] "))
    text = "\n".join(lines)

    def body(match: re.Match[str]) -> str:
        line = passes[int(match.group(1))]
        return "" if line is None else re.sub(r"^\d+\. [^:]+: ", "", line)

    text = re.sub(r"\[pass (\d+)\]", body, text)
    text = re.sub(r"[ \t]+$", "", text, flags=re.M)
    return re.sub(r"\n{3,}", "\n\n", text)


def fill(
    variant: str, template: str, case: dict, paths: list[str], settings: dict
) -> str:
    full_block = code_block_after(template, "## Full review prompt")
    passes = full_passes(
        full_block,
        *passes_to_drop(paths, settings["ui_globs"], settings["script_globs"]),
    )
    text = (fill_full if variant == "full" else fill_two_phase)(template, passes)
    fields = {
        "[CHANGE]": case["id"],
        "[SHA]": case["head"],
        "[BASE]": settings["base_ref"],
        "[scope, including what is explicitly out of scope]": case["scope"],
        "[criteria]": case["criteria"],
        "[RULES]": settings["rules"],
        "[RISK PATHS]": settings["risk_paths"],
        "[yes or no]": "not stated (eval run)",
    }
    for placeholder, value in fields.items():
        text = text.replace(placeholder, value)
    left = re.findall(
        r"\[(?:CHANGE|SHA|LAST SHA|BASE|RULES|RISK PATHS|yes or no|criteria"
        r"|findings|pass \d+|full review|fix check)\]",
        text,
    )
    if left:
        raise ValueError(f"unfilled placeholders: {sorted(set(left))}")
    return text


# Scoring


FINDINGS_HEADER = re.compile(r"^[\s*#]*BLOCKING FINDINGS[\s*]*(?::[\s*]*(.*))?$")
SECTION_HEADER = re.compile(
    r"^[\s*#]*(?:VERDICT|CRITERIA|FINDINGS|RISK PATHS|PASSES|ANGLES"
    r"|NON-BLOCKING PROPOSALS)(?:\s*\([^)]*\))?[\s*]*:"
)
NO_FINDING = re.compile(r"^(?:none|no (?:blocking )?findings)\b.*$")
# A bullet or number at the start of a line (at most one space in), or the
# two-phase prompt's " | " field separator after a file name, starts a finding.
FINDING_START = re.compile(r"^ ?(?:[-*+]|\d+[.)])\s|^[\w./-]+\.\w+\S* \| ")


def blocking_findings(output: str) -> list[str]:
    """The findings in the last BLOCKING FINDINGS section, up to the next known
    section header. A finding is a line that starts one (see FINDING_START)
    with the lines after it that do not; in a section where no line starts a
    finding, each blank-line-separated paragraph is one. "none" is no finding."""
    lines = output.splitlines()
    starts = [i for i, line in enumerate(lines) if FINDINGS_HEADER.match(line)]
    if not starts:
        return []
    first = FINDINGS_HEADER.match(lines[starts[-1]]).group(1) or ""
    section = [first] if first else []
    for line in lines[starts[-1] + 1 :]:
        if SECTION_HEADER.match(line):
            break
        section.append(line)
    blocks: list[list[str]] = []
    if any(FINDING_START.match(line) for line in section):
        for line in section:
            if not line.strip():
                continue
            if not blocks or FINDING_START.match(line):
                blocks.append([])
            blocks[-1].append(line.strip())
    else:
        blocks.append([])
        for line in section:
            if line.strip():
                blocks[-1].append(line.strip())
            elif blocks[-1]:
                blocks.append([])
    findings = []
    for block in blocks:
        text = re.sub(r"^(?:[-*+]|\d+[.)])\s+", "", " ".join(block))
        bare = re.sub(r"[*`\"'()]", "", text).strip()
        if bare and not NO_FINDING.match(bare.lower()):
            findings.append(text)
    return findings


def file_pattern(file: str) -> str:
    """`file` as its path or its bare name."""
    base = re.escape(file.rsplit("/", 1)[-1])
    return rf"(?:{re.escape(file)}|(?<![\w./-]){base})"


def cited_lines(finding: str, file: str) -> list[tuple[int, int]]:
    """The line ranges `finding` cites in `file` (its path or bare name)
    followed by a line: `:N`, `:~N`, `:N-M`, `:LN`, `#LN`, `, line N`,
    ` line N`."""
    pattern = re.compile(
        file_pattern(file) + r"`?"
        r"(?::~?L?|#L|(?i:,?\s+lines?\s+))(\d+)(?:[-–]L?(\d+))?"
    )
    return [
        (int(m.group(1)), int(m.group(2) or m.group(1)))
        for m in pattern.finditer(finding)
    ]


def score(case: dict, output: str, window: int) -> dict:
    """A negative's findings are all false positives. A positive is caught when
    a finding cites the case's file at a line inside its range widened by
    `window`; when none does, it is unreadable if a finding names the file but
    cites no line in it the scorer can read, and missed otherwise."""
    findings = blocking_findings(output)
    if case["expect"] == "clean":
        return {"false_positives": len(findings), "findings": findings}
    low, high = case["lines"][0] - window, case["lines"][1] + window
    caught = any(
        start <= high and end >= low
        for f in findings
        for start, end in cited_lines(f, case["file"])
    )
    unreadable = not caught and any(
        re.search(file_pattern(case["file"]) + r"(?!\w)", f)
        and not cited_lines(f, case["file"])
        for f in findings
    )
    return {"caught": caught, "unreadable": unreadable, "findings": findings}


# Running


def make_clone(repo: Path, case: dict, base_ref: str) -> Path:
    """A standalone clone of `repo` at the case's head, keeping only `base_ref`
    (pointing at the case's base)."""
    clone = Path(tempfile.mkdtemp(prefix="review-eval-"))
    try:
        git("clone", "-q", "--shared", "--no-checkout", str(repo), str(clone), cwd=repo)
        git("update-ref", "--no-deref", "-d", "refs/remotes/origin/HEAD", cwd=clone)
        refs = git("for-each-ref", "--format=delete %(refname)", cwd=clone)
        if refs:
            subprocess.run(
                ["git", "update-ref", "--stdin"],
                cwd=clone,
                input=refs + "\n",
                check=True,
                text=True,
            )
        git("update-ref", f"refs/remotes/{base_ref}", case["base"], cwd=clone)
        git("checkout", "-q", "--detach", case["head"], cwd=clone)
    except BaseException:
        shutil.rmtree(clone, ignore_errors=True)
        raise
    return clone


def run_command(argv: list[str], clone: Path, prompt: Path, outdir: Path, name: str,
                timeout: int) -> Path:
    """Runs one reviewer in its own process group, so a timeout stops every
    process it started."""
    output = outdir / f"{name}.out"
    with prompt.open() as stdin, output.open("w") as stdout, (
        outdir / f"{name}.err"
    ).open("w") as stderr:
        process = subprocess.Popen(
            argv,
            cwd=clone,
            stdin=stdin,
            stdout=stdout,
            stderr=stderr,
            start_new_session=True,
        )
        try:
            status = process.wait(timeout=timeout)
        except BaseException:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass  # the group already exited
            process.wait()
            raise
    if status != 0:
        raise subprocess.CalledProcessError(status, argv)
    return output


def run_reviewer(reviewer: dict, case: dict, prompt: Path, outdir: Path,
                 settings: dict) -> dict:
    try:
        clone = make_clone(settings["repo"], case, settings["base_ref"])
        try:
            output = run_command(
                reviewer["argv"], clone, prompt, outdir, reviewer["name"],
                settings["timeout"],
            )
        finally:
            shutil.rmtree(clone, ignore_errors=True)
        text = output.read_text()
        if not re.search(r"^[\s*#]*VERDICT:", text, re.M):
            return {"error": "no VERDICT line"}
        if not any(FINDINGS_HEADER.match(line) for line in text.splitlines()):
            return {"error": "no BLOCKING FINDINGS section"}
        return score(case, text, settings["window"])
    except (
        subprocess.CalledProcessError,
        subprocess.TimeoutExpired,
        OSError,
        ValueError,
    ) as exc:
        return {"error": f"{type(exc).__name__}: {exc}"}


def run_case(case: dict, template: str, reviewers: list[dict], settings: dict) -> dict:
    outdir = settings["run_dir"] / case["id"]
    repo = settings["repo"]
    try:
        outdir.mkdir(parents=True)
        paths = git(
            "diff", "--name-only", f"{case['base']}...{case['head']}", cwd=repo
        ).splitlines()
        prompts = {}
        for reviewer in reviewers:
            prompts[reviewer["name"]] = outdir / f"prompt-{reviewer['name']}.md"
            prompts[reviewer["name"]].write_text(
                fill(reviewer["variant"], template, case, paths, settings)
            )
    except Exception as exc:  # a case's setup failure must not stop the other cases
        results = {
            r["name"]: {"error": f"setup: {type(exc).__name__}: {exc}"}
            for r in reviewers
        }
    else:
        with ThreadPoolExecutor(len(reviewers)) as pool:
            futures = {
                r["name"]: pool.submit(
                    run_reviewer, r, case, prompts[r["name"]], outdir, settings
                )
                for r in reviewers
            }
            results = {name: f.result() for name, f in futures.items()}
    for name, result in results.items():
        print(f"{case['id']} {name}: {describe(result)}", flush=True)
    return results


def describe(result: dict) -> str:
    if "error" in result:
        return f"error ({result['error']})"
    if "caught" in result:
        state = "caught" if result["caught"] else (
            "unreadable: names the file, no line it can read"
            if result["unreadable"] else "missed"
        )
        return f"{state}, {len(result['findings'])} blocking"
    return f"{result['false_positives']} false positive(s)"


def template_identity(path: Path) -> dict:
    """The template's sha256 (first 12 hex characters) and, when the file is
    unmodified in git, the last commit that changed it."""
    identity = {
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest()[:12],
        "commit": None,
    }
    try:
        if not git("status", "--porcelain", "--", str(path), cwd=path.parent):
            identity["commit"] = (
                git("log", "-1", "--format=%H", "--", str(path), cwd=path.parent)
                or None
            )
    except (subprocess.CalledProcessError, OSError):
        pass  # not in a git repository: the sha256 alone identifies it
    return identity


def summarize(cases: list[dict], reviewers: list[dict], results: dict) -> dict:
    summary = {}
    for reviewer in reviewers:
        name = reviewer["name"]
        rows = {c["id"]: results[c["id"]][name] for c in cases}
        positives = [
            c for c in cases if c["expect"] == "defect" and "error" not in rows[c["id"]]
        ]
        negatives = [
            c for c in cases if c["expect"] == "clean" and "error" not in rows[c["id"]]
        ]
        caught = sum(rows[c["id"]]["caught"] for c in positives)
        unreadable = sum(rows[c["id"]]["unreadable"] for c in positives)
        summary[name] = {
            "variant": reviewer["variant"],
            "command": reviewer["command"],
            "caught": caught,
            "unreadable": unreadable,
            "positives_run": len(positives),
            # Withheld while a case is unreadable, so a scorer change cannot
            # pass for a change in the reviewer.
            "recall": caught / len(positives) if positives and not unreadable else None,
            "false_positives": sum(rows[c["id"]]["false_positives"] for c in negatives),
            "negatives_with_false_positive": sum(
                rows[c["id"]]["false_positives"] > 0 for c in negatives
            ),
            "negatives_run": len(negatives),
            "errors": sum("error" in r for r in rows.values()),
            "cases": rows,
        }
    return summary


def load_cases(path: Path) -> list[dict]:
    cases = json.loads(path.read_text())
    for case in cases:
        missing = {"id", "head", "base", "expect", "scope", "criteria"} - case.keys()
        if case.get("expect") == "defect":
            missing |= {"file", "lines"} - case.keys()
        elif case.get("expect") != "clean":
            raise ValueError(f"case {case.get('id')}: expect must be defect or clean")
        if missing:
            raise ValueError(f"case {case.get('id')}: missing {sorted(missing)}")
        if not re.fullmatch(r"[\w.-]+", str(case["id"])):
            raise ValueError(f"case {case['id']}: use letters, digits, '.', '-' or '_' in ids")
    ids = [c["id"] for c in cases]
    if len(ids) != len(set(ids)):
        raise ValueError("case ids must be unique")
    return cases


def globs(value: str) -> list[str]:
    return [g.strip() for g in value.split(",") if g.strip()]


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__.split("\n")[0],
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""example:
  python3 review_eval.py --repo ~/src/app --cases cases.json \\
    --template ../independent-review/references/prompts.md \\
    --rules ../independent-review/references/engineering-defaults.md \\
    --out ~/review-eval --base-ref origin/main \\
    --reviewer codex full "codex exec -m MODEL -s read-only -" \\
    --reviewer claude two-phase "claude -p --model MODEL --permission-mode dontAsk --tools Read,Grep,Glob,Bash"
""",
    )
    parser.add_argument("--repo", type=Path, required=True,
                        help="the git repository that holds every case's base and head")
    parser.add_argument("--cases", type=Path, required=True, help="the cases JSON file")
    parser.add_argument("--template", type=Path, required=True,
                        help="the prompts file to fill (prompts.md or an edited copy)")
    parser.add_argument("--rules", type=Path, required=True,
                        help="a file whose text fills the prompts' [RULES] field")
    parser.add_argument("--out", type=Path, required=True,
                        help="directory for this run's outputs (a <run id> folder is made inside)")
    parser.add_argument(
        "--reviewer", nargs=3, action="append", required=True,
        metavar=("NAME", "VARIANT", "COMMAND"),
        help="a reviewer to run: a name for its outputs, the prompt variant "
             f"({' or '.join(VARIANTS)}), and the command, split as a shell would "
             "split it and run with no shell, in the clone, with the prompt on stdin; "
             "its stdout is the review. Repeat for each reviewer.",
    )
    parser.add_argument("--base-ref", default="origin/main",
                        help="the <remote>/<branch> the prompts and the clone name as the "
                             "base (default: origin/main)")
    parser.add_argument("--risk-paths", default="none defined",
                        help="text for the prompts' [RISK PATHS] field (default: none defined)")
    parser.add_argument("--ui-paths",
                        help="comma-separated fnmatch globs (* also matches /) for "
                             "user-interface code; without them the UI sentences stay in "
                             "every prompt")
    parser.add_argument("--script-paths",
                        help="comma-separated fnmatch globs for scripts, CI, and build "
                             "steps; without them pass 11 stays in every prompt")
    parser.add_argument("--only", help="comma-separated case ids to run (default: all)")
    parser.add_argument("--jobs", type=int, default=3, help="cases run at a time (default: 3)")
    parser.add_argument("--timeout", type=int, default=30,
                        help="minutes before a reviewer run is stopped (default: 30)")
    parser.add_argument("--window", type=int, default=15,
                        help="lines a citation may fall outside a case's range and still "
                             "count as caught (default: 15)")
    args = parser.parse_args()

    reviewers = []
    for name, variant, command in args.reviewer:
        if variant not in VARIANTS:
            parser.error(f"reviewer {name}: variant must be one of {VARIANTS}")
        if not re.fullmatch(r"[\w.-]+", name):
            parser.error(f"reviewer {name}: use letters, digits, '.', '-' or '_'")
        argv = shlex.split(command)
        if not argv:
            parser.error(f"reviewer {name}: empty command")
        reviewers.append(
            {"name": name, "variant": variant, "command": command, "argv": argv}
        )
    if len({r["name"] for r in reviewers}) != len(reviewers):
        parser.error("reviewer names must be unique")
    if "/" not in args.base_ref:
        parser.error("--base-ref must be <remote>/<branch>, for example origin/main")

    try:
        cases = load_cases(args.cases)
    except (OSError, ValueError) as exc:
        parser.error(f"--cases: {exc}")
    if args.only:
        wanted = args.only.split(",")
        unknown = set(wanted) - {c["id"] for c in cases}
        if unknown:
            parser.error(f"unknown case ids: {sorted(unknown)}")
        cases = [c for c in cases if c["id"] in wanted]

    repo = args.repo.expanduser().resolve()
    template = args.template.read_text()
    run = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = args.out.expanduser().resolve() / run
    # A second run started in the same second stops here instead of sharing
    # this run's outputs.
    run_dir.mkdir(parents=True)
    settings = {
        "repo": repo,
        "run_dir": run_dir,
        "base_ref": args.base_ref,
        "rules": args.rules.read_text().strip(),
        "risk_paths": args.risk_paths,
        "ui_globs": globs(args.ui_paths) if args.ui_paths else None,
        "script_globs": globs(args.script_paths) if args.script_paths else None,
        "timeout": args.timeout * 60,
        "window": args.window,
    }

    print(f"run {run}: {len(cases)} cases, reviewers {', '.join(r['name'] for r in reviewers)}")
    identity = template_identity(args.template.resolve())
    print(
        f"template {args.template}: sha256 {identity['sha256']}, "
        f"commit {identity['commit'] or 'none (modified or untracked)'}",
        flush=True,
    )
    with ThreadPoolExecutor(args.jobs) as pool:
        futures = [pool.submit(run_case, c, template, reviewers, settings) for c in cases]
        results = {c["id"]: f.result() for c, f in zip(cases, futures)}

    summary = {"template": identity, **summarize(cases, reviewers, results)}
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    for reviewer in reviewers:
        s = summary[reviewer["name"]]
        if s["unreadable"]:
            recall = (
                f"recall withheld ({s['unreadable']} of {s['positives_run']} positives "
                f"unreadable: read those outputs; {s['caught']} caught)"
            )
        else:
            percent = "n/a" if s["recall"] is None else f"{s['recall']:.0%}"
            recall = f"recall {s['caught']}/{s['positives_run']} ({percent})"
        print(
            f"{reviewer['name']}: {recall}, "
            f"false positives {s['false_positives']}, negatives with a blocking finding "
            f"{s['negatives_with_false_positive']}/{s['negatives_run']}, errors {s['errors']}"
        )
        for case_id, result in s["cases"].items():
            print(f"  {case_id}: {describe(result)}")
    print(f"summary: {run_dir / 'summary.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
