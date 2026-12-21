"""Smoke tests for the installed package."""

import importlib
import subprocess
import sys

import pytest


@pytest.mark.parametrize(
    "module", ["cuvlm", "cuvlm.airfoil", "cuvlm.wing", "cuvlm.common"]
)
def test_package_imports(module):
    assert importlib.import_module(module).__name__ == module


def test_package_imports_do_not_load_ui_dependencies():
    code = (
        "import sys; import cuvlm.airfoil, cuvlm.wing, cuvlm.common; "
        "assert 'streamlit' not in sys.modules; "
        "assert 'plotly' not in sys.modules"
    )
    subprocess.run([sys.executable, "-c", code], check=True)
