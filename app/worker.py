"""Private subprocess entry point; no UI or browser-supplied executable code."""

import json
import pickle
import sys
from pathlib import Path
from time import perf_counter

from resources import MAX_RESULT_BYTES, WORKER_ADDRESS_SPACE_BYTES


def main(root: Path) -> None:
    if sys.platform == "linux":
        import resource

        # Set the hard cap before importing NumPy/SciPy and creating arrays.
        resource.setrlimit(resource.RLIMIT_AS, (WORKER_ADDRESS_SPACE_BYTES,) * 2)

    import numpy as np

    payload = json.loads((root / "request.json").read_text(encoding="utf-8"))
    inputs = payload["inputs"]
    try:
        if payload["mode"] == "airfoil":
            from laboratory import simulate

            result = simulate(payload["case"], inputs)
        elif payload["mode"] == "wing":
            from cuvlm.wing import indicial_response
            from wing_laboratory import WingInputs, WingRun, estimate_budget

            setup = WingInputs(**inputs)
            budget = estimate_budget(setup)
            start = perf_counter()
            wing = indicial_response(**inputs, time_step=setup.time_step)
            result = WingRun(setup, wing, budget, perf_counter() - start)
        else:
            raise ValueError("Unknown laboratory mode")
        response = pickle.dumps((True, result), protocol=pickle.HIGHEST_PROTOCOL)
        if len(response) > MAX_RESULT_BYTES:
            raise ValueError("The simulation result exceeded the server size limit.")
    except (ValueError, ArithmeticError, np.linalg.LinAlgError, MemoryError) as error:
        message = "The simulation exhausted its worker memory budget." if isinstance(error, MemoryError) else str(error)
        response = pickle.dumps((False, message))
    (root / "result.pkl").write_bytes(response)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
