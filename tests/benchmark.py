"""Run from a source installation on Windows. Uses isolated sample data."""
from time import perf_counter
start = perf_counter()
from tests.test_ui import Interface, app
from PySide6.QtTest import QTest
from deskstate import store
from tests.test_core import sample
import psutil

fixture = Interface()
fixture.setUp()
for i in range(4):
    store.save(dict(sample(), name=f"Sample {i}"))
window = fixture.window
window.refresh()
window.show()
app.processEvents()
print(f"Source startup to first event pass: {1000*(perf_counter()-start):.1f} ms")
QTest.qWait(1500)
proc = psutil.Process()
proc.cpu_percent()
from PySide6.QtCore import QTimer
QTimer.singleShot(5000, app.quit)
app.exec()
print(f"5 s CPU (one logical core): {proc.cpu_percent()}%")
print(f"Working set: {proc.memory_info().rss/2**20:.1f} MiB")
fixture.doCleanups()
