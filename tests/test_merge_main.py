"""The merge tool's one claim: a conflict is auto-resolvable only if we wrote it.

Every test here builds a real repository with a real conflict, because the thing
being tested is a prediction about what `git` will say, and a fake merge would
only test the fake.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "tools"))

import merge_main as M  # noqa: E402

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="no git")


def _git(cwd, *args):
    r = subprocess.run(["git"] + list(args), cwd=cwd, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    assert r.returncode == 0, (args, r.stdout, r.stderr)
    return (r.stdout or "") + (r.stderr or "")


def _repo(tmp_path, paths=("docs/parity-board.html", "uibc_core/core.py")):
    """A repo whose `other` branch conflicts with HEAD on every given path."""
    root = str(tmp_path / "repo")
    os.makedirs(root)
    _git(root, "init", "-q", "-b", "work")
    _git(root, "config", "user.name", "t")
    _git(root, "config", "user.email", "t@example.com")
    _git(root, "config", "commit.gpgsign", "false")
    for p in paths:
        os.makedirs(os.path.join(root, os.path.dirname(p)), exist_ok=True)
        with open(os.path.join(root, p), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("base\n")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base")
    _git(root, "checkout", "-q", "-b", "other")
    for p in paths:
        with open(os.path.join(root, p), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("theirs\n")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "theirs")
    _git(root, "checkout", "-q", "work")
    for p in paths:
        with open(os.path.join(root, p), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("ours\n")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "ours")
    return root


def _read(root, path):
    with open(os.path.join(root, path), encoding="utf-8") as fh:
        return fh.read()


def test_conflict_paths_names_both_sides(tmp_path):
    root = _repo(tmp_path)
    assert sorted(M.conflict_paths("other", root)) == [
        "docs/parity-board.html", "uibc_core/core.py"]


def test_partition_separates_derived_from_code():
    auto, manual = M.partition(
        ["docs/parity-board.html", "uibc_core/core.py"],
        derived={"docs/parity-board.html"})
    assert auto == ["docs/parity-board.html"]
    assert manual == ["uibc_core/core.py"]


def test_a_conflict_we_did_not_write_stops_before_touching_the_tree(tmp_path,
                                                                  capsys):
    root = _repo(tmp_path)
    rc = M.main(["--no-fetch", "--rev", "other"], cwd=root)
    out = capsys.readouterr().out
    assert rc == 2
    assert "MERGE STOPPED" in out
    # The point of stopping is that nothing happened: the worktree still says
    # "ours" and no merge is in progress.
    assert _read(root, "uibc_core/core.py") == "ours\n"
    assert not os.path.exists(os.path.join(root, ".git", "MERGE_HEAD"))


def test_check_mode_reports_without_changing_anything(tmp_path, capsys):
    root = _repo(tmp_path)
    rc = M.main(["--no-fetch", "--rev", "other", "--check"], cwd=root)
    out = capsys.readouterr().out
    assert rc == 2
    assert "NOT DERIVED  uibc_core/core.py" in out
    assert _read(root, "uibc_core/core.py") == "ours\n"


def test_a_derived_conflict_is_taken_and_the_merge_completes(tmp_path, capsys):
    root = _repo(tmp_path, paths=("docs/parity-board.html",))
    rc = M.main(["--no-fetch", "--rev", "other"], cwd=root)
    out = capsys.readouterr().out
    assert rc == 0
    assert "MERGE OK" in out
    # Taken from the other side, and the tool says the bytes are not final -- the
    # gate that writes this file has to run again.
    assert _read(root, "docs/parity-board.html") == "theirs\n"
    assert "reseal.py --run" in out
    # A merge commit, not a second commit on top: the history says where the
    # bytes came from.
    assert len(_git(root, "log", "-1", "--format=%P").split()) == 2


def test_up_to_date_is_not_a_merge(tmp_path, capsys):
    root = _repo(tmp_path, paths=("docs/parity-board.html",))
    rc = M.main(["--no-fetch", "--rev", "work"], cwd=root)
    assert rc == 0
    assert "UP TO DATE" in capsys.readouterr().out


def test_every_declared_derived_path_exists_on_the_tree():
    """A registry entry that names nothing is a promise nobody can keep."""
    missing = []
    for path in sorted(M.generated()):
        if not os.path.exists(os.path.join(HERE, path)):
            missing.append(path)
    assert not missing, missing