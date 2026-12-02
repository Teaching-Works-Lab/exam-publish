#!/usr/bin/env python3
"""学习通试卷题号门禁：必须「按题型编号」（每个大题从 1 起）。

背景：平台有两个独立设置——
  1) 题型设置：按题型归类 / 不按题型归类（只决定分块展示）
  2) 题目序号：连续编号 / 按题型编号（决定题号是否在每个大题从 1 起）
「按题型归类 + 连续编号」仍然是错的：多选会接着单选编号。
本脚本校验从试卷编辑页/预览页采集的快照，避免发布后才发现问题。

用法：
  python3 scripts/check_question_numbering.py --snapshot snapshot.json

快照格式：
{
  "numbering_mode": 1,
  "sections": [
    {"type": "单选题", "numbers": [1, 2, 3]},
    {"type": "多选题", "numbers": [1, 2]},
    {"type": "判断题", "numbers": [1, 2]}
  ]
}

numbering_mode: 1 / "1" / "按题型编号" 表示正确；0 / "0" / "连续编号" 表示错误。
退出码：0=PASS，1=FAIL（题号不合规），2=输入错误。
"""

import argparse
import json
import sys

VALID_MODES = (1, "1", "按题型编号")


def check(snapshot):
    violations = []
    if not isinstance(snapshot, dict):
        return {
            "verdict": "FAIL",
            "violations": ["快照必须是 JSON 对象"],
            "sections": [],
            "mode": None,
        }

    mode = snapshot.get("numbering_mode")
    if mode not in VALID_MODES:
        violations.append(
            "题目序号方式=%r，应为「按题型编号」（隐藏字段 #serialNumberMode=1）；"
            "「按题型归类」不等于「按题型编号」" % (mode,)
        )

    sections = snapshot.get("sections")
    if not isinstance(sections, list) or len(sections) < 2:
        violations.append("sections 必须是至少两个题型的数组")
        sections = sections if isinstance(sections, list) else []

    seen = set()
    normalized = []
    for idx, section in enumerate(sections):
        if not isinstance(section, dict):
            violations.append("第 %d 个题型不是对象" % (idx + 1))
            continue
        name = section.get("type") or "第%d题型" % (idx + 1)
        if name in seen:
            violations.append("题型 %s 重复" % name)
        seen.add(name)
        numbers = section.get("numbers")
        if not isinstance(numbers, list) or not numbers:
            violations.append("%s：numbers 为空或不是数组" % name)
            normalized.append({"type": name, "numbers": numbers})
            continue
        if not all(isinstance(n, int) and not isinstance(n, bool) for n in numbers):
            violations.append("%s：题号必须是整数" % name)
            normalized.append({"type": name, "numbers": numbers})
            continue
        expected = list(range(1, len(numbers) + 1))
        if numbers != expected:
            violations.append(
                "%s：题号 %s，应为 %s（每个大题从 1 起且连续）"
                % (name, numbers, expected)
            )
        normalized.append({"type": name, "numbers": numbers})

    return {
        "verdict": "PASS" if not violations else "FAIL",
        "mode": mode,
        "sections": normalized,
        "violations": violations,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", required=True, help="题号快照 JSON 文件路径")
    args = parser.parse_args(argv)
    try:
        with open(args.snapshot, encoding="utf-8") as handle:
            snapshot = json.load(handle)
    except (OSError, ValueError) as exc:
        print(json.dumps({"verdict": "ERROR", "error": str(exc)}, ensure_ascii=False))
        return 2
    result = check(snapshot)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return {"PASS": 0, "FAIL": 1}[result["verdict"]]


if __name__ == "__main__":
    sys.exit(main())
