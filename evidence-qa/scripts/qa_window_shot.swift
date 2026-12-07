// Full-resolution QA screenshot of one app's frontmost window area.
// Captures the on-screen rectangle of the window, so menus and popovers
// drawn over it are included. Usage: swift qa_window_shot.swift <pid> <out.png>  (macOS only)
import CoreGraphics
import Foundation

let args = CommandLine.arguments
guard args.count == 3, let pid = Int32(args[1]) else {
    FileHandle.standardError.write("usage: qa_window_shot.swift <pid> <out.png>\n".data(using: .utf8)!)
    exit(2)
}
let windows = CGWindowListCopyWindowInfo([.optionOnScreenOnly, .excludeDesktopElements], kCGNullWindowID) as? [[String: Any]] ?? []
// Front-to-back order; skip small auxiliary windows (e.g. a 66x20 indicator),
// so the frontmost real window wins -- a sheet when one is open.
let appWindows = windows.filter {
    guard ($0[kCGWindowOwnerPID as String] as? Int32) == pid,
          ($0[kCGWindowLayer as String] as? Int) == 0,
          let b = $0[kCGWindowBounds as String] as? [String: CGFloat] else { return false }
    return (b["Width"] ?? 0) >= 200 && (b["Height"] ?? 0) >= 200
}
guard let window = appWindows.first,
      let bounds = window[kCGWindowBounds as String] as? [String: CGFloat] else {
    FileHandle.standardError.write("no on-screen window for pid \(pid)\n".data(using: .utf8)!)
    exit(1)
}
let target = CGRect(x: bounds["X"]!, y: bounds["Y"]!, width: bounds["Width"]!, height: bounds["Height"]!)
// screencapture -R takes every visible pixel in the rectangle. Refuse when
// another app's window sits above the target and overlaps it, so its content
// (e.g. a notification) never lands in QA evidence.
for other in windows {
    if (other[kCGWindowNumber as String] as? Int) == (window[kCGWindowNumber as String] as? Int) { break }
    // Codex's own pointer overlay is not foreign content.
    let isCodexCursor = (other[kCGWindowOwnerName as String] as? String) == "ChatGPT Computer Use"
        && (other[kCGWindowName as String] as? String) == "Software Cursor"
    guard (other[kCGWindowOwnerPID as String] as? Int32) != pid,
          !isCodexCursor,
          ((other[kCGWindowAlpha as String] as? Double) ?? 1) > 0,
          let b = other[kCGWindowBounds as String] as? [String: CGFloat] else { continue }
    let frame = CGRect(x: b["X"] ?? 0, y: b["Y"] ?? 0, width: b["Width"] ?? 0, height: b["Height"] ?? 0)
    if frame.intersects(target) {
        let owner = other[kCGWindowOwnerName as String] as? String ?? "unknown"
        FileHandle.standardError.write("another app's window (\(owner)) overlaps the target; not capturing\n".data(using: .utf8)!)
        exit(3)
    }
}
let rect = "\(Int(target.minX)),\(Int(target.minY)),\(Int(target.width)),\(Int(target.height))"
let task = Process()
task.executableURL = URL(fileURLWithPath: "/usr/sbin/screencapture")
task.arguments = ["-x", "-R", rect, args[2]]
try task.run()
task.waitUntilExit()
print("\(args[2]) rect=\(rect) status=\(task.terminationStatus)")
exit(task.terminationStatus)
