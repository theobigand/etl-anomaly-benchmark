import hashlib
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import backup_evidence as be  # noqa: E402

NAME = "scientific-artifacts"


def make(root: Path) -> Path:
    source = root / NAME
    (source / "run").mkdir(parents=True)
    (source / "run" / "a.txt").write_text("evidence")
    (source / "run" / "A.txt").write_text("other case")
    (source / "big").write_bytes(os.urandom(5000))
    (source / "link").symlink_to("run/a.txt")
    os.link(source / "big", source / "twin")
    digest = hashlib.sha256((source / "run" / "a.txt").read_bytes()).hexdigest()
    (source / "MANIFEST.sha256").write_text(f"{digest}  run/a.txt\n")
    return root


def test_an_archive_in_parts_verifies_and_damage_fails(tmp_path, monkeypatch):
    root = make(tmp_path / "src")
    monkeypatch.setattr(be, "PART_BYTES", 700)
    dest = tmp_path / "dst"
    dest.mkdir()
    parts = be.write_archive(root, NAME, dest, "s1")
    assert len(parts) > 1
    good = be.verify(root, NAME, parts)
    assert not be.failed(good) and good["manifests"] == {"MANIFEST.sha256": True}
    assert good["symlinks"] == 1 and set(good["parts"]) == {p.name for p in parts}
    (root / NAME / "run" / "a.txt").write_text("changed after the copy")
    changed = be.verify(root, NAME, parts)
    assert changed["mismatched"] == ["run/a.txt"] and be.failed(changed)


def test_a_manifest_that_does_not_match_the_archived_bytes_fails(tmp_path):
    root = make(tmp_path / "src")
    (root / NAME / "run" / "a.txt").write_text("corrupted before the copy")
    dest = tmp_path / "dst"
    dest.mkdir()
    report = be.verify(root, NAME, be.write_archive(root, NAME, dest, "s1"))
    assert report["mismatched"] == [] and report["manifests"] == {"MANIFEST.sha256": False}
    assert be.failed(report)


def test_an_existing_part_is_never_overwritten_and_the_same_volume_is_refused(tmp_path):
    root = make(tmp_path / "src")
    dest = tmp_path / "dst"
    dest.mkdir()
    be.write_archive(root, NAME, dest, "s1")
    try:
        be.write_archive(root, NAME, dest, "s1")
    except (FileExistsError, BrokenPipeError):
        pass
    else:
        raise AssertionError("an archive was overwritten")
    assert be.main(["--root", str(root), "--dest", str(dest)]) == 2
