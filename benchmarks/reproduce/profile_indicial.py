"""Measure and profile representative incidence-step runs."""

import cProfile
import platform
import pstats
from statistics import median
from timeit import repeat

import numpy as np

from cuvlm.airfoil import indicial_response


def main() -> None:
    print(f"{platform.platform()} | Python {platform.python_version()} | NumPy {np.__version__}")
    for mach, panels, duration in ((0.5, 100, 2.0), (2.0, 40, 5.0)):
        timings = repeat(lambda: indicial_response(mach, panels, duration), repeat=5, number=1)
        with cProfile.Profile() as profile:
            result = indicial_response(mach, panels, duration)
        history_mib = (result.time.size - 1) * panels**2 * np.dtype(np.float64).itemsize / 2**20
        print(
            f"M={mach:g}, panels={panels}, Ut/c={duration:g}: "
            f"median {median(timings):.4f} s, dense history {history_mib:.2f} MiB"
        )
        pstats.Stats(profile).sort_stats("cumulative").print_stats(14)


if __name__ == "__main__":
    main()
