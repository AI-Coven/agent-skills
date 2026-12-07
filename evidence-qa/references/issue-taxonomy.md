# Web issue taxonomy

Apply this taxonomy after evidence gathering and independent assessment. The executor supplies observations and impact evidence, not final severity or a readiness verdict. Severity is separate from acceptance status, release policy and whether the issue is newly introduced.

## Severity: use demonstrated impact

| Severity | Meaning | Illustrative impact |
| --- | --- | --- |
| Critical | Severe demonstrated harm or a core service unusable without a viable workaround | Confirmed data loss, unauthorized access, or a primary journey unavailable to all tested eligible users |
| High | A major journey is blocked or seriously impaired for the affected users | Valid submissions rejected, inaccessible primary controls, broken navigation preventing a required journey |
| Medium | A material usability or reliability problem with a workable path remaining | Recoverable state loss, obscured secondary controls, misleading error feedback |
| Low | Limited polish or clarity impact without material task impairment | Minor spacing, non-misleading typos, cosmetic inconsistency |

These examples are not automatic classifications. Name the affected audience, scope, reproducibility and workaround. A console warning is not inherently Medium; a contrast issue is not inherently Low. An accessibility failure can block a core journey. Do not probe a suspected vulnerability beyond the authorized scope to justify severity; label unknown impact explicitly and escalate safely.

Where impact cannot be established, use **unassessed** with the missing evidence rather than guessing. Never present a suspected exploit or a hypothetical charge as a demonstrated incident.

## Categories

Choose one primary category and optional secondary tags; console/network are often evidence channels rather than separate underlying defects.

| Category | Covers |
| --- | --- |
| Functional | Incorrect data or behavior, broken controls, submission and navigation failures |
| Visual | Overlap, clipping, missing media, stacking and responsive layout |
| Accessibility | Keyboard/focus, names/labels, semantics, contrast and assistive-technology access |
| Reliability/performance | Failed recovery, intermittent state, measured delays against the stated requirement |
| UX | Feedback, loading state, discoverability and recovery guidance |
| Content | Incorrect, missing, stale or misleading copy/media |
| Security/privacy | Suspected or confirmed access/data exposure within authorized observation |

## Finding versus open question

A finding needs reproducible steps or a clearly identified single observation, an expectation grounded in the approved criterion or another stated source, actual behavior and decisive evidence. Label uncertain expectations as questions and root causes as hypotheses. A failed network request may be expected validation or cancellation; show its user-visible or contract impact.

Keep observation IDs through deduplication. Count only unique assessed findings in severity totals, with unassessed items separately visible. Record affected routes and attempts even when several observations resolve to one issue. Do not turn a category or severity label into a new approval gate.
