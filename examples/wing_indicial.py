"""Plot the rectangular and 30-degree swept subsonic wing responses."""

import argparse
from pathlib import Path
from time import perf_counter

import matplotlib.pyplot as plt

from cuvlm.wing import indicial_response


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=("rectangular", "swept"), default="rectangular")
    parser.add_argument("--output", type=Path, help="Save a plot instead of opening a window")
    args = parser.parse_args()
    mach, sweep, panels, duration = (
        (0.5, 0, 25, 3) if args.case == "rectangular" else (0.8, 30, 8, 10)
    )
    start = perf_counter()
    result = indicial_response(mach, 6, sweep, panels, panels, duration)
    elapsed = perf_counter() - start
    print(f"{2 * panels**2} panels, dt={result.time_step:g}, solve={elapsed:.3f} s")
    print(f"Final transient: {result.lift_per_radian[-1]:.6f}/rad")
    print(f"Separate steady result: {result.steady_lift_per_radian:.6f}/rad")

    fig, (loads, pressure) = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    loads.plot(result.time, result.lift_per_radian, label="Indicial response")
    loads.axhline(result.steady_lift_per_radian, ls="--", label="Separate steady calculation")
    loads.set(xlabel="Ut/c", ylabel="Lift slope [1/rad]")
    loads.legend()
    lattice = result.lattice
    image = pressure.scatter(
        lattice.x, lattice.y, c=result.pressure_jump_per_radian[-1], cmap="viridis"
    )
    fig.colorbar(image, ax=pressure, label="Pressure jump slope [1/rad]")
    pressure.set(xlabel="x/c", ylabel="y/c", title=f"Predicted pressure at Ut/c = {duration}")
    fig.suptitle(f"Mach {mach}, AR 6, sweep {sweep} degrees")
    if args.output:
        fig.savefig(args.output, dpi=150)
    else:
        plt.show()


if __name__ == "__main__":
    main()
