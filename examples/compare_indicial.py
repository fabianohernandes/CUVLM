"""Plot representative subsonic and supersonic incidence-step responses."""

import argparse
from pathlib import Path
from math import sqrt

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from cuvlm.airfoil import indicial_response


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("indicial-comparison.png"))
    args = parser.parse_args()
    fig, (subsonic, supersonic) = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    for ax, mach_numbers, title in (
        (subsonic, (0.5, 0.8), "Subsonic: 100 panels"),
        (supersonic, (2.0,), "Supersonic: 40 panels"),
    ):
        for mach in mach_numbers:
            response = indicial_response(mach, 100 if mach < 1 else 40, 4)
            (line,) = ax.plot(response.time, response.lift_per_radian, label=f"M = {mach:g}")
            ax.scatter(0, 4 / mach, color=line.get_color(), marker="o", zorder=3)
            if mach > 1:
                ax.axhline(4 / sqrt(mach**2 - 1), ls="--", color="0.35", label="Ackeret limit")
        ax.set(title=title, xlabel="Ut/c", ylabel="Indicial lift per radian")
        ax.grid(alpha=0.25)
        ax.legend()
    fig.suptitle("Incidence step (dots: initial piston theory)")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
