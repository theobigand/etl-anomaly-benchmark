#!/usr/bin/env python3
"""Run the deck QA scripts (layout, motion, axe) with a located Chromium and a global Node install.

    python3 slides/qa.py [layout|motion|axe|standalone ...]     (default: all)

standalone needs the built presentations/.

Needs node, the npm packages ``playwright`` and ``axe-core`` (pinned in slides/package.json; install
them with ``cd slides && bun install --frozen-lockfile``, or provide them globally or on NODE_PATH)
and a Chromium: CHROME, a Playwright headless shell, or one on PATH. Exits non-zero when any script
fails or nothing could run.
"""

import os
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from render import find_chrome  # noqa: E402

SCRIPTS = {
    "layout": "qa_layout.mjs",
    "motion": "qa_motion.mjs",
    "axe": "qa_axe.mjs",
    "standalone": "qa_standalone.mjs",
}


def main(argv):
    chrome = find_chrome()
    if not chrome:
        print("no Chromium found; QA NOT RUN")
        return 2
    npm = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True, check=False)
    node_path = os.pathsep.join(filter(None, [npm.stdout.strip(), os.environ.get("NODE_PATH", "")]))
    env = {**os.environ, "CH": chrome, "NODE_PATH": node_path}
    status = 0
    for name in argv or list(SCRIPTS):
        done = subprocess.run(["node", str(HERE / SCRIPTS[name])], env=env, check=False)
        print(f"qa {name}: {'PASS' if done.returncode == 0 else 'FAIL'}")
        status |= done.returncode != 0
    return status


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
