"""A run that re-reads a subset must not pass for the whole reading.

Round 102 lost a 519-row reading to this: `--only second_machine_suite --force`, with no
`--resume`, started from an empty list and wrote the three rows it had just run over the
file. The rows it did not re-run were not "not read" - they were read, and then dropped.
"""

import json

from tools import second_machine_suite as sms


def _plant(tmp_path, names):
    tests = tmp_path / "tests"
    tests.mkdir()
    for name in names:
        (tests / name).write_text("def test_one():\n    assert 1 == 1\n", encoding="utf-8")
    return tests


def test_rereading_one_module_keeps_the_rows_it_did_not_run(tmp_path):
    tests = _plant(tmp_path, ["test_a_alpha.py", "test_b_beta.py", "test_c_gamma.py"])
    out = tmp_path / "reading.json"
    sms.main(["--tests", str(tests), "--out", str(out), "--timeout", "120"])
    before = json.loads(out.read_text(encoding="utf-8"))["rows"]
    assert len(before) == 3

    sms.main(["--tests", str(tests), "--out", str(out), "--timeout", "120",
              "--only", "alpha", "--force"])
    after = json.loads(out.read_text(encoding="utf-8"))["rows"]
    assert sorted(r["module"] for r in after) == ["test_a_alpha.py", "test_b_beta.py",
                                                  "test_c_gamma.py"], (
        "the two modules this run did not touch were read earlier and must stay")
    assert [r for r in after if r["module"] == "test_a_alpha.py"][0]["seconds"] > 0


def test_a_plain_sweep_still_starts_a_fresh_file(tmp_path):
    tests = _plant(tmp_path, ["test_a_alpha.py", "test_b_beta.py"])
    out = tmp_path / "reading.json"
    out.write_text(json.dumps({"schema": sms.SCHEMA, "rows": [
        {"module": "test_x_from_a_previous_tree.py", "seconds": 1.0, "bucket": "green"}],
        "reading": {}}), encoding="utf-8")
    sms.main(["--tests", str(tests), "--out", str(out), "--timeout", "120"])
    rows = json.loads(out.read_text(encoding="utf-8"))["rows"]
    assert [r["module"] for r in rows] == ["test_a_alpha.py", "test_b_beta.py"], (
        "a plain sweep is a new reading, not an append onto an older tree")
