"""Verify server admission, measured worker limits and bounded exports."""

import subprocess
import sys
from time import monotonic, sleep

import pytest

pytest.importorskip("psutil")
from app import resources


def test_saturated_solver_pool_rejects_without_launching(monkeypatch):
    slots = resources.BoundedSemaphore(resources.SOLVER_SLOTS)
    monkeypatch.setattr(resources, "_SOLVERS", slots)
    for _ in range(resources.SOLVER_SLOTS):
        assert slots.acquire(blocking=False)
    with pytest.raises(resources.ResourceLimitError, match="slots are busy"):
        resources.run_solver("airfoil", {})


@pytest.mark.parametrize(("duration", "memory", "error"), [
    (0.1, 256 * 1024**2, "time limit"),
    (5, 1, "memory limit"),
])
def test_worker_limits_check_live_process(duration, memory, error):
    process = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(20)"])
    try:
        with pytest.raises(resources.ResourceLimitError, match=error):
            resources._wait(process, duration, memory)
    finally:
        resources._stop(process)


def test_watchdog_counts_and_stops_descendant_memory(tmp_path):
    ready = tmp_path / "ready"
    grandchild_code = (
        "import os, sys, time; from pathlib import Path; "
        "data=bytearray(b'x') * (96 * 1024**2); "
        "Path(sys.argv[1]).write_text(str(os.getpid())); time.sleep(20)"
    )
    parent_code = (
        "import subprocess, sys; "
        "subprocess.run([sys.executable, '-c', sys.argv[1], sys.argv[2]])"
    )
    process = subprocess.Popen([sys.executable, "-c", parent_code, grandchild_code, str(ready)])
    try:
        deadline = monotonic() + 10
        while monotonic() < deadline and not (ready.exists() and ready.stat().st_size):
            sleep(0.02)
        child = resources.psutil.Process(int(ready.read_text()))
        limit = 80 * 1024**2
        assert resources.psutil.Process(process.pid).memory_info().rss < limit
        with pytest.raises(resources.ResourceLimitError, match="memory limit"):
            resources._wait(process, 2, limit)
    finally:
        resources._stop(process)
    assert not child.is_running() or child.status() == resources.psutil.STATUS_ZOMBIE


def test_failed_solver_releases_slot(monkeypatch):
    slots = resources.BoundedSemaphore(1)
    monkeypatch.setattr(resources, "_SOLVERS", slots)
    with pytest.raises(resources.ResourceLimitError, match="not a laboratory case|Unknown laboratory case"):
        resources.run_solver("airfoil", {"mach": .5, "panels": 4, "duration": 0}, "unknown")
    assert slots.acquire(blocking=False)


def test_export_buffer_caps_utf8_before_writing(monkeypatch):
    monkeypatch.setattr(resources, "MAX_EXPORT_BYTES", 4)
    result = resources.ExportBuffer()
    result.write("éé")
    with pytest.raises(resources.ResourceLimitError, match="download exceeds"):
        result.write("a")
    assert result.getvalue() == "éé"
