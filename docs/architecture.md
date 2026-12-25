# How DeskState works

## Phase 1 · Capture and storage

native.scan enumerates top-level HWNDs and caches executable lookups per process for one scan. Only the window class, executable, screen-space normal rectangle, display device and show state survive capture. The executable supplies the display name and icon on demand. Window handles stay in memory. store.save validates version 1, backs up the last valid JSON and replaces the file using a flushed temporary file in the same directory.

The first engine consumes each matching handle once. The initial three unittest cases cover reuse, rejection of extra arguments and recovery of the previous revision. Native behavior requires Windows testing.

## Phase 2 · Placement

The engine chooses an unused same-path, same-class window, preferring its original display and nearest geometry. It scales rectangles against monitor work areas and clamps relocated windows onto the replacement display. A first missing executable gets one launch attempt, followed by a bounded search. Extra missing windows are skipped to avoid duplicate launches. The backend rechecks identity before moving and verifies the resulting state and bounds. Per-item errors become summary rows.
