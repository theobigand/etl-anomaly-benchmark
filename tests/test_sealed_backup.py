"""The sealed copy is encrypted, verifies by reading back, and decrypts to the same files."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "tools/sealed_backup.sh"


@pytest.mark.skipif(not (shutil.which("gpg") and shutil.which("zstd")), reason="needs gpg, zstd")
def test_round_trip(tmp_path: Path) -> None:
    (tmp_path / "src/data").mkdir(parents=True)
    (tmp_path / "src/data/a.csv").write_text("synthetic,marker\n" * 100)
    for name in ("dest", "out"):
        (tmp_path / name).mkdir(mode=0o700)
    # gpg-agent sockets need a short path; pytest directories are too long on macOS
    home = tempfile.TemporaryDirectory(dir="/tmp")
    secret = tmp_path / "test-only-passphrase"
    secret.write_text("synthetic")
    opts = f"--batch --pinentry-mode loopback --passphrase-file {secret}"
    env = os.environ | {"SEALED_GPG_OPTS": opts, "GNUPGHOME": home.name}
    args = ["bash", str(SCRIPT), str(tmp_path / "src"), "data", str(tmp_path / "dest")]
    done = subprocess.run(args, env=env, capture_output=True, text=True)
    assert done.returncode == 0 and "VERIFIED" in done.stdout, done.stderr
    (part,) = (tmp_path / "dest").glob("*.part000")
    assert b"synthetic,marker" not in part.read_bytes()
    plain = subprocess.run(
        ["gpg", "--quiet", *opts.split(), "--decrypt", str(part)],
        env=env,
        capture_output=True,
        check=True,
    ).stdout
    subprocess.run(
        f"zstd -q -d | tar -x -C '{tmp_path / 'out'}'", shell=True, input=plain, check=True
    )
    assert (tmp_path / "out/data/a.csv").read_text() == (tmp_path / "src/data/a.csv").read_text()
