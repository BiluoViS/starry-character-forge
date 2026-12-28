---
name: starry-character-forge
description: 依据可追溯资料创建、复查和修复角色卡、按归属分层的世界书与角色演绎 Skill，交付单一创作源和可复跑样包。用于角色制作、角色包复核、剧透与人设漂移排查；不用于直接扮演、游戏攻略或宿主产品开发。
---

# Starry Character Forge

先确认任务形态与出稿边界：
- **新建（含批量建源）**：从角色一手资料与空白模板开始。**批量建源**模式只交付闭合的 `source.json` 与 `trigger-cases.json`（按需附专属实聊用例）及复跑命令，由 `starry-forge` 自动展开完整资产，不在对话中重复手写三端副本；仅在无工具入口且用户明确要求完整静态产物时，按 Forge 标准输出形态逐文件展开。
- **只读复查**：仅报告问题位置、依据与修复建议，不改写原资产。
- **授权修复**：基于当前版本定点改动，保留未受影响的事实、表达与人物张力。

## 对象与权威

| 对象 | 负责什么 |
| --- | --- |
| `source.json` | 唯一作者源：任务书、证据、内容单元、条件、投射关系与审读记录。 |
| CCv3 角色卡 | 自足的身份、时期、初始关系、核心取舍与关系反应、具体开场与声线例句。 |
| 世界书 | 按 `world / faction / personal` 归属存放按需静态事实；只建有内容的书。 |
| 角色演绎 Skill | 独立使用所需的基线、行为增量与条件分支。 |
| 宿主状态 | 包外的会话记忆、存档进度与经宿主核验的解锁状态。 |

三类静态资产引用同一批内容单元。区分**角色已知、对外披露限制与条件背景召回**：开局即影响判断的经历与禁言反应写入默认人格，高信任只改变倾诉深度与背景装载，不决定角色是否知晓自身核心经历，也不解除原作禁言。单局承诺与用户偏好不写回公共资产；可下载包内的全部内容均视为公开，不收录平台独占机密。

## 按需读取与制作

1. **定范围**：读任务书、[创作源契约](references/source-format.md)及（若有）[作品批次基准](references/integration-and-sharing.md#作品批次基准)。用户未指定时期、身份或开场时，由 Skill 按资料完整度、人物代表性与可互动性选定阶段并简述依据（“主线章节”指正史路线而非最新章），按开放或锁定身份规则设计可接续开场。复制 `assets/authoring-source.template.json`，模板空值不是成品。
2. **取证**：按[来源与范围](references/evidence-and-scope.md)读取正文，核实摘录真实存在、定位对应且完整支撑主张；非连续原文分开登记。同语种对白逐字摘录；跨语种保留原文 `excerpt` 并独立登记忠实 `model_translation`。
3. **建模**：按[人物建模](references/character-modeling.md)写清具体取舍、关键关系带来的判断差异与双侧张力（`temporal / contextual / inherent`），保留反对、固执或发脾气等有据锋芒，不套用“被纠正就认错、被拒绝就退让”的通用助手人格；按[人物审读](references/model-review.md)用单情境现场台词设计测试，未运行保持 `not_executed`。
4. **分配内容**：按[世界书制作](references/worldbook-authoring.md)与[角色 Skill 投射](references/role-skill-authoring.md)分配静态事实、行为与条件。未核实真实共享书 ID 与不可变修订时一律用 `embedded`（同作品批次按计划公共书统一 `book_id` 与范围，无内容不建空书）。先写召回预期（含锁定阻断、解锁命中与日常泛词防误触），再跑 matcher。多角色或同作品批次任务加读[联合知识](references/integration-and-sharing.md)。
5. **校验与构建**：纯文档模型环境完成静态建源与语义自查，工程、宿主和模型实测保持 `not_executed`；回收后本地对每张执行 Forge，按[验证与发布](references/validation-and-release.md)分别核验工程、运行和效果。先让校准批通过，再扩大建源；后续批次可先全量回收再集中跑脚本。失败定位到文件、单元或用例，按[错误索引](references/error-checks.md)回查；不倒改预期刷通过。
6. **交付**：按[Starry 适配](references/starry-adapter.md)回读最终资产与绑定，从 ZIP 核对 inventory；批量建源交付作者源、召回用例与构建命令，不手造世界书方言。
7. **增量修复**：新资料或反馈按[增量更新](references/evolution.md)分流，沿依赖定位改动与失效回执，按四键契约追加 `revision_notes`。任务包含线上发布或历史复验时加读[平台验收](references/platform-publication.md)。

需要理解闭合结构时按需查虚构教学素材：原创与基础闭合查[最小原创作者源](assets/minimal-runnable-example.json)及[配套召回用例](assets/minimal-trigger-cases.json)；跨语种对白、开放身份多开场与修订记录查[跨语种开放身份作者源](assets/minimal-canon-open-example.json)及[配套召回用例](assets/minimal-canon-trigger-cases.json)。业务角色样包与真实测试回执放在 Skill 外。

## 工具入口

工程规则由同一 `starry-forge` 实现。使用宿主提供的可信 `STARRY_FORGE_BIN`，无需在运行环境安装 SDK：

```sh
"$STARRY_FORGE_BIN" validate --source source.json --cases trigger-cases.json
"$STARRY_FORGE_BIN" draft --source source.json --cases trigger-cases.json --output /绝对路径/新草稿目录
"$STARRY_FORGE_BIN" verify-draft /绝对路径/新草稿目录
"$STARRY_FORGE_BIN" check-projections /绝对路径/角色输出目录
"$STARRY_FORGE_BIN" build --source source.json --cases trigger-cases.json --output /绝对路径/新目录
"$STARRY_FORGE_BIN" verify /绝对路径/角色输出目录
"$STARRY_FORGE_BIN" audit-model --source source.json
"$STARRY_FORGE_BIN" audit-model --source source.json --require-ready
"$STARRY_FORGE_BIN" diff --before 旧版/source.json --after 新版/source.json
```

Windows PowerShell 用 `& $env:STARRY_FORGE_BIN` 替代上述程序位置。带工具的分发包可运行 `python3 scripts/forge.py`，参数相同。两种入口均不可用时，完成静态创作与语义自查，如实记录未执行的工程检查。

输出父目录须存在，已有发布目录不会覆盖。`build` 可以生成待审样包；工程成功不授予人物效果通过。

## 交付判据

- 每项事实能回到实际正文且完整受证据支撑，非连续引文不拼接，原文与译文、推演、原创性质清楚区分。
- 卡片与 Skill 例句同源且符合当前时期状态；核心经历与禁言在默认层约束判断，条件正文不泄漏至默认表面。
- 社区首版每张必过核心事实、人物辨识度、具体可接续开场与实际可导入；抽样实聊与独立机评按实况分列，不伪造 `passed`。
- 空白字段、完整张力键表、修订记录四键、路径清单、范围与枚举按唯一字段契约核验。

## 复查、修订与批次

1. [逐项裁决](references/review-and-adjudication.md)前先读实际资产和当前作者源。确认错误、合理保留、证据不足分别记录在 [裁决单](assets/review-finding.template.json)。依赖关系不能证明重复注入，须核对最终提示词。
2. 按[语义审读](references/semantic-review.md)逐处核验原文、反证与同义表达。语义台账与原生人物审计分别通过才可声称两项完成。仅改审读状态不能代替读原文。参见[回归反例](references/incident-regressions.md)。
3. 保留唯一作者源。旧源先核实 brief.origin 为 canon 或 original，禁止猜填。按[人物审计](references/model-review.md)绑定生成性和区别性测试，保留实际问答。作者对照不能算作独立盲辨。
4. [批次与草稿](references/batch-release.md)只处理明确清单。审读材料、原文与旧版本留在角色工作目录外，不打入运行资产。内置文档不含 Python 辅助脚本，缺少入口时按清单人工核对并明确未执行项。
