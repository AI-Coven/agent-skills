---
name: concurrent-agent-run-coordination
description: Rules for several agents (and people) working in one repository on one machine - one writer per checkout, reviewers on a copy of the head, separate build output and app instances per lane, stop only what you started, evidence bound to a head SHA, and the remote read before and after every publish. Use when starting parallel agent lanes, when files change that you did not edit, when taking over work another session started, or before pushing or merging where another agent may also be working.
---

# Agents sharing one repository

Parallel agents on one machine break each other's work in quiet ways: an edit lands in a tree another agent is testing, a cleanup stops someone else's app, a review approves a head that has since moved. None of it fails loudly. These rules keep lanes apart.

## The rules

1. **One writer per checkout.** Each agent that edits gets its own worktree and branch. Two writers in one checkout overwrite each other, and each one's test result covers a tree that held the other's half-finished work. A reviewer, test runner, or QA driver that formats, generates files, or runs hooks that modify the tree is a writer too.
2. **Reviewers get a copy of the head, not a live checkout.** Run them in a throwaway clone at the head SHA ([independent-review](../independent-review/SKILL.md) shows how). Telling an agent to stay read-only is not a sandbox.
3. **A worktree does not separate everything.** Separate checkouts still share the build cache, a running app and its preferences and keychain, simulators, ports, test databases, the dev deployment, and the remote branch. Give each lane its own wherever it writes: its own build output directory (one per worktree, reused across runs), its own app instance with its own identity, its own database or schema. Treat the rest as shared.
4. **Stop only what you started.** Record the process or job ID of everything you launch, and stop it by that ID. Never stop a process by name, and never stop a shared service to clear your way.
5. **Changes you did not make are someone's work.** If files change that you did not edit, stop editing them and find out whose they are. Do not stash, reset, or delete another agent's edits, and do not commit them as yours. A collaborator may also have edited a file on purpose: a passage of yours that is gone is not, on its own, a rule to follow from now on.
6. **Evidence names its head SHA.** Every test result, review, and QA pass says which commit it ran on. When the head moves, evidence for the files that changed is stale.
7. **Read the remote before and after you publish.** Before a push, merge, or comment, read the pull request's live state: another agent may have pushed, merged, or closed it. Afterwards, read back what you did. When a publish's result is unclear (a timeout, a lost response), look for the result before you retry, so you do not open a second pull request or post the same comment twice. Never force-push to settle a race.
8. **Clean up only what is yours and finished**: a worktree whose branch has merged and that has no uncommitted changes. Anything dirty, shared, or not yet merged needs its owner's go.

## Setting up parallel lanes

- Put every lane's worktree under one directory outside the main checkout, named after its branch, and remove it once its branch merges.
- On a Mac, two instances of the same app bundle share preferences, keychain, and app group: a test run in one lane can wipe another lane's state. Give each lane a build with its own bundle ID, and before launching check that no other instance of that build is running.
- Booted simulators and parallel builds count against the per-user process limit (`sysctl kern.maxprocperuid` on macOS). Past it, every shell command in every session fails with a bare exit 1 and no output. Shut a simulator down when its run ends, and check the count (`ps -U $USER | wc -l`) before starting more.
- When several lanes deploy to one shared environment, a newer deploy replaces an older one. Check that the commit you need is what is actually running before you test against it.

## Checklist

- Each writing agent has its own worktree; reviewers run on a clone of the head.
- Each lane has its own build output, app instance, and database where it writes.
- Every process you stopped was one you started, stopped by its ID.
- Changes you did not make were left alone and their owner found.
- Every piece of evidence names the head SHA it covers.
- The pull request's live state was read before and after each publish.
