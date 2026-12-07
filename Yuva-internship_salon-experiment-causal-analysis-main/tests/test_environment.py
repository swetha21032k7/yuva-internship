import importlib

import pytest


@pytest.mark.parametrize(
    "module_name",
    [
        "pandas",
        "numpy",
        "scipy",
        "statsmodels",
        "matplotlib",
        "seaborn",
        "jupyter",
        "sklearn",
        "openpyxl",
        "pytest",
    ],
)
def test_required_library_imports(module_name):
    importlib.import_module(module_name)
