"""Plot lift histories and sharp-edge pressure for representative gusts."""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from cuvlm.airfoil import gust_response


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("."))
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    lift_fig, lift_axes = plt.subplots(2, 3, figsize=(12, 6), layout="constrained")
    pressure_fig, pressure_axes = plt.subplots(2, 2, figsize=(10, 7), layout="constrained")
    for row, mach in enumerate((0.5, 2.0)):
        for ratio in (0.5, 1.0, 2.0):
            sharp = gust_response(mach, 50, 4, profile="sharp_edge", velocity_ratio=ratio)
            lift_axes[row, 0].plot(sharp.time, sharp.lift, label=f"ratio = {ratio:g}")
            if ratio != 1:
                continue
            chord = 1 - sharp.panel_centers[::-1]
            load = -sharp.pressure_jump[:, ::-1]
            image = pressure_axes[row, 0].pcolormesh(sharp.time, chord, load.T, shading="auto")
            pressure_fig.colorbar(image, ax=pressure_axes[row, 0], label="−ΔCp")
            pressure_axes[row, 0].plot([0, 1], [0, 1], "w--", label="Prescribed front")
            pressure_axes[row, 0].set(xlabel="Ut/c", ylabel="x from leading edge / c",
                                      title=f"M = {mach:g}: pressure history", xlim=(0, 3))
            pressure_axes[row, 0].legend(loc="upper right", fontsize="small")
            for time in (0.5, 1, 2.4):
                i = np.argmin(np.abs(sharp.time - time))
                pressure_axes[row, 1].plot(chord, load[i], label=f"Ut/c = {sharp.time[i]:g}")
            pressure_axes[row, 1].set(xlabel="x from leading edge / c", ylabel="−ΔCp",
                                      title=f"M = {mach:g}: chordwise sections")
            pressure_axes[row, 1].legend(fontsize="small")
        for col, profile in enumerate(("one_minus_cosine", "minus_sine"), start=1):
            finite = gust_response(mach, 50, 10, profile=profile, length=5)
            lift_axes[row, col].plot(finite.time, finite.lift)
        lift_axes[row, 0].legend(fontsize="small")
        for ax, title in zip(lift_axes[row], ("Sharp edge", "One minus cosine", "Minus sine")):
            ax.set(xlabel="Ut/c", ylabel="Lift coefficient", title=f"M = {mach:g}: {title}")
            ax.grid(alpha=0.25)
    lift_fig.savefig(args.output_dir / "gust-lift.png", dpi=150)
    pressure_fig.savefig(args.output_dir / "gust-pressure.png", dpi=150)
    plt.close(lift_fig)
    plt.close(pressure_fig)


if __name__ == "__main__":
    main()
