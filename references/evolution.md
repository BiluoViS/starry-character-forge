# 增量更新、纠偏分流与审读失效

新章节、勘误或表现纠偏到来时，先判定信息归属，再定点修改；用户明确要求重写时可重组表达，但仍保护已确认事实与人物张力。通过 `assets/correction-record.template.json` 与[修订记录](source-format.md#修订记录)记录变更。

## 一、第一步：权威边界分流（`authority_boundary_check`）

动笔前先判定反馈或新增信息所属的权威层：

| 反馈或新增信息性质 | 正确归属层 | 处置规则 |
| :--- | :--- | :--- |
| **单局会话事件、用户临时偏好或虚构扮演台词、存档内关系与线索推进**（如“今晚约好去北栈桥”“记住我不吃辣”） | **宿主会话记忆 / 当前存档状态**（包外运行时） | **不写回 `source.json`、角色卡、世界书或角色 Skill**，防止跨用户与跨存档串线，也不从虚构扮演台词反推真实用户画像。 |
| **原作新章节或新语音、事实考据纠错、条件隔离漏口修复** | **`source.json` 证据与事实单元** | 登记新 `sources` / `evidence`，核对默认 `timeline` 是否调整或放入可选条件。 |
| **经作者确认的表达偏离修正与取舍细化**（如“面对质疑时的回应偏离该人物一贯的关切与分寸”） | **`source.json` 推演或行为单元** | 定点修订对应 `card-personality` 或 `behavior-*` 单元，补充反证或测试探针。 |

## 二、第二步：先对照再定点改写

1. **最小改动面**：回读当前版本的关联 `evidence`、`units` 与 `modeling.tensions`，只修改受新证据或纠偏影响的单元，保留未波及单元的稳定 `unit_id` 与已核实内容。
2. **保护双侧张力与历史留痕**：核查局部修改是否误伤 `modeling.tensions` 中双侧有据的矛盾。若新资料推翻了旧推演，将受影响单元标为 `support: conflicting | insufficient` 或 `policy: excluded`，停用证据转入 `excluded` 前缀标记并在 `evidence_changes` 说明原因，不无痕删改历史依据。

## 三、第三步：传播依赖影响并登记修订记录

局部修改后不得沿用旧版通过记录：

1. **追踪波及范围（`impact`）**：用 `starry-forge diff` 或沿 `depends_on` 与 `$ref` 追踪下游单元，列出受影响的卡片字段、世界书条目 `uid`（记入 `worldbook_entry_uids`）及角色 Skill 文件，重建对应资产。
2. **更新受影响回执（`invalidation`）**：
   - 将有变动或受传递依赖影响的单元置为 `pending`，回读原文和适用范围后重新审读。
   - 比较修改前后的 `audit-model` 输出。`source_subject_sha256` 变化会改变已有用例的摘要；各 `run.subject_sha256` 与当前 `test_subjects` 不符时重跑对应用例。`modeling.review.subject_sha256` 与当前 `review_subject_sha256` 不符时，将总体审读置为 `not_executed`。仅更新真实测试回执同样会使旧的总体审读摘要失效。
   - 召回用例与多轮体验属独立验收；按修改涉及的资格、条目与场景范围重跑，不用人物审读摘要代替。
3. **追加标准四键 `revision_notes`**：
   - 更新 `brief.version`（及 `card.data.character_version`），在 `source.revision_notes` 末尾追加 `{ "version", "recorded_at", "summary", "affected_unit_ids" }` 对象，其中 `affected_unit_ids` 填入本次直接修改及传递受影响的去重单元 ID 列表（不涉及单元时填 `[]`）；实际验证结果单独登记。
   - 存量包中的旧格式历史记录保留原样，不无故改写；若因重建做显式迁移，须保留原有历史信息，**严禁凭空补造未知的时间戳、版本号或影响范围**。
