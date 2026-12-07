// Reads or presses one app's live accessibility tree for QA.
//   dump <pid> [filter]   one line per element with an identifier, or per menu
//                         item, menu bar item, button, pop-up button, menu
//                         button, text area or checkbox: role, id, title,
//                         desc (spoken label), value, enabled, selected, mark
//                         (menu checkmark), help. Only lines containing filter.
//   press <pid> <target>  target is a menu path ("File>New Window"), an
//                         identifier ("id:send-button"; a menu button opens
//                         its menu), or an open menu's item ("title:Large").
// The calling process must be trusted for Accessibility; run it through
// qa_ax.sh when the shell itself isn't. macOS only.
import ApplicationServices
import Foundation

let args = CommandLine.arguments
guard args.count >= 3, ["dump", "press"].contains(args[1]), let pid = Int32(args[2]),
      args[1] == "dump" || args.count == 4 else {
    print("usage: qa_ax.swift dump <pid> [filter] | press <pid> <Menu>Item | id:identifier | title:menu item>")
    exit(2)
}
guard AXIsProcessTrusted() else {
    print("error: this process is not trusted for Accessibility")
    exit(3)
}
let app = AXUIElementCreateApplication(pid)

func attr(_ element: AXUIElement, _ name: String) -> Any? {
    var value: CFTypeRef?
    return AXUIElementCopyAttributeValue(element, name as CFString, &value) == .success ? value : nil
}
func text(_ element: AXUIElement, _ name: String) -> String? {
    guard let value = attr(element, name) else { return nil }
    if let string = value as? String { return string.isEmpty ? nil : string }
    if let number = value as? NSNumber { return number.stringValue }
    if let attributed = value as? NSAttributedString { return attributed.string.isEmpty ? nil : attributed.string }
    if CFGetTypeID(value as CFTypeRef) == AXUIElementGetTypeID() { return nil }
    return String(describing: value)
}
func children(_ element: AXUIElement) -> [AXUIElement] {
    (attr(element, kAXChildrenAttribute) as? [AXUIElement]) ?? []
}
func find(_ element: AXUIElement, depth: Int = 0, _ match: (AXUIElement) -> Bool) -> AXUIElement? {
    if match(element) { return element }
    guard depth < 60 else { return nil }
    for child in children(element) {
        if let found = find(child, depth: depth + 1, match) { return found }
    }
    return nil
}

if args[1] == "dump" {
    // A wrong pid or an unresponsive app must not pass as an empty tree.
    guard attr(app, kAXChildrenAttribute) != nil else {
        print("error: the accessibility tree of pid \(pid) could not be read")
        exit(4)
    }
    let filter = args.count > 3 ? args[3] : nil
    let listed: Set<String> = ["AXMenuItem", "AXMenuBarItem", "AXButton", "AXTextArea", "AXPopUpButton", "AXMenuButton", "AXCheckBox"]
    var visited = 0
    func walk(_ element: AXUIElement, depth: Int) {
        guard depth < 60, visited < 5000 else { return }
        visited += 1
        let role = text(element, kAXRoleAttribute) ?? "?"
        let identifier = text(element, "AXIdentifier")
        if identifier != nil || listed.contains(role) {
            let fields: [(String, String?)] = [
                ("id", identifier), ("title", text(element, kAXTitleAttribute)),
                ("desc", text(element, kAXDescriptionAttribute)), ("value", text(element, kAXValueAttribute)),
                ("enabled", text(element, kAXEnabledAttribute)), ("selected", text(element, kAXSelectedAttribute)),
                ("mark", text(element, "AXMenuItemMarkChar")), ("help", text(element, kAXHelpAttribute)),
            ]
            // One physical line per element, even for multi-line values.
            let line = role + " " + fields.compactMap { key, value in
                value.map { "\(key)=\"\($0.replacingOccurrences(of: "\n", with: "\\n"))\"" }
            }.joined(separator: " ")
            if filter.map(line.contains) ?? true { print(line) }
        }
        for child in children(element) { walk(child, depth: depth + 1) }
    }
    walk(app, depth: 0)
    exit(0)
}

let target = args[3]
let element: AXUIElement?
if target.hasPrefix("title:") {
    let title = String(target.dropFirst(6))
    element = find(app) {
        (attr($0, kAXRoleAttribute) as? String) == "AXMenuItem" && (attr($0, kAXTitleAttribute) as? String) == title
    }
} else if target.hasPrefix("id:") {
    let identifier = String(target.dropFirst(3))
    element = find(app) { (attr($0, "AXIdentifier") as? String) == identifier }
} else {
    guard let bar = attr(app, kAXMenuBarAttribute) else { print("error: no menu bar"); exit(4) }
    var current = bar as! AXUIElement
    for title in target.split(separator: ">").map(String.init) {
        // Only this level's items: a bar item or menu item holds its items in an AXMenu child.
        let level = children(current).flatMap { (attr($0, kAXRoleAttribute) as? String) == "AXMenu" ? children($0) : [$0] }
        guard let next = level.first(where: { (attr($0, kAXTitleAttribute) as? String) == title }) else {
            print("error: menu title not found: \(title)")
            exit(4)
        }
        current = next
    }
    element = current
}
guard let element else { print("error: element not found: \(target)"); exit(4) }
// A SwiftUI Menu is an AXMenuButton; AXPress doesn't open it, AXShowMenu does.
let action = (attr(element, kAXRoleAttribute) as? String) == "AXMenuButton" ? kAXShowMenuAction : kAXPressAction
let result = AXUIElementPerformAction(element, action as CFString)
print(result == .success ? "pressed \(target)" : "error: press failed (\(result.rawValue)) for \(target)")
exit(result == .success ? 0 : 5)
