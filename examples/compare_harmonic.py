"""Plot harmonic startup, converged lift, and periodic chordwise pressure."""

import argparse
from math import degrees
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from cuvlm.airfoil import harmonic_response


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("."))
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    fig, grid = plt.subplots(2, 2, figsize=(11, 7), layout="constrained")
    pressure_fig, sections = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    for row, mach in enumerate((0.8, 2.0)):
        result = harmonic_response(mach, 16, 42, reduced_frequency=0.3, heave_amplitude=0.5)
        fit = result.periodic_lift(rtol=0.005)
        response = result.response
        start, end = fit.window
        startup, steady = grid[row]
        initial = response.time <= 15
        startup.plot(response.time[initial], response.lift[initial])
        startup.set(xlabel="Ut/c", ylabel="Lift coefficient", title=f"M={mach:g}: startup")
        final = response.time >= start
        theta = 2 * result.reduced_frequency * response.time[final] + result.phase
        steady.plot(response.time[final], response.lift[final], label="Computed")
        if fit.phase_lag is not None:
            steady.plot(response.time[final], fit.mean + fit.amplitude * np.cos(theta - fit.phase_lag),
                        "--", label="Periodic first harmonic")
            print(f"M={mach:g}: amplitude {fit.amplitude:.6f}, lag {degrees(fit.phase_lag):+.3f} deg, "
                  f"cycle difference {fit.cycle_max_difference:.6f} / tolerance {fit.cycle_tolerance:.6f}")
        steady.set(xlabel="Ut/c", ylabel="Lift coefficient", title=f"M={mach:g}: final verified cycle")
        steady.legend()
        for quarter in (0, 0.25, 0.5, 0.75):
            i = np.argmin(np.abs(response.time - (start + quarter * (end - start))))
            position = 1 - response.panel_centers[::-1]
            angle = (2 * result.reduced_frequency * response.time[i] + result.phase) % (2 * np.pi)
            sections[row].plot(position, -response.pressure_jump[i, ::-1],
                               label=f"{degrees(angle):.0f}°")
        sections[row].set(xlabel="x from leading edge / c", ylabel="−ΔCp", title=f"M={mach:g}: pressure")
        sections[row].legend(title="Velocity phase")
    fig.savefig(args.output_dir / "harmonic-lift.png", dpi=150)
    pressure_fig.savefig(args.output_dir / "harmonic-pressure.png", dpi=150)
    plt.close(fig)
    plt.close(pressure_fig)


if __name__ == "__main__":
    main()
