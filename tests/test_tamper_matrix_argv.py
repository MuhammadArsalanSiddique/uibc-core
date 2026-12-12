"""The verifier command is split by the rules of the host it will run on.

Round 101: POSIX splitting was applied everywhere, so a Windows verifier
written as `C:\\Python312\\python.exe check.py` arrived as
`C:Python312python.exe`, which does not exist. Every mutant then read
CANNOT_JUDGE - the truthful answer to "the control could not start" - and the
whole matrix silently stopped being a measurement on that box. These cases
hold the fix down without needing to run on Windows.
"""
import os
import sys
import unittest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_ROOT, "tools"))
import tamper_matrix as tm  # noqa: E402


class Argv(unittest.TestCase):
    def test_a_windows_path_survives_the_split(self):
        argv = tm._argv(r"C:\Python312\python.exe check.py --flag")
        self.assertEqual(argv[0].replace("/", "\\").split("\\")[-1], "python.exe")
        self.assertEqual(len(argv), 3)

    def test_a_brace_gets_substituted_before_splitting(self):
        argv = tm._argv(r"C:\v\python.exe check.py {pkg}", pkg=r"D:\tmp\pkg")
        self.assertEqual(argv[-1].replace("/", "\\"), r"D:\tmp\pkg")

    def test_a_posix_command_still_splits_without_leaving_quotes(self):
        argv = tm._argv('/usr/bin/python3 check.py "{pkg}"', pkg="/tmp/pkg")
        self.assertEqual(argv[0], "/usr/bin/python3")
        self.assertFalse(any(a.startswith('"') or a.endswith('"') for a in argv))

    def test_a_quoted_windows_path_loses_its_quotes(self):
        argv = tm._argv('"C:\\Program Files\\Python\\python.exe" check.py')
        self.assertTrue(argv[0].endswith("python.exe"))
        self.assertFalse(argv[0].startswith('"'))


if __name__ == "__main__":
    unittest.main()
