import atexit
import os
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
# A subprocess run of the CLI inherits this environment: its stdout stays the plain contract.
os.environ.pop("FORCE_COLOR", None)
# The read cache (``sa/cache.py``) goes to a throwaway directory, never the
# user's; a subprocess inherits it. The cache stays on, so every test runs it.
os.environ["XDG_CACHE_HOME"] = tempfile.mkdtemp(prefix="sa-cache-")
atexit.register(shutil.rmtree, os.environ["XDG_CACHE_HOME"], True)
os.environ.pop("SA_NO_CACHE", None)


@pytest.fixture(scope="session")
def homes(tmp_path_factory):
    """The screen matrix's corpora, built once a session (``test_screen_budgets``)."""
    from test_screen_budgets import build_homes
    return build_homes(tmp_path_factory)
