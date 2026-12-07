---
name: agent-task-recovery
description: Pick up a task after context compaction, an interruption, a restart, or a switch between tasks. The latest request from the person sets the task, a summary or old plan grants no authority, live state is read before the first write, and the report names each delivery stage it actually reached. Use when a session resumes from a summary, when a run was cut off mid-task, or before handing unfinished work to another session or agent.
---

# Agent task recovery

After compaction or a restart, an agent works from a summary of what happened, not from what happened. A summary drops details, keeps plans that went stale, and reads with the same confidence as a fact. These rules keep a resumed agent from acting on a task nobody asks for any more, or claiming a state it never checked.

## The rules

1. **The latest request from the person sets the task.** Find the last message they actually wrote and what it asked for. A plan, a TODO list, a summary, or a scheduled continuation records where the work was; it authorizes nothing. An approval covers the action it was given for: "merge approved" in a summary is not approval to merge a different head.
2. **A stop ends the task.** If the latest request was to stop, make no new edits, runs, commits, or pushes. Stop the work you started, report where things stand, and wait.
3. **Read live state before the first write.** Before you edit, push, comment, or start a sub-agent, read again:
   - the repository, remote, branch, base, head, and `git status`;
   - the issue or pull request: its state, head SHA, and checks;
   - the background jobs and sub-agents you started, and what they were waiting on.

   Where the summary and the live state disagree, the live state wins. Do not reset, stash, or force-push to make the checkout match the summary.
4. **Not in your context is not absent.** Before telling someone that something does not exist (results, a decision, a file), search where it would be: the issue, the pull request and its comments, the repository, the output directory. Say where you looked.
5. **Re-read a file before you change it.** Someone may have edited it while you were away. A passage of yours that is gone was most often removed on purpose; read the history or ask before putting it back.
6. **A moved head invalidates its evidence.** Tests, reviews, and QA cover the exact head they ran on. If the head moved, name what has to run again instead of carrying the old results over.
7. **Every pending wait gets a live wake source.** A job started before the interruption may have finished silently, and its waiter may have ended with the session. Check each one, and start a new waiter where needed, following [agent-waits](../agent-waits/SKILL.md).

## Handing off unfinished work

When a run cannot finish (a budget, a usage limit, a session ending), stop starting new work while there is still room to write the handoff. Put it where the next session will look, on the issue or pull request, not only in the transcript. Use [templates/handoff.md](templates/handoff.md).

Report each delivery stage on its own, and only as far as you checked it: edited, tested, committed, pushed, pull request open, checks green, accepted, merged, deployed. "Done" stands for none of them. Name the checks you did not run and the approvals still missing.

## Checklist

- The task matches the latest request from the person, not the summary's plan.
- Repository, branch, head, and pull request state were read live before the first write.
- Every claim that something does not exist names where you looked.
- Each pending wait has a live wake source.
- The report names each delivery stage reached, each check not run, and each approval still missing.
