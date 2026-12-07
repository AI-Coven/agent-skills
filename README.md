# Agent skills for shipping with coding agents

Six Agent Skills and an eval harness for shipping changes with AI coding agents:

- **[agent-engineering-rules](agent-engineering-rules/SKILL.md)**: working rules for coding agents (scope set by an approver, smallest complete change, no speculative abstraction) and a checklist of every surface a change must reach, named in the pull request description. Copy the rules into your `AGENTS.md` or `CLAUDE.md` and adapt them.
- **[agent-waits](agent-waits/SKILL.md)**: every wait has a known end, a tracked wake source, and one terminal line. Includes `scripts/wait_pr.py`, a GitHub pull request waiter that needs only the `gh` CLI.
- **[agent-task-recovery](agent-task-recovery/SKILL.md)**: picking a task back up after compaction, an interruption, or a restart. The latest request from the person sets the task, a summary grants no authority, live state is read before the first write, and the report names each delivery stage it reached. Includes a handoff template.
- **[concurrent-agent-run-coordination](concurrent-agent-run-coordination/SKILL.md)**: several agents in one repository on one machine. One writer per checkout, reviewers on a copy of the head, separate build output and app instances per lane, stop only what you started, and read the remote before and after every publish.
- **[independent-review](independent-review/SKILL.md)**: a blind code review by reviewers that did not write the change. The prompt carries the scope, the acceptance criteria, the engineering rules, and the diff, never the author's test results or conclusions. Eleven review passes, a fix-check prompt for corrections, clear blocking rules (over-engineering blocks; everything else is a proposal), and a cap of two rounds (a third only for a blocking defect on a risk path).
- **[evidence-qa](evidence-qa/SKILL.md)**: acceptance QA split into gathering evidence (timestamped actions, full-resolution screenshots, accessibility reads, backend correlation) and a separate, blind, read-only assessment. The approver sees only the judgement calls and the checks the two agents disagree on. Works on native apps and, with [references/web.md](evidence-qa/references/web.md), on web apps: binding a site to its build, console and network records, and scoped exploration whose findings go to the approver. Its capture helpers in `evidence-qa/scripts/` are **macOS only**.
- **[eval/](eval/)**: a harness that scores review prompts and reviewer models against past changes with known defects and clean changes.

Extracted from how the AICoven team ships; evidence-qa's web guidance carries the same method over to web apps.

## Install

Each skill is a folder with a `SKILL.md`. Copy the folder; keep its `references/`, `templates/` and `scripts/` beside it when present.

**Claude Code:** copy it into `~/.claude/skills/` (all your projects) or `.claude/skills/` in a repository (that project only):

```bash
cp -R agent-engineering-rules agent-waits agent-task-recovery concurrent-agent-run-coordination independent-review evidence-qa ~/.claude/skills/
```

**Codex:** copy it into `~/.agents/skills/` (all your projects) or `.agents/skills/` in a repository (Codex also scans `.agents/skills` in the directory you launch it from and its parent, up to the repository root):

```bash
cp -R agent-engineering-rules agent-waits agent-task-recovery concurrent-agent-run-coordination independent-review evidence-qa ~/.agents/skills/
```

Both tools read the `name` and `description` in the frontmatter, and pick a skill when a task matches its description or when you name it. `agent-engineering-rules` and `independent-review` ship the same `references/engineering-defaults.md`; keep the two copies identical when you edit one.

The skills tell an agent to run other models (for example `codex exec` or `claude -p`) as reviewers, drivers, and assessors. You choose the models; pin them explicitly so a changed default does not silently change your review or QA.

## Eval harness

`eval/review_eval.py` runs each reviewer on a set of cases and reports, per reviewer:

- **recall**: of the heads with a known defect, how many the reviewer reported as a blocking finding citing the defect's file and a line within its range (widened by `--window` lines, 15 by default);
- **false positives**: blocking findings on clean heads;
- **unreadable**: heads with a known defect where no finding cites a line in the defect's range, but a finding names the defect's file without a line in a form the scorer reads (for example "around line 145"). While any head is unreadable, the reviewer's recall is withheld: read those outputs and score them by hand or fix the scorer, so a change in the scorer cannot pass for a change in the reviewer.

Use it when you change `independent-review/references/prompts.md`, how a reviewer is run, or a reviewer model: run the same cases with the unchanged version and with the change, and compare.

Each case is a past head in your repository (see `eval/example_cases.json`, which uses placeholder SHAs):

| Field | Meaning |
| --- | --- |
| `id` | a short name (letters, digits, `.`, `-`, `_`) |
| `head`, `base` | the reviewed commit and its base |
| `expect` | `defect` or `clean` |
| `file`, `lines` | for a defect: the file and `[first, last]` line of the confirmed defect at `head` |
| `scenario` | for a defect: what goes wrong (for you; not sent to the reviewer) |
| `scope`, `criteria` | as the approver set them for that change |

```bash
python3 eval/review_eval.py --repo ~/src/app --cases my_cases.json \
  --template independent-review/references/prompts.md \
  --rules independent-review/references/engineering-defaults.md \
  --out ~/review-eval --base-ref origin/main \
  --reviewer codex full "codex exec -m <model> -c model_reasoning_effort=\"high\" -s read-only -" \
  --reviewer claude two-phase "claude -p --model <model> --setting-sources '' --permission-mode dontAsk --tools Read,Grep,Glob,Bash"
```

Each reviewer command runs without a shell, in a throwaway clone of the case's head, with the filled prompt on stdin; its stdout is the review. `full` fills the pass-based full review prompt, `two-phase` the second reviewer's prompt. The clone keeps only `--base-ref`, so `git log --all` there does not reach later commits such as the fix; the clone borrows objects from `--repo`, so a reviewer that reads `--repo` directly still can. A run that fails, times out (`--timeout`, 30 minutes by default), or writes no `VERDICT:` line or `BLOCKING FINDINGS` section counts as an error, not a miss. Outputs, filled prompts, and `summary.json` (with the template's sha256 and, when unmodified in git, its commit) go to `--out/<run id>/`. Run `python3 eval/review_eval.py --help` for every option.

Build your cases from your own history: changes whose review or QA found a confirmed defect (use the head that still had it), and changes that were reviewed and shipped clean.

## License

MIT. See [LICENSE](LICENSE).
