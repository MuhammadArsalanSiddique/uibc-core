"""A module's cap should come from what it was seen to cost, not from a constant.

Round 100 lost one module to a flat 300 s cap: it has no verdict at all in that
reading, while the same module takes 12 s in CI. Losing a verdict to a cap is
worse than waiting for a slow one, so the cap is derived from the earlier
reading when there is one - with a floor, because a module that took 0.2 s
last time should not be given 1 s now.
"""
import json
import os
import sys
import tempfile
import unittest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_ROOT, "tools"))
import second_machine_suite as sms  # noqa: E402


def _write(path, rows):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"schema": sms.SCHEMA, "rows": rows}, fh)


class Caps(unittest.TestCase):
    def test_no_history_keeps_the_flat_cap(self):
        self.assertEqual(sms.module_timeout("x.py", {}, 300, 3.0, 120), 300)

    def test_a_slow_module_gets_room_but_never_more_than_the_flat_cap(self):
        self.assertEqual(sms.module_timeout("x.py", {"x.py": 300.0}, 900, 3.0, 120), 900)
        self.assertEqual(sms.module_timeout("x.py", {"x.py": 300.0}, 600, 2.0, 120), 600)
        self.assertEqual(sms.module_timeout("x.py", {"x.py": 200.0}, 900, 3.0, 120), 600)

    def test_a_fast_module_still_gets_the_floor(self):
        self.assertEqual(sms.module_timeout("x.py", {"x.py": 0.2}, 300, 3.0, 120), 120)

    def test_history_is_read_from_a_reading_and_misses_are_empty(self):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "read.json")
            _write(p, [{"module": "a.py", "seconds": 42.5}])
            self.assertEqual(sms.history_seconds(p), {"a.py": 42.5})
            self.assertEqual(sms.history_seconds(os.path.join(td, "nope.json")), {})
            self.assertEqual(sms.history_seconds(""), {})


if __name__ == "__main__":
    unittest.main()
