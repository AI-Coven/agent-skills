#!/bin/zsh
# Moves every window of one process onto the QA display (see qa_display.swift),
# shrinking any resizable window wider or taller than it. Does nothing when no
# QA display is set or attached. Needs Accessibility permission for the caller.
# Usage: zsh qa_place.sh <pid>  (macOS only)
[[ $1 == <-> ]] || { echo "usage: qa_place.sh <pid>" >&2; exit 2 }
AREA=($(swift ${0:A:h}/qa_display.swift))
(( ${#AREA} == 4 )) || exit 0
osascript -e "tell application \"System Events\"
    repeat with w in (every window of (first process whose unix id is $1))
        set {ww, wh} to size of w
        if ww > $AREA[3] - 40 or wh > $AREA[4] - 40 then
            if ww > $AREA[3] - 40 then set ww to $AREA[3] - 40
            if wh > $AREA[4] - 40 then set wh to $AREA[4] - 40
            -- A window with a fixed size keeps it and is still moved.
            try
                set size of w to {ww, wh}
            end try
        end if
        set position of w to {$AREA[1] + 20, $AREA[2] + 20}
    end repeat
end tell" >/dev/null
