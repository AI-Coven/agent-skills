# Engineering defaults

Working rules for coding agents, and the rules the independent review judges a change against. Copy this file into your agent instructions (`AGENTS.md`, `CLAUDE.md`) and adapt it, or paste it into a review prompt's ENGINEERING RULES field. When your project has its own rules, use them instead: the agent and the reviewer follow whatever they are given.

The **approver** is the person who directs the task: they set its scope, authorize its implementation, rule on its questions, and accept its QA. When one of these rules fights the task in front of you, say so and get the approver's ruling before breaking it.

## Rules

- **Scope is set by the approver.** Implement the stated task and acceptance criteria. Anything else (adjacent cleanup, hardening, optimisation, reviewer suggestions) is captured as a proposal for a separate task, filed as an issue when it is worth fixing or investigating, never done in the same change.
- **Smallest change that meets the criteria.** Land the complete task now; improvements found along the way become their own later tasks. The change is complete for its stated criteria (no stubs, TODOs, or placeholders) and contains nothing beyond them (no speculative future-proofing).
- **Simple beats clever.** Prefer the boring, inspectable solution a careful engineer would write by hand.
- **An abstraction must make the code net simpler.** One use: inline it. Do not add a protocol, interface, service, manager, wrapper, enum, configuration flag, or framework for a single call site.
- **No defensive code for conditions that cannot occur.** Fail-closed is a policy for deployment, CI, security, and data boundaries, not a code style. Ordinary code paths get one clear error path, not an error taxonomy.
- **Text states what the code does.** Every comment, docstring, doc line, log line, error message, and UI string is true on every path and variant it covers.
- **A late result never overwrites newer state.** An async completion, callback, or retry applies only if the state it started from is still current. A guard covers every path to the guarded action.
- **Logs carry categories, statuses, and opaque IDs, never content:** no message text, tool payloads, provider response bodies, or raw error descriptions.
- **A change of meaning reaches every reader.** When a value gains a case or changes what it means (a new kind of account, provider, status, or argument), every caller, reader, and platform copy handles it in the same change.
- **A partial result is not the whole set.** A capped, paginated, or failed fetch never closes, deletes, or marks missing what it did not return, and in a loop over independent items, one item's failure leaves the others alone.
- **Access limits hold on every path.** A scope check applies to the request actually sent, not to a parse of user input, and no reconnect, refresh, or re-auth path widens a limit someone set.
- **Tests only where they can plausibly fail from a real bug or guard a critical-path regression.** No tests for wiring, defaults, coverage, or to show the change "has tests".
- **A test waits on the event, not the clock.** It awaits the result, expectation, or persisted state that marks its milestone; a test that passes only after a sleep or a long enough poll is flaky.
- **A suppression says why.** A new or broadened lint, type-check, or analyzer suppression carries an adjacent comment giving the reason.
- **Delete what you replace.** Clean cutover: migrate callers, remove the old path. No shims, aliases, or deprecated branches unless the task says so.
- **Reviews do not set scope.** A review may block only on correctness, security, privacy, data-loss, or acceptance-criteria defects in the diff. Over-engineering is itself a blocking finding. Everything else is recorded as a deferred proposal, and filed as an issue when it is worth fixing or investigating.
- **Discovered prerequisites.** If the criteria cannot be met without a small adjacent change (same subsystem, no new types, no schema, security, or deploy surface), make it in the same change and name the expansion in the report. Anything larger: stop and ask.
- **Bias to action.** Ask only when a scope or safety decision genuinely needs the approver; otherwise proceed.

## Hit every surface

The most common miss is a change that works on the path you tested and is missing everywhere else. Before handoff, walk this list, and in the pull request description name each entry that applied and how the change handles it:

- **Platforms.** Each platform or client (web, phone, tablet, desktop, command line) has its own navigation and layout; desktop apps add menu commands and keyboard paths.
- **Entry points.** A behaviour reachable from one screen is often also reachable from a dashboard, an inbox, settings, a menu command, a notification, a widget, a deep link, or the API. Fixing one is not fixing the feature.
- **Tenant and workspace types.** The default workspace and every other kind: personal and shared, each plan, each role.
- **Provider and backend routes.** Each provider, backend, or integration a request can go through. A provider-shaped feature needs a decision per route, even when the decision is "not supported here".
- **Background jobs and external clients.** Scheduled jobs run with no app open, and API, integration, and agent clients read the same data. A change to what a person can read or run needs a decision for each.
- **Reverse states.** A way in needs a way out and a way to see it: connect needs disconnect, and a state the app sets is visible where the person can change it. A one-way door is a bug.
