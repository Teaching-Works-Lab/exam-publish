"""check_question_numbering.py 门禁回归测试。"""

import json
import os
import subprocess
import sys
import tempfile
import unittest

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(SKILL_DIR, "scripts", "check_question_numbering.py")


def run_script(payload):
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "snapshot.json")
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False)
        proc = subprocess.run(
            [sys.executable, SCRIPT, "--snapshot", path],
            capture_output=True,
            text=True,
        )
    return proc.returncode, json.loads(proc.stdout)


def snapshot(mode=1, numbers_by_type=None):
    numbers_by_type = numbers_by_type or {
        "单选题": [1, 2, 3],
        "多选题": [1, 2],
        "判断题": [1, 2],
        "简答题": [1],
    }
    return {
        "numbering_mode": mode,
        "sections": [
            {"type": name, "numbers": nums}
            for name, nums in numbers_by_type.items()
        ],
    }


class QuestionNumberingGateTests(unittest.TestCase):
    def test_per_type_numbering_passes(self):
        code, result = run_script(snapshot())
        self.assertEqual(code, 0)
        self.assertEqual(result["verdict"], "PASS")
        self.assertEqual(result["violations"], [])

    def test_string_mode_passes(self):
        code, result = run_script(snapshot(mode="按题型编号"))
        self.assertEqual(code, 0)
        self.assertEqual(result["verdict"], "PASS")

    def test_continuous_numbering_fails_even_when_grouped(self):
        """按题型归类 + 连续编号仍然错：多选题接在单选题后编号。"""
        code, result = run_script(
            snapshot(
                mode=0,
                numbers_by_type={
                    "单选题": [1, 2, 3],
                    "多选题": [4, 5],
                    "判断题": [6, 7],
                    "简答题": [8],
                },
            )
        )
        self.assertEqual(code, 1)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertTrue(any("题目序号方式" in v for v in result["violations"]))
        self.assertTrue(any("多选题" in v for v in result["violations"]))

    def test_mode_zero_fails_even_with_per_type_numbers(self):
        code, result = run_script(snapshot(mode="0"))
        self.assertEqual(code, 1)
        self.assertTrue(any("题目序号方式" in v for v in result["violations"]))

    def test_gap_and_duplicate_fail(self):
        code, result = run_script(
            snapshot(numbers_by_type={"单选题": [1, 3], "多选题": [1, 1]})
        )
        self.assertEqual(code, 1)
        self.assertTrue(any("单选题" in v for v in result["violations"]))
        self.assertTrue(any("多选题" in v for v in result["violations"]))

    def test_single_section_fails(self):
        code, result = run_script(
            snapshot(numbers_by_type={"单选题": [1, 2]})
        )
        self.assertEqual(code, 1)
        self.assertTrue(any("至少两个题型" in v for v in result["violations"]))

    def test_broken_snapshot_returns_error_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "bad.json")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("{not json")
            proc = subprocess.run(
                [sys.executable, SCRIPT, "--snapshot", path],
                capture_output=True,
                text=True,
            )
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(json.loads(proc.stdout)["verdict"], "ERROR")


if __name__ == "__main__":
    unittest.main()
