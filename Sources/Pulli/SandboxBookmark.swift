import Foundation

/// Security-scoped bookmarks for the folders the user chose: the App Sandbox lets Pulli write
/// nowhere else, not even Downloads.
@MainActor
final class SandboxBookmark {
    static let shared = SandboxBookmark()
    private var activeURLs: [String: (url: URL, count: Int)] = [:]
    private let defaults = UserDefaults.standard
    private let keyPrefix = "bookmark:"

    /// Resolves and stores a security-scoped bookmark for a user-selected URL.
    func saveBookmark(for url: URL) {
        guard let data = try? url.bookmarkData(
            options: .withSecurityScope,
            includingResourceValuesForKeys: nil,
            relativeTo: nil
        ) else { return }
        defaults.set(data, forKey: keyPrefix + url.path)
    }

    /// Whether the user chose this folder (so Pulli may write to it).
    func hasBookmark(for path: String) -> Bool {
        defaults.data(forKey: keyPrefix + path) != nil
    }

    /// Starts accessing the security-scoped bookmark for `path`.
    /// Returns true if access was successfully started.
    @discardableResult
    func startAccessing(path: String) -> Bool {
        if let existing = activeURLs[path] {
            activeURLs[path] = (existing.url, existing.count + 1)
            return true
        }
        guard let data = defaults.data(forKey: keyPrefix + path) else { return false }
        var isStale = false
        guard let url = try? URL(
            resolvingBookmarkData: data,
            options: .withSecurityScope,
            relativeTo: nil,
            bookmarkDataIsStale: &isStale
        ) else { return false }

        if isStale {
            saveBookmark(for: url)
        }
        guard url.startAccessingSecurityScopedResource() else { return false }
        activeURLs[path] = (url, 1)
        return true
    }

    /// Stops accessing the security-scoped resource when finished.
    func stopAccessing(path: String) {
        guard let existing = activeURLs[path] else { return }
        if existing.count > 1 {
            activeURLs[path] = (existing.url, existing.count - 1)
        } else {
            existing.url.stopAccessingSecurityScopedResource()
            activeURLs.removeValue(forKey: path)
        }
    }
}
