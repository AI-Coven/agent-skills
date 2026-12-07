// Prints the QA display's usable area as "left top width height", in the
// top-left coordinates AppleScript uses for window positions. The QA display
// is the one named in QA_DISPLAY (its name in System Settings >
// Displays). Prints nothing when the variable is unset or no attached display
// has that name, so callers leave windows where macOS puts them.
// Usage: swift qa_display.swift  (macOS only)
import AppKit

guard let name = ProcessInfo.processInfo.environment["QA_DISPLAY"], !name.isEmpty,
      let screen = NSScreen.screens.first(where: { $0.localizedName == name }),
      let primary = NSScreen.screens.first else {
    exit(0)
}
let area = screen.visibleFrame
// AppKit measures y up from the bottom of the primary display; AppleScript
// measures it down from the top.
let top = primary.frame.maxY - area.maxY
print(Int(area.minX), Int(top), Int(area.width), Int(area.height))
