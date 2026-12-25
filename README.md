# DeskState

Save a named layout of Windows applications and restore their window positions later. DeskState runs locally on demand. Its target is Windows 10 and 11 x64 with a standard user account. Version 0.1.0 is an early build tested locally on Windows 11.

![DeskState in dark mode with four sample layouts](docs/Dark.png)

[Light appearance](docs/Light.png) · [Architecture](docs/architecture.md) · [Measurements](docs/performance.md) · [Contributing](CONTRIBUTING.md)

These images come from the actual Qt interface using synthetic workspace data. The cards draw rectangles and icons. DeskState never takes a screenshot of the desktop.

## Start here

If you have the Windows build, run **DeskState.exe** from a permanent folder. The current build is unsigned. To run from source, install 64-bit Python 3.12 or newer, open PowerShell in the checkout and run

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\python.exe -m deskstate
```

1. Arrange your windows and choose **Capture Current Desktop**. Give the layout a name such as Development, Gaming, School or Productivity.
2. Uncheck anything to omit. Select a row and choose **Edit position** for numeric screen coordinates and window state. Negative coordinates work for displays to the left or above the primary display.
3. Choose a short icon or emoji and an accent color. **Save workspace** commits the draft.
4. Choose **Restore** to reuse windows or start missing apps. Check **Activity** for the most recent 50 results. Unrelated apps remain open.
5. **Inspect** lets you rename, edit, deselect or add programs. **Add folder** explicitly includes a local Explorer directory. Regular captures omit folder locations. The card menu offers recapture, duplication, export, desktop shortcut and deletion.

Use **Workspaces** to search by name, sort and import. **Settings** offers system, light and dark themes. Tray mode, startup and Ctrl+Alt+D are off by default. With tray mode on, closing the window hides it. Right-click the tray icon to switch layouts or quit. The global shortcut shows DeskState while it is running. Disable startup before moving or deleting the program.

## Command line

Use the source installation's console command. The standalone GUI build has no console. With the virtual environment activated, try

```powershell
deskstate capture development
deskstate list
deskstate info development
deskstate restore development
deskstate export development development.json
deskstate import development.json
deskstate delete development
```

Capture shows a numbered review before saving. Names are case insensitive. Use the full ID from list when names overlap. Export requires a new file and defaults to the ID plus .json. Import creates a separate workspace. A failed operation returns a nonzero status.

## Data and trust

- Versioned JSON lives in `%LOCALAPPDATA%\DeskState\workspaces`. Each replacement backs up the previous valid revision as .bak. To recover a backup, copy it to a new .json file outside the data directory and import it. Delete removes both local versions. Export before deleting if needed.
- Settings and recent results use the current user's Qt settings under `HKEY_CURRENT_USER\Software\DeskState\DeskState`. Rotating diagnostic logs live in the local data directory. Deleting a workspace does not erase its recent results.
- Workspace files contain executable paths, window classes, geometry, timestamps, monitor identifiers, names and any explicitly chosen folder. Paths can identify you. Review exports before sharing. The capture engine does not read command lines, document contents, browser sessions or window title text.
- Use **Import** for external JSON. Imports are validated, assigned fresh IDs and require approval on every restore. Only approve paths you independently trust. Local storage is trusted, so never copy someone else's file directly into it. No general-purpose argument field or shell command is accepted.
- No background service, cloud account, driver, shell replacement or administrator rights are required. The app uses PySide6 Essentials, pywin32 and psutil. No Chromium engine is bundled.

## Limits of this build

This restores window layout. It cannot recover unsaved data, process memory, tabs or arbitrary application sessions. Multiple windows sharing an executable and class can be ambiguous. The engine prefers reuse and skips additional unmatched windows after a generic launch attempt. It may skip borderless games, owned dialogs, virtual desktop windows and elevated apps. Apps can override placement or open after the eight-second wait. Windows display identifiers can change after docking. Previews show normal bounds even for minimized and maximized windows.

Explorer folder matching is best effort through Shell automation. Tabs and virtual folders may not expose a unique handle. Only explicitly chosen fixed-drive paths are supported. The editor uses numeric placement. Workspaces have no fixed count limit, though a single file is capped at 2 MB, 512 windows and 64 displays.

Windows 10, mixed-DPI physical monitor changes, live Explorer folder activation, hotkey conflicts, tray and login shortcuts still need hands-on compatibility testing. Automated matching and malformed input tests supplement the isolated Windows smoke test.

## Test and package

For the pinned build use a fresh checkout with CPython 3.14.3 x64. The script tests before building. It produces a single unsigned executable. The procedure pins tool versions and does not promise byte-identical builds.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe -m tests.native_smoke
.\build.ps1
.\.venv\Scripts\python.exe -m tests.package_smoke
```

The native test needs permission to create a private desktop. Run the package check with default settings on a disposable Windows account. To regenerate screenshots, set `$env:QT_QPA_PLATFORM='windows'` and `$env:DESKSTATE_SHOTS='1'` before running the UI tests. CI tests Python 3.12 and 3.14 and packages on Windows. A version tag triggers a release job after successful checks.

## Roadmap

1. Verify Windows 10, mixed DPI, Explorer tabs and suspend/resume behavior on more configurations. Profile Qt memory and large libraries.
2. Add keyboard-accessible drag and resize controls, improved monitor identification and conflict handling for concurrent edits.
3. Evaluate opt-in project and terminal adapters using stable launch options. Expand application support only with reliable matching and privacy tests.

DeskState source is [MIT licensed](LICENSE). Bundled dependencies retain their respective licenses.
