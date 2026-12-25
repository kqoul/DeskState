# WinUI performance observations

Local Windows 11 x64 release build with three synthetic layouts. The application was started twice. The table gives the time to detect a titled main window, then the process working set and CPU sample after settling on the specified page.

| Page | Window detected | Working set | CPU over five seconds |
| --- | ---: | ---: | ---: |
| Workspaces | 660 ms | 139.0 MiB | 0.0% |
| Details, three icons loaded | 501 ms | 154.7 MiB | 0.0% |

These are observations from one machine. The stopwatch starts before launching DeskState.exe. The harness checks the window handle and title every 100 ms, so this is not a measure of full readiness. The second run navigates to Details after startup. Working set includes shared pages. CPU is the process CPU time delta divided by five seconds, relative to one logical core. Zero means no measurable change during this short interval. The temporary worker has exited by sampling time, so these figures exclude peak launch and restore memory.

For a similar run use PowerShell 7 with the packaged build and run `./tests/measure.ps1` followed by `./tests/measure.ps1 -Details` on an isolated test account.

A separate private-desktop run of `python -m tests.native_smoke` measured 31.6 ms for normal placement, 73.9 ms maximized, 125.1 ms minimized and 72.9 ms back to normal. These times include discovery and placement verification for one disposable window. They exclude process startup, GUI work and opening third-party applications.
