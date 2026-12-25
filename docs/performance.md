# Local measurements

These are individual development observations on Windows 11 x64 with Python 3.14.3 and PySide6 Essentials 6.12.1. They are not targets or guarantees.

| Source run with four sample cards | First event pass | Working set | CPU over roughly five seconds |
| --- | ---: | ---: | ---: |
| While packaging | 2305.9 ms | 94.0 MiB | 0.3% |
| After packaging | 1776.8 ms | 154.9 MiB | 0.0% |

Run `$env:QT_QPA_PLATFORM='windows'` and `python -m tests.benchmark` from the activated build environment. The timer includes module imports, temporary settings and fixture setup. It starts after the interpreter launches and excludes single-file extraction. The process event loop runs during sampling. CPU is relative to one logical processor and rounded. A zero reading is below measurement resolution. Memory includes shared pages and the test harness. Collect repeated cold and warm samples before drawing conclusions.

One private-desktop run of `python -m tests.native_smoke` reused a disposable native window. The four restore calls took 26.8 ms normal, 74.2 ms maximized, 127.4 ms minimized and 73.0 ms back to normal. These include enumeration and verification and exclude application startup. A test backend limits discovery to the fixture process. These figures do not measure large desktops or launching third-party programs.
