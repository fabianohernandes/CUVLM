"""Server-side isolation and admission limits for the lab (not solver rules)."""

import io
import json
import logging
import os
import pickle
import subprocess
import sys
import tempfile
from pathlib import Path
from threading import BoundedSemaphore
from time import monotonic

import psutil


SOLVER_SLOTS = 2
SOLVER_TIMEOUT_SECONDS = 12
SOLVER_RSS_BYTES = 256 * 1024**2
WORKER_ADDRESS_SPACE_BYTES = 512 * 1024**2
MAX_RESULT_BYTES = 8 * 1024**2
MAX_EXPORT_BYTES = 16 * 1024**2
_SOLVERS = BoundedSemaphore(SOLVER_SLOTS)
_EXPORTS = BoundedSemaphore(1)
_LOGGER = logging.getLogger(__name__)


class ResourceLimitError(RuntimeError):
    """A server-side admission or execution limit was reached."""


def _process_tree(meter: psutil.Process) -> list[psutil.Process]:
    try:
        return [meter, *meter.children(recursive=True)]
    except psutil.NoSuchProcess:
        return [meter]


def _wait(process: subprocess.Popen, timeout: float, rss_limit: int) -> None:
    deadline = monotonic() + timeout
    try:
        meter = psutil.Process(process.pid)
    except psutil.NoSuchProcess:
        return
    while process.poll() is None:
        rss = 0
        for member in _process_tree(meter):
            try:
                rss += member.memory_info().rss
            except psutil.NoSuchProcess:
                continue
        if rss > rss_limit:
            raise ResourceLimitError("The simulation exceeded its worker memory limit.")
        remaining = deadline - monotonic()
        if remaining <= 0:
            raise ResourceLimitError("The simulation exceeded its worker time limit.")
        try:
            process.wait(timeout=min(remaining, 0.05))
        except subprocess.TimeoutExpired:
            continue


def _stop(process: subprocess.Popen) -> None:
    if process.poll() is None:
        try:
            descendants = _process_tree(psutil.Process(process.pid))[1:]
        except psutil.NoSuchProcess:
            descendants = []
        # A Windows virtual environment may insert its own Python launcher.
        process.kill()
        for child in descendants:
            try:
                child.kill()
            except psutil.NoSuchProcess:
                continue
        psutil.wait_procs(descendants, timeout=1)
    process.wait()


def run_solver(mode: str, inputs: dict, case: str | None = None):
    if not _SOLVERS.acquire(blocking=False):
        raise ResourceLimitError("All simulation slots are busy. Please try again.")
    try:
        with tempfile.TemporaryDirectory(prefix="cuvlm-solve-") as directory:
            root = Path(directory)
            (root / "request.json").write_text(json.dumps({
                "mode": mode, "case": case, "inputs": inputs,
            }, allow_nan=False), encoding="utf-8")
            env = os.environ | dict.fromkeys(
                ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "BLIS_NUM_THREADS",
                 "VECLIB_MAXIMUM_THREADS"), "1",
            )
            with (root / "worker.log").open("wb") as log:
                process = subprocess.Popen(
                    [sys.executable, str(Path(__file__).with_name("worker.py")), str(root)],
                    env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                )
                try:
                    _wait(process, SOLVER_TIMEOUT_SECONDS, SOLVER_RSS_BYTES)
                finally:
                    _stop(process)
            response = root / "result.pkl"
            if process.returncode or not response.is_file():
                _LOGGER.error("CUVLM solver worker failed (%s): %s", process.returncode,
                              (root / "worker.log").read_bytes()[-4096:].decode(errors="replace"))
                raise ResourceLimitError("The simulation worker stopped. Try a smaller case.")
            if response.stat().st_size > MAX_RESULT_BYTES:
                raise ResourceLimitError("The simulation result exceeded the server size limit.")
            # This private temporary file is written only by our child,
            # never from a browser upload or any user-supplied path.
            with response.open("rb") as file:
                ok, result = pickle.load(file)
            if not ok:
                raise ResourceLimitError(result)
            return result
    finally:
        _SOLVERS.release()


def prepare_export(serialize, *args) -> str:
    if not _EXPORTS.acquire(blocking=False):
        raise ResourceLimitError("Another download is being prepared. Please try again.")
    try:
        return serialize(*args)
    finally:
        _EXPORTS.release()


class ExportBuffer(io.StringIO):
    """Bound serialized text as it is written, including multibyte labels."""

    def __init__(self) -> None:
        super().__init__(newline="")
        self.size_bytes = 0

    def write(self, text: str) -> int:
        self.size_bytes += len(text.encode("utf-8"))
        if self.size_bytes > MAX_EXPORT_BYTES:
            raise ResourceLimitError("The download exceeds 16 MiB. Use a smaller case or the offline Python API.")
        return super().write(text)
