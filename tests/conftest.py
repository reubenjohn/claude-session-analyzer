import atexit
import os
import shutil
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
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
    """The screen matrix's corpora, built once a session, and its screens
    run side by side into ``sa``'s cache, each once (``test_screen_budgets``)."""
    import test_screen_budgets as budgets
    built = budgets.build_homes(tmp_path_factory)

    def run(screen):
        home, words = budgets.at(built, *screen)
        return budgets.sa(home, *words)

    with ThreadPoolExecutor(os.cpu_count()) as pool:
        list(pool.map(run, budgets.SCREENS))
    return built
