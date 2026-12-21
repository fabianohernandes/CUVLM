"""Plot AVI lift, leading-edge moment and chordwise pressure."""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from cuvlm.airfoil import avi_response


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("."))
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    load_fig, load_grid = plt.subplots(2, 2, figsize=(11, 7), layout="constrained")
    pressure_fig, sections = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    for row, mach in enumerate((0.5, 2.0)):
        lift_ax, moment_ax = load_grid[row]
        for ratio in (0.8, 1.0, 1.3):
            avi = avi_response(mach, 16, 15, velocity_ratio=ratio)
            lift_ax.plot(avi.time, avi.response.lift, label=f"λ = {ratio:g}")
            if ratio != 1:
                continue
            moment_ax.plot(avi.time, avi.pitching_moment_le)
            moment_ax.axvspan(0, 1, color="0.9", label="Vortex beneath chord")
            chord = 1 - avi.response.panel_centers[::-1]
            for time in (-1, 0, .5, 1.5):
                i = np.argmin(np.abs(avi.time - time))
                sections[row].plot(chord, -avi.response.pressure_jump[i, ::-1],
                                   label=f"Ut/c = {avi.time[i]:g}")
            extrema = avi.response.lift.min(), avi.response.lift.max()
            print(f"M={mach:g}, lambda=1: lift min {extrema[0]:+.5f}, max {extrema[1]:+.5f}")
        lift_ax.set(xlim=(-10, 15), xlabel="Ut/c (archived output clock)",
                    ylabel="Lift coefficient", title=f"M={mach:g}: lift")
        moment_ax.set(xlim=(-4, 6), xlabel="Ut/c (archived output clock)",
                      ylabel="Leading-edge moment coefficient", title=f"M={mach:g}: λ=1")
        sections[row].set(xlabel="x from leading edge / c", ylabel="−ΔCp", title=f"M={mach:g}: λ=1")
        for ax in (lift_ax, moment_ax, sections[row]):
            ax.axhline(0, color="0.6", linewidth=.7)
            ax.legend(fontsize="small")

    load_fig.savefig(args.output_dir / "avi-loads.png", dpi=150)
    pressure_fig.savefig(args.output_dir / "avi-pressure.png", dpi=150)
    plt.close(load_fig)
    plt.close(pressure_fig)


if __name__ == "__main__":
    main()
