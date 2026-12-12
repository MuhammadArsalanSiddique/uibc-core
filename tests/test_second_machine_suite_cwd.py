"""A child pytest stands where its own file is, not where the sweep happens to be.

Round 101 read the number 155.7 s and blamed conftest inheritance. Round 102 re-ran
the same shape and saw 170.57 s against 1.05 s for the identical file, which is a
property of cwd disagreeing with the argument, not of the configuration. These tests
pin the rule so the fix cannot be undone by a later tidying pass.
"""

import os

from tools import second_machine_suite as sms


def test_a_module_outside_the_tree_gets_its_own_directory(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    outside = tmp_path / "planted" / "tests"
    outside.mkdir(parents=True)
    repo.mkdir()
    module = outside / "test_a.py"
    module.write_text("def test_one():\n    assert 1 == 1\n", encoding="utf-8")
    monkeypatch.chdir(repo)
    assert sms._child_cwd(str(module)) == str(outside)


def test_a_module_inside_the_tree_is_left_where_it_is(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    tests = root / "tests"
    tests.mkdir(parents=True)
    module = tests / "test_b.py"
    module.write_text("def test_one():\n    assert 1 == 1\n", encoding="utf-8")
    monkeypatch.chdir(root)
    assert sms._child_cwd(str(module)) is None, (
        "a module inside this tree reads 3.8 s from the root, so standing here is right")
    assert sms._child_cwd("tests/test_b.py") is None, "a relative path inside counts too"


def test_the_boundary_is_a_directory_not_a_prefix(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    sibling = tmp_path / "repo-elsewhere"
    (root / "tests").mkdir(parents=True)
    sibling.mkdir()
    module = sibling / "test_c.py"
    module.write_text("def test_one():\n    assert 1 == 1\n", encoding="utf-8")
    monkeypatch.chdir(root)
    assert sms._child_cwd(str(module)) == str(sibling), (
        "repo-elsewhere must not be read as inside repo by a string prefix")
