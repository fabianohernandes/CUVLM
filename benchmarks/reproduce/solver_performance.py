"""Reproduce solver timings, profiles, and field-by-field comparisons."""

import argparse
import cProfile
import json
import os
import platform
import pstats
import subprocess
import sys
from pathlib import Path
from statistics import median
from time import perf_counter


CASES = {
    "incidence": (0.5, 80, 5),
    "incidence-supersonic": (2, 80, 5),
    "incidence-40": (0.5, 40, 5),
    "incidence-short": (0.5, 80, 2.5),
    "avi": (0.5, 20, 6),
    "avi-40": (0.5, 40, 6),
    "rectangular": (0.5, 6, 0, 25, 25, 3),
    "rectangular-span": (0.5, 6, 0, 25, 20, 3),
    "rectangular-short": (0.5, 6, 0, 25, 25, 1),
    "rectangular-coarse": (0.5, 6, 0, 10, 10, 3),
    "swept": (0.8, 6, 30, 8, 8, 10),
}
PRIMARY = ("incidence", "avi", "rectangular", "swept")


def peak_mib() -> float:
    if sys.platform == "win32":
        import ctypes as c
        from ctypes import wintypes as w

        class Counters(c.Structure):
            _fields_ = [("size", w.DWORD), ("faults", w.DWORD)] + [
                (name, c.c_size_t) for name in
                ("peak", "working", "peak_paged", "paged", "peak_nonpaged", "nonpaged",
                 "pagefile", "peak_pagefile")
            ]

        current = c.WinDLL("kernel32").GetCurrentProcess
        current.restype = w.HANDLE
        info = c.WinDLL("psapi", use_last_error=True).GetProcessMemoryInfo
        info.argtypes = [w.HANDLE, c.POINTER(Counters), w.DWORD]
        info.restype = w.BOOL
        counters = Counters()
        counters.size = c.sizeof(counters)
        if not info(current(), c.byref(counters), counters.size):
            raise c.WinError(c.get_last_error())
        return counters.peak / 1024**2

    import resource

    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak / (1024**2 if sys.platform == "darwin" else 1024)


def worker(name: str, output: Path, profile: bool) -> None:
    from dataclasses import fields, is_dataclass
    from functools import partial

    import numpy as np
    import scipy

    import cuvlm
    from cuvlm.airfoil import avi_response, indicial_response
    from cuvlm.wing import indicial_response as wing_response

    def flatten(result, prefix=""):
        for field in fields(result):
            value = getattr(result, field.name)
            key = prefix + field.name
            if is_dataclass(value):
                yield from flatten(value, key + ".")
            else:
                yield key, np.asarray(value)

    solver = indicial_response if name.startswith("incidence") else (
        avi_response if name.startswith("avi") else wing_response
    )
    run = partial(solver, *CASES[name])
    start = perf_counter()
    if profile:
        profiler = cProfile.Profile()
        result = profiler.runcall(run)
    else:
        result = run()
    elapsed = perf_counter() - start
    peak = peak_mib()
    if profile:
        with (output / f"{name}.profile.txt").open("w", encoding="utf-8") as file:
            pstats.Stats(profiler, stream=file).strip_dirs().sort_stats("cumulative").print_stats(65)
    else:
        np.savez(output / f"{name}.npz", **dict(flatten(result)))
    print(json.dumps({"seconds": elapsed, "peak_mib": peak, "numpy": np.__version__,
                      "scipy": scipy.__version__, "package_path": cuvlm.__file__}))


def compare(name: str, output: Path, baseline: Path) -> dict[str, float]:
    import numpy as np

    with np.load(baseline / f"{name}.npz") as before, np.load(output / f"{name}.npz") as after:
        if set(before.files) != set(after.files):
            raise ValueError(f"{name}: result fields changed")
        differences = {}
        for key in before.files:
            a, b = before[key], after[key]
            np.testing.assert_array_equal(np.isfinite(a), np.isfinite(b), err_msg=key)
            tolerance = 5e-10 if ("pressure" in key or "potential" in key) else 5e-11
            np.testing.assert_allclose(a, b, atol=tolerance, rtol=0, err_msg=key)
            differences[key] = float(np.max(np.abs(a[np.isfinite(a)] - b[np.isfinite(b)]), initial=0))
        return differences


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", choices=CASES, nargs="+", default=PRIMARY)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--threads", type=int, default=1)
    parser.add_argument("--profile", action="store_true", help="Run a separate cProfile pass")
    parser.add_argument("--worker", choices=CASES, help=argparse.SUPPRESS)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    if args.worker:
        worker(args.worker, args.output, args.profile)
        return
    if args.repeats < 1 or args.threads < 1:
        parser.error("repeats and threads must be positive")
    if args.baseline and args.output.resolve() == args.baseline.resolve():
        parser.error("output must be separate from the baseline directory")
    env = os.environ | dict.fromkeys(
        ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "BLIS_NUM_THREADS",
         "VECLIB_MAXIMUM_THREADS"), str(args.threads)
    )
    report = {"python": sys.version, "platform": platform.platform(), "threads": args.threads, "cases": {}}
    for name in args.cases:
        command = [sys.executable, __file__, "--worker", name, "--output", str(args.output)]
        runs = [json.loads(subprocess.check_output(command, env=env, text=True))
                for _ in range(args.repeats)]
        row = dict(args=CASES[name], runs=runs, seconds=median(run["seconds"] for run in runs),
                   peak_mib=median(run["peak_mib"] for run in runs))
        if args.baseline:
            row["max_absolute_differences"] = compare(name, args.output, args.baseline)
        if args.profile:
            subprocess.run([*command, "--profile"], env=env, check=True, stdout=subprocess.DEVNULL)
        report["cases"][name] = row
        (args.output / "summary.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"{name}: {row['seconds']:.5f} s, {row['peak_mib']:.2f} MiB", flush=True)


if __name__ == "__main__":
    main()
