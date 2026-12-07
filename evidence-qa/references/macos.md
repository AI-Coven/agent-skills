# macOS capture helpers

The helpers in `../scripts/` work on macOS only. They capture an app window at full resolution and read or press elements in an app's live accessibility tree. In the commands below, `$SKILL_DIR` is this skill's folder (in Claude Code, `${CLAUDE_SKILL_DIR}`); in a packet for a driver, write the absolute path.

| Script | What it does |
| --- | --- |
| `qa_window_shot.swift` | Saves a PNG of one process's frontmost window area (at least 200×200, so a sheet when one is open), including menus and popovers drawn over it. Refuses (exit 3) when another app's window overlaps it. |
| `qa_ax.sh` | Runs `qa_ax.swift` through Terminal, prints its output, and exits with its status. |
| `qa_ax.swift` | `dump` lists elements of the live accessibility tree; `press` presses one named element. |
| `qa_place.sh` | Moves every window of one process onto the QA display. |
| `qa_display.swift` | Prints the QA display's usable area; used by the two scripts above. |

## One-time permissions

- **Screen Recording** (System Settings > Privacy & Security) for the app whose shell runs `qa_window_shot.swift`; without it, `screencapture` does not capture other apps' windows.
- **Accessibility** (System Settings > Privacy & Security > Accessibility) for Terminal. `qa_ax.sh` runs the accessibility helper inside a Terminal window because Terminal holds this permission and the agent's own shell usually does not. If the helper prints `error: this process is not trusted for Accessibility`, stop and report it.

## Screenshots

```bash
swift "$SKILL_DIR/scripts/qa_window_shot.swift" <pid> <run directory>/<name>.png
```

It prints the path, the captured rectangle, and the `screencapture` status. Check the dimensions in every report. Exit 1 means no on-screen window of at least 200×200 for that pid; exit 3 means another app's window overlaps it (move or close that window if the safety limits allow, otherwise report it). Windows owned by "ChatGPT Computer Use" named "Software Cursor" (Codex's pointer overlay) do not count as overlapping. Captures from a display that is not Retina are at 1×.

## The live accessibility tree

```bash
zsh "$SKILL_DIR/scripts/qa_ax.sh" dump <pid> [filter] > <run directory>/<name>.txt
zsh "$SKILL_DIR/scripts/qa_ax.sh" press <pid> "File>New Window"
zsh "$SKILL_DIR/scripts/qa_ax.sh" press <pid> id:send-button
zsh "$SKILL_DIR/scripts/qa_ax.sh" press <pid> "title:Large"
```

`dump` prints one line per element that has an identifier, and per menu item, menu bar item, button, pop-up button, menu button, text area, and checkbox: its role and `id=` (identifier), `title=`, `desc=` (spoken label), `value=`, `enabled=`, `selected=`, `mark=` (menu checkmark), and `help=`. With a filter, only lines containing it.

`press` takes a menu path, an identifier (`id:`; a menu button opens its menu), or an item in the open menu (`title:`). It presses only the one element named.

Each call briefly opens a Terminal window in the background and closes it when done. A call that does not finish within 60 seconds is stopped and prints an error saying a press may or may not have taken effect: dump the state before retrying.

A session whose only UI tool is this helper can read the tree and press one named element. It cannot type, scroll, or resize a window, and `dump` lists only the elements above. A check that needs typed text has no path in such a session: stop and report it.

## Keeping test windows off your screens

Set `QA_DISPLAY` to a spare display's name, as System Settings > Displays shows it, for the whole run (including a driver's command). `qa_ax.sh` then moves each Terminal window it opens there, and you move the app under test there once it is up:

```bash
export QA_DISPLAY="<display name>"
zsh "$SKILL_DIR/scripts/qa_place.sh" <app pid>
```

`qa_place.sh` needs Accessibility permission for its caller and shrinks a resizable window that is larger than the display. With the variable unset, or that display not attached, windows stay where macOS puts them.

## Before a run

- Launch the candidate so that it is the only running instance of that app (two instances sharing an app identifier confuse menu reads and captures), and note its pid.
- Note whether Terminal is running (`pgrep -xq Terminal; echo $?`: 0 running, 1 not).
- If you use `QA_DISPLAY` and Terminal is not running, start it and move its first window before the run: `open -g -a Terminal`, then `zsh "$SKILL_DIR/scripts/qa_place.sh" $(pgrep -xn Terminal)` once the window is up.

## After a run

Each helper call closes the Terminal window it opens, but a Terminal the run launched also opens a startup shell window, which stays. If Terminal was not running before the run, and its windows now are only helper windows (titles containing `qa-ax.`) and one shell at its prompt, quit it:

```bash
osascript -e 'tell application "Terminal" to get name of every window'
osascript -e 'tell application "Terminal" to quit'
```

Leave a Terminal that was running before the run, or that holds any other window, open. If Terminal answers slowly or helper calls time out, look for leftover helper windows before blaming the app.

## A background Codex driver

The safer default is for the orchestrator to run the checks in its own session, where its permission settings allow only the helper scripts and the read commands the packet lists.

A driver run as a background `codex exec` cannot work in Codex's default `read-only` sandbox, nor in `workspace-write`: `screencapture` fails inside Codex's sandbox, and also in the shell Codex escalates to when it asks for approval. No sandboxed Codex setting we have found lets the capture work. The working setup is:

```bash
RUN=~/qa-evidence/<change>/run-K
mkdir -p "$RUN"   # write the packet to "$RUN/packet.md"
cat "$SKILL_DIR/SKILL.md" "$SKILL_DIR/references/macos.md" "$RUN/packet.md" \
  | codex exec -m <driver-model> --skip-git-repo-check -s danger-full-access \
      -c approval_policy='"never"' -C "$PWD" \
      -o "$RUN/last.md" - > "$RUN/run.log" 2>&1
```

- `-s danger-full-access` turns Codex's sandbox off for the model's shell commands, which `screencapture` needs. It controls only the sandbox.
- `-c approval_policy='"never"'` stops Codex asking for approval. Nobody can answer an approval in a background run, so a run that asks is blocked from the action it asked about. (`codex exec` in Codex CLI 0.173.0 rejects the top-level `-a never` flag, so set the policy through `-c`.)
- Set both on this one command only, never in your Codex configuration defaults.
- `--skip-git-repo-check` lets it run outside a git repository; `-o` writes the final message to a file; `-` reads the skill text and packet from stdin, which closes when `cat` finishes.

**Warning.** With these two settings the driver can run any command your user account can, without asking anyone. The packet's safety limits are then the only boundary: keep them explicit and narrow (which app, which pid, which single message each check may send, which shell commands are allowed), and run on a machine or macOS user account that holds nothing the run must not touch. Codex's own documentation recommends `danger-full-access` only in a controlled environment, such as an isolated runner or container.
