import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import backup_evidence as be  # noqa: E402


def make(root: Path) -> Path:
    source = root / "scientific-artifacts"
    (source / "run").mkdir(parents=True)
    (source / "run" / "a.txt").write_text("evidence")
    (source / "link").symlink_to("run/a.txt")
    digest = hashlib.sha256(b"evidence").hexdigest()
    (source / "MANIFEST.sha256").write_text(f"{digest}  run/a.txt\n")
    return source


def test_a_copy_verifies_and_any_damage_fails(tmp_path):
    source = make(tmp_path / "src")
    copy = tmp_path / "dst" / source.name
    be.copy_tree(source, copy, tmp_path / "dst" / "superseded")
    good = be.verify(source, copy)
    assert good["mismatched"] == [] and good["manifests"] == {"MANIFEST.sha256": True}
    assert (good["files"], good["symlinks"], good["files_in_no_manifest"]) == (2, 1, 1)
    (copy / "run" / "a.txt").write_text("damaged!")
    bad = be.verify(source, copy)
    assert bad["mismatched"] == ["run/a.txt"] and bad["manifests"] == {"MANIFEST.sha256": False}
    (copy / "run" / "a.txt").unlink()
    assert be.verify(source, copy)["mismatched"] == ["run/a.txt"]


def test_a_changed_source_keeps_the_earlier_copy(tmp_path):
    source = make(tmp_path / "src")
    copy, kept = tmp_path / "dst" / source.name, tmp_path / "dst" / "superseded"
    be.copy_tree(source, copy, kept)
    (source / "run" / "a.txt").write_text("evidence, appended")
    be.copy_tree(source, copy, kept)
    assert (kept / "run" / "a.txt").read_text() == "evidence"


def test_a_destination_on_the_same_volume_is_refused(tmp_path):
    make(tmp_path)
    assert be.main(["--root", str(tmp_path), "--dest", str(tmp_path)]) == 2
