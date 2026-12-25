# How DeskState works

## Phase 1 · Capture and storage

native.scan enumerates top-level HWNDs and caches executable lookups per process for one scan. Only the window class, executable, screen-space normal rectangle, display device and show state survive capture. The executable supplies the display name and icon on demand. Window handles stay in memory. store.save validates version 1, backs up the last valid JSON and replaces the file using a flushed temporary file in the same directory.

The first engine consumes each matching handle once. The initial three unittest cases cover reuse, rejection of extra arguments and recovery of the previous revision. Native behavior requires Windows testing.

## Phase 2 · Placement

The engine chooses an unused same-path, same-class window, preferring its original display and nearest geometry. It scales rectangles against monitor work areas and clamps relocated windows onto the replacement display. A first missing executable gets one launch attempt, followed by a bounded search. Extra missing windows are skipped to avoid duplicate launches. The backend rechecks identity before moving and verifies the resulting state and bounds. Per-item errors become summary rows.

## Phase 3 · Qt

Main owns navigation and lifecycle. Job moves enumeration and restore waits onto a QThread. Only the GUI thread paints or changes widgets. Editor takes a draft, so Cancel leaves storage untouched. Preview fits the union of display rectangles into a viewport, maps normal bounds into it and paints from back to front. Inspect lists every window even if completely covered. Icons resolve locally via a bounded cache. Imported cards avoid looking up untrusted paths.

Run the offscreen tests with DESKSTATE_SHOTS=1 to regenerate the two gallery images using synthetic layouts. The separate native smoke test creates an invisible Win32 desktop and targets only its own disposable child.

## Phase 4 · Management

Library gives imports a new identifier and forces review regardless of the trust flag in the source. Copies preserve that flag. The GUI and CLI both request approval again on each restore. Export only creates new files outside the data directory. Treat the current user account and internal storage as trusted. Never place downloaded files directly there.

The editor changes a deep copy. Executables added manually use a wildcard window class and still require an exact executable match. The saved monitor follows the largest overlap with edited screen coordinates. Shortcuts pass only generated IDs. Tray, login and hotkey options are off by default.

## Phase 5 · Adapters and distribution

adapters.adapter selects the default executable-only strategy or a typed Explorer folder. Explorer checks the Shell window handle and folder before placement. Only the system Explorer path can receive a folder option. Folder parameters come from deliberate selection or a reviewed import. A new adapter needs validation, an argument list, reliable identity checks, user-visible review and tests. Avoid process argument scraping.

The release workflow builds a windowed executable with PyInstaller after testing. See performance.md for measurements. The local Windows 11 run passed 16 automated tests, four isolated state transitions and a packaged GUI open/close check. CI and other Windows versions remain unverified.
