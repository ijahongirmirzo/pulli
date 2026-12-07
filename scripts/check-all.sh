#!/usr/bin/env bash
# Runs every gate (vendored libraries, build, tests, no long dashes, design backup) in order and prints one line per gate:
#   1. Vendored libraries (libusb + libmtp in Vendor/out; built if missing)
#   2. Swift build
#   3. Package tests (scripts/test.sh, one test at a time like CI)
#   4. FinderLocations package tests
#   5. No long dashes in the repo's own text
#   6. Design backup matches OpenDesign (skipped with a warning when OpenDesign is unreachable)
# Exits non-zero on the first failing gate, after printing its last 40 lines of output.
#
# Usage (from anywhere): scripts/check-all.sh
# The App Store edition (branch appstore, worktree ../pulli-appstore) has its own run:
#   cd ../pulli-appstore && scripts/test.sh && scripts/make-appstore.sh --dev
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

summary=()
log="$(mktemp -t pulli-check-XXXXXX)"
trap 'rm -f "$log"' EXIT

finish() {
    echo
    echo "Summary:"
    for line in "${summary[@]}"; do echo "  $line"; done
}

gate() {
    local name="$1"; shift
    echo "==> $name"
    local start; start=$(date +%s)
    if "$@" >"$log" 2>&1; then
        local detail=""
        detail="$(count_tests)"
        summary+=("[PASS] $name${detail:+ ($detail)} in $(( $(date +%s) - start ))s")
    else
        local status=$?
        tail -n 40 "$log"
        summary+=("[FAIL] $name (exit $status)")
        finish
        exit "$status"
    fi
}

# Adds up "Test run with N tests" lines from Swift Testing, if any.
count_tests() {
    awk '/Test run with [0-9]+ tests? .*passed/ { for (i = 1; i <= NF; i++) if ($i == "with") n += $(i + 1) }
         END { if (n) print n " tests" }' "$log"
}

vendor() {
    if [[ -f Vendor/out/lib/libmtp.9.dylib && -f Vendor/out/lib/libusb-1.0.0.dylib ]]; then
        echo "Vendor/out is present"
    else
        Vendor/build-deps.sh
    fi
}

no_long_dashes() {
    # Verbatim third-party texts and already-published release notes keep their dashes.
    local hits
    hits="$(git ls-files -z | grep -zv -E '^(LICENSE|appcast\.xml|THIRD_PARTY_NOTICES\.md|NOTICE|Packages/FinderLocations/(LICENSE|NOTICE)|Vendor/)' \
        | xargs -0 grep -lI $'\xe2\x80\x94\|\xe2\x80\x93' 2>/dev/null || true)"
    if [[ -n "$hits" ]]; then
        echo "Long dashes (use a plain hyphen) in:"; echo "$hits"; return 1
    fi
    echo "no long dashes"
}

design_backup() {
    local url="${OPENDESIGN_URL:-}"
    if [ -z "$url" ] && [ -f .opendesign-url ]; then url=$(head -1 .opendesign-url); fi
    if [ -z "$url" ]; then
        echo "OPENDESIGN_URL is not set and there is no .opendesign-url; skipped"
        summary+=("[WARN] Design backup not checked: no OpenDesign address")
        return 0
    fi
    if ! curl -s -m 8 -o /dev/null "$url/"; then
        echo "OpenDesign is not reachable (Tailscale off?); skipped"
        summary+=("[WARN] Design backup not checked: OpenDesign unreachable")
        return 0
    fi
    python3 scripts/backup-opendesign.py --check
}

gate "Vendored libraries" vendor
gate "Swift build" swift build
gate "Package tests" scripts/test.sh --no-parallel
gate "FinderLocations tests" swift test --package-path Packages/FinderLocations
gate "No long dashes" no_long_dashes
gate "Design backup" design_backup
finish
