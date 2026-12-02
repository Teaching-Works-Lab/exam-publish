# 题号编号专题：每个题型从 1 起（单一事实源）

> 这是题号问题的**唯一权威说明**。其他文件（SKILL.md / 前馈清单 / 终检单 / 执行流 / 平台踩坑）只引用本页，不再各写一套规则——2026-12-01 事故的根因之一就是同一规则散落多处、主表还留着旧默认，导致改了分文件却漏了主入口。

## 0. 一句话规则

**业务默认：每个大题（题型）独立从 1 开始编号。**
**平台默认：学习通「题目序号」默认「连续编号」，全卷从 1 串到最后——这是错卷，不是可接受默认值。**
**除非用户本次明确说「这次要全局连续」，否则一律按「按题型编号」执行，不再反问。**

## 1. 根因：把两个独立维度当成一个

| 维度 | 平台控件 | 中文关键词 | 决定什么 | 误判后果 |
|---|---|---|---|---|
| 展示维度 | 题型设置 | **按题型归类** / 不按题型归类 | 题目是否按题型**分块显示** | 只勾这个，题号仍然跨题型连续 |
| 序号维度 | 题目序号 | **连续编号** / **按题型编号**（`serialNumberMode`） | 题号是否**每个大题从 1 起** | 勾了归类但没改序号 → 多选 11-15、判断 16-25，答题纸跟着错 |

**归类 ≠ 编号。** 这是本次反复犯错的思维链断点：看到"按题型归类"就以为"题号已经按题型了"，没有去找真正控制序号的原子操作。

## 2. 原子操作序列（固定流程，不靠记忆）

1. **入口**：试卷管理 → 目标卷「编辑」（副本或未发布卷；已发布卷直接跳第 6 步）。
2. **定位**：编辑页隐藏字段 `#serialNumberMode`；可见控件 `.serialNumberMode[value="0"]`（连续）与 `.serialNumberMode[value="1"]`（按题型编号）。
3. **切换**：点 `.serialNumberMode[value="1"]`，确认 `#serialNumberMode` 由 0 → 1，预览各题型题号**立即**重置为 1 起。
4. **保存**：点「完成」确认创建；回列表再预览一次，防止未保存。
5. **门禁**：采集快照 → 跑 `scripts/check_question_numbering.py --snapshot <快照.json>` → **PASS 才允许发布**。
6. **已发布卷**：编辑页带 `edit-grouppaper=true`、控件带 `class_checked_disable`、`changeQuestionSerialNumber()` 直接 return。走 `chaoxing-ops` I11：复制试卷 → 编辑副本 → 按题型编号 → 完成 → 用副本重新发布 → **旧考试直接删除**（不要只改名"作废"就算完——2026-12-01 复盘：同名旧考试留在列表会让学生分不清哪场有效，属"烂考试"）→ 新考试重发通知（新考试码）→ 答题纸按 I9 补勾学号+座位号。
7. **禁止**：不要在答题纸编辑器找编号开关（I10 已证伪）；不要只改 Word 底稿里的题号（源头开关没变，预览仍是连续号）。

## 3. 关键词 / 字段地图（找靶向用）

- 中文：**题目序号**（不是"题号格式"、不是"题型归类"）、**按题型编号**、**连续编号**、**按题型归类**。
- DOM：`#serialNumberMode`（hidden，1=按题型编号）、`.serialNumberMode[value="1"]`、`edit-grouppaper=true`、`class_checked_disable`、`changeQuestionSerialNumber()`。
- 门禁输入 JSON：`numbering_mode` + `sections[].type` + `sections[].numbers`。
- 门禁输出：`verdict=PASS/FAIL`；`violations` 会明确指出"题目序号方式"和哪个大题题号错。

## 4. 快照采集（ego-browser，发布前跑）

```bash
ego-browser nodejs <<'EOF'
const task = await taskSpace(<题号修复任务空间ID>);
const p = task.page("p3");
// 先打开试卷预览页，等待题号渲染完成
const snap = await p.evaluate(() => {
  const text = document.body.innerText;
  // 标题里的分值常为空（实测「共10题， 分」），不要强制匹配分值，否则 sections 为空、门禁误报 FAIL
  const headers = [...text.matchAll(/([一二三四五])\s*(单选题|多选题|判断题|简答题|应用题)\s*\(共(\d+)题[^)]*\)/g)];
  const sections = [];
  for (let i=0;i<headers.length;i++){
    const start = headers[i].index + headers[i][0].length;
    const end = i+1<headers.length ? headers[i+1].index : text.length;
    const numbers = [...text.slice(start,end).matchAll(/^\s*(\d+)\s*[（(]\d+(?:\.\d+)?分[）)]/gm)].map(m=>Number(m[1]));
    sections.push({type: headers[i][2], numbers});
  }
  return {
    numbering_mode: document.getElementById('serialNumberMode')?.value,
    sections
  };
});
const fs = await import('node:fs/promises');
await fs.writeFile('<快照路径>.json', JSON.stringify(snap, null, 2), 'utf8');
console.log(JSON.stringify(snap));
EOF
python3 scripts/check_question_numbering.py --snapshot <快照路径>.json
```

判据：`numbering_mode` 必须是 `1`（或「按题型编号」）；每个题型的 `numbers` 必须严格等于 `[1,2,...,N]`。任一不满足 → FAIL → 禁止发布。7 个回归测试见 `tests/test_check_question_numbering.py`。

## 5. 为什么以前总犯（复盘）

1. **默认值顺着平台走了**：平台默认是连续编号，我把"系统默认"当成"业务默认"写进文档；用户明确纠正后，主表 Q8 仍残留旧句"按题型分块编号是系统设计，不强行改连续"。
2. **语义近似导致靶向错误**：把"按题型归类"当成"按题型编号"的近义词，没找到真正控制序号的字段 `#serialNumberMode`。
3. **检查点错位**：终检只核题量/分值/内容，没把"逐题型首题号=1"做成独立、可执行、有脚本证据的门禁。
4. **复盘只改措辞没改机制**：分文件改了、主入口漏了，规则会漂移回旧结论。现在改为：本页单一事实源 + 主入口一行指针 + 脚本 + 测试 + 发布前必跑 + 已发布卷复制路径。

## 6. 关联

- `chaoxing-ops/references/atomic-operations.md` I10（答题纸编辑器改不了题号）、I11（复制副本重发路径）。
- `scripts/check_question_numbering.py` + `tests/test_check_question_numbering.py`（门禁与回归）。
- `references/feedforward-checklist.md` Q8（前馈默认）、`references/pre-publish-checklist.md` A7（终检硬门禁）、`references/execution-flow.md` 题号硬门禁段、`references/platform-pitfalls.md` §8（平台踩坑）。
