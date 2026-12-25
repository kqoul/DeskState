# DeskState
# Disclamer
in a world full of talented programmers, i should warn that this was 100% made by codex, this is just a passion project and i hope this can help someone out!!
Made with luv by ihatekqoul and codex lmao <3


DeskState saves and restores named Windows desktop layouts. It uses a native WinUI 3 interface with an on-demand local window management engine. The target is Windows 10 (1809 or later) and Windows 11 x64. This early, unsigned build was tested on Windows 11.

![DeskState workspace list](docs/workspaces.png)

[Architecture](docs/architecture.md) · [Measurements](docs/performance.md) · [Contributing](CONTRIBUTING.md)

## Run

Extract **DeskState-win-x64.zip** and run **DeskState/DeskState.exe**. Keep the whole folder together. The archive includes the runtime files and the Engine subdirectory. Normal use requires no separate Python installation, background service or administrator privileges.

Version 1 workspace files remain compatible. If you previously ran the Qt build, exit it before switching. Recreate old desktop shortcuts and toggle startup off and back on if you enabled it previously. Old shortcuts can point to the previous executable.

## Workspaces

- Arrange your windows and select **Capture workspace** (Ctrl+N). Review the detected applications, titles and displays, clear any unwanted entries, enter a name and save.
- Choose **Restore** on a row. Cancel stops remaining work. Completed placements and programs already launched remain open. **Activity** lists individual results for up to 50 recent attempts.
- Select a workspace to edit its name, symbol, color and included windows. The pencil opens numeric position, size and state controls. Coordinates are absolute screen pixels and can be negative. Save edits before restoring. **Update from desktop** replaces the saved selection after review.
- **Add app** selects an executable. **Add folder** explicitly records a local Explorer folder. Standard captures omit folder locations.
- Right-click a row or open its actions menu for edit, duplicate, export, desktop shortcut and delete. Export creates a fresh JSON file in the chosen folder.
- Ctrl+F focuses search and Ctrl+R refreshes the library. Sort by last modification, name or most recent restore attempt.
- **Settings** controls appearance, tray mode, startup and Ctrl+Alt+D. The optional global shortcut brings the running window forward. With tray mode on, close hides the window. Right-click the notification icon to switch or quit.

![Native workspace editor](docs/details.png)

Both screenshots show the actual application with synthetic data. The preview draws saved geometry. DeskState never captures desktop pixels.

## Local data and trust

Workspaces live under `%LOCALAPPDATA%\DeskState\workspaces`. The last valid revision is backed up as .bak. To recover it, copy it to a separate directory, rename the copy to .json and import it. Deleting a workspace removes its local backup. History remains until displaced by later attempts. Preferences and recent results use `HKCU\Software\DeskState\DeskState`. Rotating logs are under the local DeskState directory.

Titles appear temporarily in capture review and are excluded from workspace JSON. No process command lines, document contents or browser sessions are captured. Paths may contain identifying information. Check exports and logs before sharing. Use **Import** for external files. Every imported restore requires review. Never copy untrusted files into the internal data directory. Only approve programs and folders you trust.

## Developer setup

Use Windows x64, PowerShell 7, .NET 10 SDK and 64-bit Python 3.12 or later. Local verification used SDK 10.0.201 and Python 3.14.3. Run from a clean checkout.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe -m tests.native_smoke
.\build.ps1 -DebugUI
.\build.ps1
.\.venv\Scripts\python.exe -m tests.package_smoke
```

The debug script bundles the engine and exercises capture and restore on a private Windows desktop. Run interactive tests on a disposable account with default settings. Release packaging creates `dist\DeskState` and `dist\DeskState-win-x64.zip`. The package smoke test extracts that ZIP and checks resources and startup. Hosted CI requires a Windows session capable of creating a test desktop. The workflow tests Python 3.12 and 3.14, builds the archive and attaches it to a release on version tags.

The C# project pins [Windows App SDK 2.7.2](https://www.nuget.org/packages/Microsoft.WindowsAppSDK/2.7.2), [MVVM Toolkit 8.4.2](https://www.nuget.org/packages/CommunityToolkit.Mvvm/8.4.2) and Windows SDK BuildTools 10.0.28000.3231. The SDK can include transitive browser runtime components. DeskState renders its UI entirely in XAML and native controls. The on-demand engine uses pywin32 and psutil, packaged with PyInstaller. See requirements-build.txt for the Python build pins.

## Optional CLI

Run `.\.venv\Scripts\python.exe -m pip install -e .` and activate the virtual environment. The console command is installed separately from the GUI archive.

```powershell
deskstate capture development
deskstate list
deskstate info development
deskstate restore development
deskstate export development development.json
deskstate import development.json
deskstate delete development
```

Use the full workspace ID if names overlap. CLI capture offers numbered exclusions. CLI export requires a new file and defaults to an ID-based filename.

## Limitations and roadmap

Identical windows can be ambiguous. The engine reuses matching windows and limits generic launches per executable. It can skip elevated, borderless, hidden or owned windows. Apps may change geometry, reject a requested state or appear after the eight-second wait. Explorer tabs can share a handle. Layouts do not recover process memory, unsaved documents or arbitrary application sessions. Each file supports up to 512 windows, 64 monitors and 2 MB. Previews show normal bounds.

Next steps include hands-on Windows 10, mixed-DPI, high-contrast and screen-reader testing, broader shell integration coverage, large-library profiling and keyboard-accessible drag/resize editing. Future adapters need reliable launch and identity checks.

DeskState source is [MIT licensed](LICENSE). Bundled dependencies retain their respective licenses.
