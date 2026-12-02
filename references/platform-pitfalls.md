# 平台踩坑记录（本次实战）

> 只记非显而易见、下次能省时间的内容。控件怎么点的细节在 `chaoxing-ops/references/atomic-operations.md`；界面语义在 `chaoxing-ops/references/paper-exam/`。

## 1. 两套系统（最高代价的坑）

- `mooc2-ans.chaoxing.com`：课程内在线考试、监考、试卷库；也有智能导入页 `.../qbank/smartimport`。
- `v10596.kaoshi.chaoxing.com`：线下纸考／网评，含考试管理／试卷管理／题库管理／考试扫描管理。
- **智能导入会跳到 mooc2-ans 再回跳线下 `zjSuccess`**——这是正常链路，不要在 mooc2-ans 里建线下试卷。本次最初把线下考试误判为线上，浪费了一轮；旧 mooc2-ans 试卷库里的 A 卷是进错系统建的，未删。
- 判线上／线下见 `chaoxing-ops` P6与 SKILL.md 阶段 0。

## 2. 线下字段：`_lx1` 后缀

- 发布页线下字段 **id 带 `_lx1` 后缀，name 不带**：
  - `input#startTime_lx1`（name=`startTime`）、`#endTime_lx1`（name=`endTime`）、`#limitTime_lx1`（name=`limitTime`）、`#passingStandard_lx1`（name=`passingStandard`）。
  - 勾选框：`#multiHalfScoreCheckbox_lx1`、`#anonymousReview_lx1`、`#reviewFastAllocationCheckbox_lx1` 等。
- 页面上另有隐藏的 `input[name=startTime]`／`limitTime=120`（线上遗留值）。**本次报错"考试开始时间不可为空"的根因就是填了隐藏的线上字段，而线下读的是 `_lx1`。**
- 用 id 定位（`document.getElementById('startTime_lx1')`）最稳；按 name 选会命多个（线上隐藏 + 线下可见）。

## 3. 时限不能大于起止时间差

- 报错："时限不能大于起始时间差"。窗口 16:00–17:30 = 90 分钟，但答题时长填了 120。
- 修法：时长改 90（或与用户确认缩短／延长窗口）。终检 B3 必查。

## 4. UEditor 须知：退回第一步会重置

- PC 端与移动端须知各一个 UEditor 实例（`UE.instants[0]`=`examPCNotes`、`[1]`=`examNotes`）。
- **从第二步返回第一步再进第二步，实例重新初始化，之前追加的"地点／主副监考"全部丢失**，只剩默认文字。
- 修法：在第二步用 `window.UE.instants[k].setContent(完整内容)` 重新写入，两端都写，再核对。
- 不要用 `UE.getEditor()`（会重渲染写不进去）。

## 5. "已添加考生 0 人"是显示假象

- 发布页显示"已添加考生0人"，但隐藏字段 `input[name=classids]` 已是正确班级ID（本次 `155688692`）；发布后考试管理列表考生人数 63、考生来源"智能制造装备—智能23"，证明添加成功。
- 根因：平台读不到 `data-studentcount` 之类属性导致的显示 bug。
- **不要因此重新添加**——会造成重复考生。以隐藏 `classids` + 发布后考生管理页实测人数为准。

## 6. 发布按钮的位置

- `a#submitButton`（`.publishSubmitButton`，`onclick="pubishExam();"`）。
- 第一步它在 `div.l_setbtn.twoStep` 里，`display:none`、零尺寸——在第一步用 `page.click('#submitButton')` 会报 "`none can receive input; element has a zero-sized bounding box`"。
- 必须先点 `a.nextStep` 进入第二步，按钮才可见可点。
- 提交后 `pubishExam()` → `examlx==1` → `pubishExamlx1()`。

## 7. 通知文案与输入框

- 发布成功弹窗"考试发布成功，是否发放考试通知？"→"是"→"发送通知"对话框。
- 标题框 `input#notice_title`（name=`text`）；**页面多处 `input[name=text]`**（含考试等级名称"优秀"等），`querySelector('input[name="text"]')` 会选错元素。用 id。
- 正文框 `textarea#notice_context`。
- 按 Q6 写文案：不出现 A/B 卷。默认标题是"新建试卷<时间戳>考试通知"，必须改。

## 8. 题号与透题（2026-12-01 重写：归类≠编号，曾因此错发考试）

> 本节是踩坑速记；规则、关键词、原子操作与修复路径的**单一事实源是 `references/question-numbering.md`**，两处不一致以专题页为准。

- **两个独立开关，别混为一谈**：
  - 「题型设置：按题型归类／不按题型归类」——只决定题目是否按题型分块展示；
  - 「题目序号：连续编号／按题型编号」——才决定题号是否在每个大题从 1 起。
  - **「按题型归类 + 连续编号」是错卷**：单选 1-10、多选 11-15、判断 16-25、简答 26-30、应用 31-34；答题纸与成绩表会跟着错。
- **系统支持两种编号**，默认连续；需要每个大题从 1 起时，必须在试卷编辑页点 `.serialNumberMode[value="1"]`，隐藏 `#serialNumberMode` 从 0→1，预览立即重置为 1 起；再点「完成」。发布前跑 `scripts/check_question_numbering.py --snapshot <快照.json>`，FAIL 禁止发布（7 个回归测试覆盖连续编号/跳号/重号）。
- **已发布卷改不了**：编辑页 URL 带 `edit-grouppaper=true`、顶部「该考试已发布，无法添加删除题目或修改分值」、`.serialNumberMode` 带 `class_checked_disable`，点击函数直接 return。不要在答题纸编辑器找开关（I10 已证伪），也不要直接改已发布卷。
- **修复路径（I11）**：试卷管理「复制」目标卷 → 编辑副本（无 `edit-grouppaper=true`）→ 设「按题型编号」→ 完成 → 用副本重新发布；旧卷改名作废或删除旧考试；答题纸继承新编号，按 I9 补勾学号+座位号，重新发通知（新考试码）。**不要只在原考试上改题号或换导入 Word 的编号——源头开关没变，预览还是连续号。**
- 批阅按题单独给分，题号分块不影响给分。
- 导入前做透题检查：本次第1题与第14题考点重复 → 第14题换成振动 RMS／峭度判断题；第13／15题轻微同考点但保留。
- 分值方案：Word 底稿不写分；导入页 24 个 `input[name=score].score_input` 填分；方案 8×2+4×2+6×1+4×10+2×15=100。

## 9. 课程名称／批次／场次

- `verifyCourse`／`verifySemester`／`verifyBatch` 三个隐藏字段均为 0 → 选填，不校验。
- 教务下拉无数据时无法填写；用户核查后决定留空。学期默认带"2026-2027学年第一学期（当前学期）"。
- 不要因为用户曾说"把该填信息填成全的"就硬填不存在的下拉项——先查 verify 标志和下拉数据，再向用户说明。
