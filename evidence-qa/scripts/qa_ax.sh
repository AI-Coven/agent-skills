#!/bin/zsh
# Runs qa_ax.swift (next to this script) through Terminal, the process given Accessibility
# permission for QA, prints its output and exits with its status. Terminal
# opens in the background, the window it opens goes to the QA display when
# one is set (see qa_display.swift), and it is closed on the way out.
# Usage: zsh qa_ax.sh dump <pid> [filter] | press <pid> <target>  (macOS only)
HELPER=${0:A:h}/qa_ax.swift
DIR=$(mktemp -d /tmp/qa-ax.XXXXXX) || exit 1

# Closes this call's Terminal window once its shell has exited. Closing it
# earlier would ask to terminate the running shell and leave the window open.
# A window that is gone, or that Terminal still lists without tabs after
# closing it, needs nothing more.
close_window() {
    osascript -e "tell application \"Terminal\"
        repeat 25 times
            try
                set w to first window whose name contains \"${DIR:t}\"
                if not (busy of tab 1 of w) then
                    close w
                    exit repeat
                end if
            on error
                exit repeat
            end try
            delay 0.2
        end repeat
    end tell" >/dev/null 2>&1
}
trap 'close_window; rm -rf $DIR' EXIT
ARGS=""
for a in "$@"; do ARGS="$ARGS ${(q)a}"; done
print -r -- "#!/bin/zsh
swift ${(q)HELPER}$ARGS > $DIR/out 2>&1 &
echo \$! > $DIR/pid
wait \$!
echo \$? > $DIR/status.tmp; mv $DIR/status.tmp $DIR/status; exit" > $DIR/run.command
chmod +x $DIR/run.command
AREA=($(swift ${0:A:h}/qa_display.swift))
open -g -a Terminal $DIR/run.command
# Move this call's window onto the QA display, when one is set, through
# Terminal's own scripting, which needs no Accessibility permission.
if (( ${#AREA} == 4 )); then
    osascript -e "tell application \"Terminal\"
        repeat 25 times
            try
                set position of (first window whose name contains \"${DIR:t}\") to {$AREA[1] + 20, $AREA[2] + 20}
                exit repeat
            end try
            delay 0.2
        end repeat
    end tell" >/dev/null 2>&1
fi
for i in {1..120}; do [[ -f $DIR/status ]] && break; sleep 0.5; done
if [[ ! -f $DIR/status ]]; then
    # Stop the run so a late press can't land after the caller gave up.
    if [[ -f $DIR/pid ]]; then
        pkill -P $(<$DIR/pid) 2>/dev/null
        kill $(<$DIR/pid) 2>/dev/null
    fi
    echo "error: qa_ax.swift did not finish within 60 s and was stopped; a press may or may not have taken effect, so dump the state before retrying"
    exit 1
fi
cat $DIR/out
exit $(<$DIR/status)
