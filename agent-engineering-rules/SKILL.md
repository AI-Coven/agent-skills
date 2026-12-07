---
name: agent-engineering-rules
description: Working rules for coding agents (scope set by an approver, smallest complete change, no speculative abstraction, late results never overwrite newer state, partial results never treated as complete, and a checklist of every surface a change must reach). Use when setting up the instructions file for agents on a project (AGENTS.md or CLAUDE.md), when deciding whether something belongs in the current change, or when checking a change against these rules before handoff.
---

# Agent engineering rules

The rules are in [references/engineering-defaults.md](references/engineering-defaults.md): one list of engineering rules and one checklist, "Hit every surface". The independent-review skill ships the same file and judges changes against it, so an agent that follows it and a reviewer that checks it work from the same text.

## Setting up a project

1. Copy `references/engineering-defaults.md` into the instructions file your agents read, then adapt it: drop a rule that does not fit, and replace the examples in "Hit every surface" with your project's real platforms, entry points, workspace types, provider routes, and background jobs. Naming the real ones is what makes the checklist catch misses.
   - **Codex** reads `AGENTS.md`: the one in your Codex home directory (`~/.codex` by default), then one per directory from the repository root down to the working directory, joined in that order.
   - **Claude Code** reads `CLAUDE.md` (or `.claude/CLAUDE.md`). It reads a repository's `AGENTS.md` instead when there is no `CLAUDE.md` in the working directory or above it (Claude Code 2.1.277 or later), or you can import it from `CLAUDE.md` with a line `@AGENTS.md`. One file imported by the other keeps the two tools on the same rules.
2. Name the approver for your project, or define how a task's approver is chosen (for example, whoever filed and assigned it).
3. If you use the independent-review skill, point its ENGINEERING RULES field at the same file, so review and implementation never judge by different rules.

## Applying the rules to a task

- **Before starting**, restate the acceptance criteria and what is out of scope. Anything outside them that you notice along the way is a proposal for a separate task, not part of this change.
- **When a rule fights the task**, say which rule and why, and get the approver's ruling before breaking it. Do not quietly pick one.
- **A discovered prerequisite** (a small change in the same subsystem, with no new types and no schema, security, or deploy surface) goes in the same change and is named in the report. Anything larger: stop and ask.
- **Before handoff**, walk "Hit every surface" and, in the pull request description, name each entry that applied and how the change handles it, including "not supported here" decisions. An entry left out of the description is an entry nobody checked.
- **Review findings** follow the same scope rule: correctness, security, privacy, data-loss, and acceptance-criteria defects block, and so does over-engineering; everything else is recorded as a proposal.
