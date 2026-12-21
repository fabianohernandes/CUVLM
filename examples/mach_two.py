"""Print the Mach 2 incidence-step response at selected times."""

from math import sqrt

from cuvlm.airfoil import indicial_response


def main() -> None:
    result = indicial_response(mach=2, panels=40, duration=5)
    print("Ut/c    lift per radian")
    for time in (0, 1, 3, 5):
        lift = result.lift_per_radian[result.time == time].item()
        print(f"{time:4.1f}    {lift:.9f}")
    print(f"Ackeret steady limit: {4 / sqrt(3):.9f}")


if __name__ == "__main__":
    main()
