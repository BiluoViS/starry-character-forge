# 创作源字段契约

`source.json` 是作者编辑权威，格式为 `starry_character_forge_v1`。它不等于 `.starry` 包协议，也不承载宿主单局记忆。本文是字段、枚举、默认值与引用规则的唯一规范；其他文档解释创作和验证方法。

模板、样例与输出均使用 `.json`。纯文档版与工具版中的 JSON 逐字节取自同一维护源，采用 UTF-8 裸正文，无围栏、重复键、注释、尾逗号或非有限数字。

## 顶层对象

| 字段 | 类型与要求 |
| --- | --- |
| `schema` | 固定 `starry_character_forge_v1`。 |
| `brief` | 对象，见下文。 |
| `sources`、`evidence` | 数组；纯原创可为空，原作事实必须有实质证据。 |
| `units` | 非空对象，键为稳定内容单元 ID。 |
| `conditions` | 对象；没有条件时为 `{}`。 |
| `card` | 标准 CCv3 `chara_card_v3` / `3.0` 骨架。 |
| `worldbooks`、`behaviors` | 数组；无对应内容可为空。 |
| `profile` | 作者分析对象，不注入运行提示词。 |
| `modeling` | 可选人物审读对象；缺失时人物审读为 `not_executed`。 |
| `audits`、`revision_notes` | 数组；分别保存默认暴露面词表与[修订记录](#修订记录)。 |

`brief.id`、`brief.skill_name` 使用小写字母、数字及单连字符，后者长 2–64 字符。`name / work / language / version / timeline / user_identity / relationship / shared_history / experience` 均为非空字符串。用户未指定时期、身份或开场时的默认选取与身份适配见[来源与范围](evidence-and-scope.md)与[人物建模](character-modeling.md)。`authored_at` 是真实带时区 ISO 8601 时间；未知则省略或为 `null`。

`brief.origin` 必填 `canon` 或 `original`。前者涵盖原作复刻与衍生；后者仅指没有外部原作文本的纯原创角色，另需非空 `originality_statement` 说明作者定稿范围。没有搜到台词不能改成 `original`。教学合成素材在 `profile` 明示，不冒充真实原作。

## 来源与证据

来源含唯一 `key`、`url`（可为可回读本地材料定位）、`retrieved_date` 或 `retrieved_at`、`acquisition`。取得状态为 `body / partial / historical_excerpt / snippet / index / empty / redirect / unavailable`；仅前三者可支撑已确认事实与对白。`revision`、`sha256` 仅在实际取得或计算后填写。

证据含唯一 `id`、有效 `source_id`、非空 `locator / excerpt / kind / scope`。`excerpt` 始终保存所引用的一手原句，非连续的多个片段必须分别登记，不拼成同一条连续原文。`excluded` 开头的证据不可支撑运行内容。留出证据可只供测试、不被运行单元引用。

对白使用 `kind: story_dialogue`，另含原句语言 `language`、`scene`、`tone` 与非空字符串数组 `speakers`。当原句语言与 `brief.language` 不同时，保留原句 `excerpt` 与原句 `language`，在 `story_dialogue` 上登记可选 `translation` 对象（三个子字段必填）：

```json
{
  "translation": {
    "language": "zh-CN",
    "text": "忠实模型译文……",
    "kind": "model_translation"
  }
}
```

要求 `translation.language == brief.language`、`translation.text` 非空、`translation.kind == "model_translation"`；缺失或不合规直接报错。原文与选用译文均不含模板变量；同语种始终取 `excerpt`。不另造 `source_excerpt`、`source_language` 或 `profile` 私有译文账本。

纯原创角色可用 `kind: author_draft` 登记可回读的作者定稿或冻结情境，供人物审读的 `contexts`、`tensions`、`tests` 引用。该材料不是原作佐证；`kind: original` 单元仍使用 `evidence_ids: []`。

## 内容单元

每个单元包含 `text / kind / support / evidence_ids / depends_on / policy / layer / scope / review`。引用只允许单键对象 `{"$ref":"unit-id"}`。引用及依赖必须存在，ID 列表不重复，依赖图无环。

| `kind` | `support` | 证据 |
| --- | --- | --- |
| `fact` | `direct / insufficient / conflicting` | 已确认事实需非空证据；残缺与冲突只留作者侧。 |
| `interpretation` | `inferred / insufficient / conflicting` | 已确认推演需实质证据。 |
| `original` | `original` | `evidence_ids: []`；作者定稿不伪造出处。 |
| `policy` | `policy` | `evidence_ids: []`；作者规则不借原作背书。 |

- `layer`：`character / world / faction / personal / author`。
- `policy`：`default / author_only / excluded` 或已声明的条件 ID。
- `review`：`pending / reviewed`；格式检查不自动更新语义审读状态。
- `scope`：非空，说明作品版本、时期、角色视角及关系适用范围。
- `text`：非空；仅被 `system_prompt` 或 `post_history_instructions` 引用的默认 `character` 策略单元允许 `""`，空值不能借到其他运行位置。

同一主张在同一范围内只维护一份。组合投射通过 `depends_on` 声明依赖。运行单元及其整个依赖闭包不可包含 `author_only / excluded`、`layer: author` 或未解决的支持度。

## 条件依赖

条件 ID 不得使用 `default / author_only / author-only / excluded`。每个条件含非空、无剧透的 `label / requires`、`default: false` 和可选 `requires_conditions: []`。前置条件引用必须存在且无环。

默认单元只依赖默认单元；条件单元可依赖默认、自身及其明确声明的前置条件传递闭包。宿主须同时核验整个前置闭包，未知条件或状态按未解锁处理。自然语言 `requires` 解释创作意图，不授予模型自行修改状态的权限。

不新造 `internal_only`、`disclosure` 等未实现字段。开局即应影响角色判断的个人经历与禁言反应，用避开受保护专名的行为化表述放进 `policy: default` 的 `card-personality` 或默认行为；高信任才需装入上下文的完整私事与深谈方式放进条件个人背景与条件行为；高信任可改变情绪与倾诉深度，但不会自动解除原作中的禁言设定。

## 卡片投射与例句

`description / personality / scenario / first_mes / mes_example / system_prompt / post_history_instructions` 均引用单个默认 `character` 单元。`alternate_greetings / group_only_greetings` 为数组，非空成员也必须用相同引用；输出时展开为字符串。

简介建议用 Markdown-KV；人格建议按“核心关切与取舍 / 可观测行为规则 / 表达风格与禁区”组织。格式服务人物，不是跨宿主协议要求。开放身份卡的常驻 `scenario` 保持中性在场缘由，不写死初见陌生来客。开场须给出具体可接续的小事件，停在角色自己的行动与台词，不代写用户。`system_prompt` 默认空；外部特殊定制须含 `{{original}}` 并独立验端。

### 剧情原文例句

原作轨：`mes_example` 为 `fact / direct`，按不重复的 `evidence_ids` 顺序选取每条 `story_dialogue` 的目标语言文本（同语种取原样 `excerpt`；跨语种默认允许忠实翻译，取 `translation.text`），为每段加 `<START>\n`，段间用一个 `\n` 连接，不加“模型译文”句头。逐字保留说话者、标点和内部空行；禁止加入原文没有的说话人、提问或情节，不以 `{{user}}` 替换原作人物。模型译文按批次词表统一译名；已有同语种译本若专名与统一词表冲突，优先回到外文原句另译或换用对齐片段，不改写现成译本后冒充逐字引文。优先取当前时期附近、语境不同的 2–4 段对白；会误导模型错判当前状态（如让沉睡或退场人物看似在场活动）的旧对白应替换，确需保留时摘录上下文自身须明确其为往事。语料不足报告 `selection_gaps`。

原创轨：仅 `brief.origin: original` 可用 `original / original`，无证据挂名；采用 `<START>\n` 分隔的 2–4 段定稿片段，有明确角色姓名，不写成当前用户既成前史。自动检查能拦模板变量，语义前史仍需人工审读。

角色 Skill 的 `examples-default.md` 在说明性文件头后原样放入同一正文，不再独立维护或替换宏。

## 世界书

每本含唯一 `id`、`layer: world | faction | personal`、`reference_type: reference | embedded` 与 canonical `data`。只建非空书。`reference` 仅用于绑定已确认真实 `id`、不可变 `pinned_revision` 且内容匹配的共享世界书；尚未核实的书一律使用 `embedded`（同作品批次有计划公共书时，按基准固定 `id` 与职责边界构建非空 `embedded` 书），不得捏造版本号，也不在 `source.worldbooks[]` 中手填 `pinned_content_digest`（Forge 在有 `pinned_revision` 时按装配的世界书自动计算绑定摘要；更新共享修订需显式选择，不能暗改旧存档）。

每条使用唯一字符串 `uid`（推荐带书名前缀的连字符 ID）；数值 `id` 属外部方言的往返元数据，不作为 Forge 身份。`content` 引用同层单元。`enabled` 是作者的独立启用开关：参与召回的条目设为 `true`，手动停用设为 `false`。条件单元是否可召回由宿主资格决定。

`keys / secondary_keys` 为字符串数组，按 Starry 的关键词匹配规则处理；`enabled / constant / selective` 为布尔值。`position` 使用 Starry 规范字符串，新建动态条目默认 `after_char`；其位置由宿主预设锚点决定，不等于历史末尾。`insertion_order` 只控制排列，独立 `budget_priority` 控制同预算层内保留次序。正文首句应含明确实体，不能依赖注释理解；不使用 `@@` 或可执行代码表达控制规则。

运行投射身份需携带资产 ID、内容修订、`unit_id` 与适用范围。`unit_projection_map` 只登记实际投射的单元，不把仅有依赖关系的单元谎报为已注入。相同文字但身份或范围不同不可模糊去重。

Forge 展开的独立 `.worldbook.json` 顶层仅为 canonical `data`（`name / description / scan_depth / recursive_scanning / extensions / entries`），书级绑定信息留在包绑定元数据，不平铺到世界书文件根对象。每条 entry 顶层（非 `extensions` 内）保存 `unit_projections`（每项含 `asset_id / revision / unit_id / scope`）与 `eligibility`（含 `required_conditions / min_stage / speaker_scope`）。`speaker_scope` 为字符串数组，Forge 默认生成 `["*"]`，宿主也支持按具体发言者 ID 数组判断；不使用 `"public"`、`"shared"`、`"faction"` 等字符串方言。阶段是宿主确认的已达阶段标识，不按字符串大小比较。Forge 从单元策略生成完整条件依赖闭包；条件正文即使被手动启用，也须通过资格过滤。固定修订绑定同时保存 `pinned_revision` 与 `pinned_content_digest`，正文不符时拒绝装载；摘要用于检测内容变化，不是权限签名。

## 角色 Skill

`behaviors[]` 每项含一个有效 `unit`；按该单元策略归组。条件背景来自个人世界书实际引用的单元，不通过 ID 前缀猜测。

生成的 frontmatter：

| 字段 | 契约 |
| --- | --- |
| `name` | 等于 `brief.skill_name` 与目录名。 |
| `description` | 1–1,024 字符，第三人称说明作品、角色、时期、触发场景与不适用范围；无剧透。 |
| `content_version / language` | 来自 brief。 |
| `eager_paths` | 独立使用：角色核心、例句及有内容的默认行为。 |
| `hosted_eager_paths` | 原生已载卡片时的默认行为增量；无增量必须显式 `[]`。 |
| `conditional_paths` | 条件 ID 映射到 `requires_condition` 与非空 `files`；只含实际文件，没有条件时为空映射或省略。 |

三个路径字段使用单行 JSON 数组或对象作为 frontmatter 值；保留显式空数组。路径为安全相对路径，默认与条件清单不重叠。`load_mode: eager | conditional_only` 是绑定配置，独立于 `activation` 的启用时机；它决定原生装载默认增量还是仅已解锁分支。不把独立用的全量核心重复注入卡片宿主。宿主提示词与工具可读文件使用同一次资格判定；没有可信解锁状态时，条件文件保持关闭。

## 审读与执行记录

`modeling.schema` 为 `forge_character_model_v1`。包含 `contexts / patterns / expression / tensions / tests / review`。

- context：`id / event_key / situation / timeline / relationship / evidence_ids / origin / independence_note / review`。原作情境用 `canon` 并绑定证据；原创情境用 `original`，由作者确认并写明独立事件。
- pattern：`unit_ids / scope / context_ids / sees_first / tradeoff / changes_mind_when / failure_mode / boundary / counterevidence_search / counterevidence_ids / gates / disposition`。状态为 `candidate / confirmed / situational / rejected`。三门为 `recurrence / generative / distinctive`，每门含 `status / reason`。生成性与区别性通过时按[人物审计](model-review.md)补齐对应实测引用或作者对照依据。有 `not_executed` 时不得 `confirmed`。
- expression：`unit_ids`、`dimensions`（`cadence / information_order / certainty / humor / relationship_shift`）及 `limits`；每维含观察和证据引用，原创可用明确的作者裁决 `author_basis`。
- tension：每项写齐 11 个标准键 `id / kind / unit_ids / scope / left / right / left_evidence_ids / right_evidence_ids / cost / boundary / preservation`。`kind` 仅限 `temporal | contextual | inherent`（成长或阶段前后形成的张力用 `temporal`，无 `developmental`）；`unit_ids` 引用实际存在的单元，`scope` 取 `default` 或已声明的条件 ID 并与所引单元 `policy` 对齐（不填版本轴或人格分类）。原作两侧均提供实质证据；纯原创保留 `left_evidence_ids`、`right_evidence_ids` 数组（允许 `[]` 或 `author_draft` ID），并额外用一个 `author_basis` 字符串同时说明左右两侧设计依据（无 `left_author_basis / right_author_basis`）。确无依据时写 `tensions: []` 和非空 `tension_absence_reason`，不为凑项制造矛盾。
- test：`id / kind / purpose / unit_ids / evidence_ids / prompt / expected / failure_signals / run`。`kind` 为 `known_answer / adjacent / voice_blind`，已知题用 `context_ids` 绑定与角色来源一致且共享证据的已审情境。已用于模式、反证、声线或张力的材料只能作重建。用途对应 `reconstruction | held_out / extrapolation / blind`。`prompt` 直接给演员一句现场台词或一个即时处境，一题只测一件事，不写第三人称分析问句或拼盘多问。盲辨用 `candidates` 保存预先冻结的候选 ID；`target_candidate` 指向其中代表当前角色的 ID，仅作者和审读工具可见。字段缺省时工具用 `brief.name` 匹配目标，使用中性候选 ID 时须显式填写。

未运行记录只需 `{"status":"not_executed"}`。已运行记录需 `status / subject_sha256 / executed_at / actor_model / actor_family / judge_model / judge_family / parameters / sample_count / samples / finding`。机评至少三份独立样本，且评演家族不同；各样本保存 `id / injected_text / transcript / finding / status`。盲辨另存每份样本实际 `candidate_order` 与 `blind`：去标记文本、移除标记、候选、猜测、理由、裁判上下文及独立评估标记。随机顺序由真实执行器产生并记录，不能用手填数组证明随机化。

`review` 含 `status / reviewer / reviewed_at / finding / subject_sha256`。`audit-model` 输出三类 SHA-256 摘要：

| 工具输出 | 摘要输入 | 用途 |
| --- | --- | --- |
| `source_subject_sha256` | 去掉整个 `modeling` 的作者源 | 比较作者源；`diff` 以 `before_subject_sha256` / `after_subject_sha256` 报告同一口径。 |
| `test_subjects[<test-id>]` | 作者源摘要与去掉 `run` 的当前用例 | 写入对应 `modeling.tests[].run.subject_sha256`；核对该用例的真实执行回执。 |
| `review_subject_sha256` | 仅去掉 `modeling.review` 的作者源，保留测试回执 | 写入 `modeling.review.subject_sha256`；核对整体人物审读。 |

摘要由工具计算；真实执行或审读完成后，使用对应摘要登记回执。

## 召回与暴露面审计

`trigger-cases.json` 使用 `forge_trigger_cases_v1`；每项含唯一 `id`、非空 `intent / basis`、有序字符串数组 `history` 与 `mode`。编写用例时显式填写 `expected`，验证无召回写 `[]`。Forge 将缺省的 `expected / forbidden / enable_entries / disable_entries / disabled_books / unlocked_conditions` 都按 `[]` 处理。

`unlocked_conditions` 模拟宿主已核验的当前存档条件；关键词与 `enable_entries` 都不能替代解锁。存在前置条件时，测试显式列出实际已达的每个条件。

`exact` 要求激活集合等于 `expected`；`constraints` 要求包含 `expected` 且不含 `forbidden`。条目和条件列表引用有效、无重复；`disabled_books` 按书 ID 集合处理。`expected` 与 `forbidden`、`enable_entries` 与 `disable_entries` 分别不相交。

`audits[]` 含唯一 `id`、`scope: default`、非空字符串数组 `forbidden` 与可选 `note`。仅扫描默认暴露面（卡片全部字符串字段、默认世界书正文及可见注释、Skill 入口与默认文件），不扫描条件条目的关键词，也不是运行时的角色发言权限控制。条件条目可用准确秘密专名作关键词，但须避开独立的高频日常泛词。词表不能替代同义剧透审读。

## 修订记录

首版新建保持 `revision_notes: []`。增量修订时，新增记录固定写齐以下四个键（现行 Forge 将 `revision_notes` 原样复制到验证报告的 `targeted_changes`）：

| 字段 | 类型与要求 |
| --- | --- |
| `version` | 本次修订后的内容版本，非空字符串（与更新后的 `brief.version` 一致）。 |
| `recorded_at` | 实际记录时间，带时区的 ISO 8601 字符串。 |
| `summary` | 改了什么、为什么改，非空字符串（不使用 `note / reason / changes` 等异名键）。 |
| `affected_unit_ids` | 直接修改及传递受影响的单元 ID，去重字符串数组；不涉及单元时用 `[]`。 |

```json
{
  "version": "1.1",
  "recorded_at": "2026-12-01T16:00:00+08:00",
  "summary": "补充不预设初见的第二备选开场与浮木异常开场，适配同作熟人与开放人设接入。",
  "affected_unit_ids": ["card-alt-greeting-1", "card-alt-greeting-2"]
}
```

存量作者源中的旧格式历史记录保留原样，新修订在数组末尾追加四键对象；确需显式迁移重建时保留原记录内容，**严禁补造未知的时间、版本号或影响范围**。

## 目录与侧车

Forge 输出固定为 `character/<id>.card.json`、`worldbooks/<book-id>.worldbook.json`、`skills/<name>/` 与 `<id>.starry`；`authoring/` 保存源、用例、依赖影响和验证；`profile/` 与 `sources/` 是作者侧车。`build-input.json` 为工具中间描述，`inventory.json` 记录发布目录成员。所有引用只使用安全相对路径；完整目录结构由构建器与 inventory 共同核验。
