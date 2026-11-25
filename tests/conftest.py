"""Streamlit's AppTest runs the console script as sys.modules["__main__"] and leaves it there. A later test
that spawns worker processes (Windows) would then re-import the console in every child and crash it
(BrokenProcessPool). Restore the interpreter-level globals around every test."""
import os
import sys

import pytest


@pytest.fixture(autouse=True)
def _restore_process_globals():
    main, argv, cwd, env = sys.modules.get("__main__"), list(sys.argv), os.getcwd(), dict(os.environ)
    yield
    if main is not None:
        sys.modules["__main__"] = main
    sys.argv[:] = argv
    os.chdir(cwd)
    for k in set(os.environ) - set(env):
        del os.environ[k]
    os.environ.update(env)
