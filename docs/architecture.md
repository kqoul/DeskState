# DeskState architecture

## Native shell

The unpackaged x64 application in src/DeskState uses WinUI 3, C# and XAML. App creates one MainWindow. The title bar and NavigationView handle native window and keyboard behavior. System backdrop support is checked before requesting Mica. Standard controls supply focus visuals, accessible labels and system theme resources.

- Models/Workspace.cs maps version 1 fields. JsonIgnore keeps capture titles, inclusion flags, presentation text and trust hints out of saved JSON.
- ViewModels/LibraryViewModel.cs uses CommunityToolkit.Mvvm for observable state, filtering and sorting. It records up to 50 restore attempts in the existing per-user settings key. A last-restored time describes an attempt, including partial results.
- MainWindow owns navigation, focus, messages and operation lifetime. WorkspaceActions handles file pickers, capture review and confirmations. Views/Editor edits a copy. Restore from details applies the saved version. Save changes first to apply edits.
- Views/Diagram maps physical monitor rectangles into a common logical canvas, including negative offsets. It draws normal bounds with a separate outline per display. Minimized windows use a lighter fill. Views/WindowList resolves executable icons on demand for realized rows. Imported entries retain a generic icon to avoid resolving untrusted paths.
- Interop contains the native Shell icon, hotkey, tray and shortcut boundaries. The Windows Shell provides icons. Handles and drawing surfaces are released after copying pixels. There is no browser control or Qt UI.
- Services/Engine.cs launches a worker with redirected UTF-8 pipes for one operation. This keeps Python out of the idle process. Startup has the cost of a fresh process per operation. A failure returns to the native InfoBar. Structured UI diagnostics record operation, exception class, HRESULT and stack.

## Compatibility and worker contract

The migration retained the tested Python code for validation, atomic writes, window enumeration, matching, placement and Explorer folder identity. The independently installed CLI uses the same modules. No file migration is required.

The parent writes a JSON line with an operation and, where needed, a typed workspace, path and approval flag. The worker streams progress messages with step and text, then emits a final result or error. Titles travel only in a separate capture array. Cancellation writes another line. The worker checks the pipe before launching, while waiting and before moving windows. In-progress native calls can finish. Remaining items are marked skipped. A broken pipe signals cancellation.

The worker validates every document. Import always creates a fresh ID and sets imported. Edits refuse stale modification timestamps and preserve the previous import flag. Import approval lasts one restore. The internal directory is trusted. Export creates a new file outside that directory. The previous valid JSON revision is backed up before atomic replacement. Concurrent processes still have a race between checking and replacing a file.

## Window management

native.scan enumerates unowned visible windows and filters cloaked, hung, tool and shell windows. It caches process paths per scan. The saved normal rectangle uses physical screen coordinates. The engine accounts for work-area offsets and remaps positions proportionally after display changes. Manually added applications use a wildcard class and still require an executable match.

restore chooses unused windows by executable, class, display and distance. The backend rechecks identity before placement and verifies the result. One generic launch per executable is attempted with bounded waiting. The optional Explorer adapter accepts explicitly selected local folders and compares Shell window handles with folder paths. New adapters need a typed parameter schema, review text, identity checks and malformed-input tests.

## Verification

The Python suite exercises v1 persistence, geometry, matching, partial failure, import approval, stale edits, cancellation and title privacy. tests.native_smoke tests placement on a private desktop. tests.desktop_test starts a separate desktop, a disposable child and a PowerShell UI Automation client. It exercises the compiled debug UI and bundled worker. Only a single captured Static-class fixture is eligible for restore. Debug test settings are isolated under the Tests registry subkey. tests.package_smoke extracts the release archive, checks resources and opens and closes its executable.

The distribution target explicitly copies XBF and PRI resources after publish. These files were present in normal build output but absent from the first publish. The release artifact must include the entire directory.
