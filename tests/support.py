"""Shared setup for the tests."""
import importlib.util
import os
import shutil
import sys
import tempfile
import types
from pathlib import Path
from unittest import mock

REPO_DIR = Path(__file__).resolve().parent.parent


def load_app(work_dir):
    """Import a copy of app.py so no real database or sensor is touched."""
    app_copy = Path(work_dir) / "app.py"
    shutil.copy(str(REPO_DIR / "app.py"), str(app_copy))

    spec = importlib.util.spec_from_file_location("app_copy", str(app_copy))
    module = importlib.util.module_from_spec(spec)

    stubs = {"bme280": types.ModuleType("bme280")}
    with mock.patch.dict(sys.modules, stubs):
        with mock.patch.dict(os.environ, {"HOME": str(work_dir),
                                          "WEATHER_SAMPLER": "0"}):
            spec.loader.exec_module(module)

    return module


def load_temporary_app(test_case):
    """Load the app in a directory that is removed after `test_case`."""
    sys.dont_write_bytecode = True
    work_dir = tempfile.TemporaryDirectory()
    test_case.addCleanup(work_dir.cleanup)
    return load_app(work_dir.name)
