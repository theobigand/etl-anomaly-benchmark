"""Browser tests run only in the slide-quality gate, never in the fast profile.

The fast profile must not depend on a browser and counts a skipped test as a failure, so the
``browser`` tests are deselected unless SLIDES_REQUIRE_BROWSER=1 (set by ``make verify-slides`` and
the ``slides`` CI job). With the variable set, a missing Chromium or Node is an error, so the gate
cannot silently not run.
"""

import os
import pathlib
import shutil
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

from render import find_chrome  # noqa: E402


def pytest_collection_modifyitems(config, items):
    if os.environ.get("SLIDES_REQUIRE_BROWSER") == "1":
        if find_chrome() is None or shutil.which("node") is None:
            raise pytest.UsageError("SLIDES_REQUIRE_BROWSER=1 but no Chromium or Node was found")
        return
    drop = [i for i in items if i.get_closest_marker("browser")]
    if drop:
        config.hook.pytest_deselected(items=drop)
        items[:] = [i for i in items if i not in drop]
