# 错误定位索引

先定位实际文件、单元或失败轮，再按下表回到唯一规则。不要因形式相似而批量改稿。

| 可观察的错误 | 核对与处理 |
| --- | --- |
| 摘录没有写衣着却标为直接事实，或把同章不相邻的几句拼成一条连续 `excerpt` | [来源与范围](evidence-and-scope.md)：核实引文真实存在且支持整条主张；非连续原文分条登记。 |
| 跨语种把译文塞进 `excerpt`、在 `profile` 另设私有账本，或改写现成中译专名仍标逐字摘录 | [例句契约](source-format.md#剧情原文例句)：原文留 `excerpt`，译文记入 `story_dialogue.translation`；现成译本冲突时回外文重译或换段。 |
| 原作例句补了提问、把原人物改成用户，或旧对白让沉睡/退场角色看似仍在场 | [例句契约](source-format.md#剧情原文例句)：恢复逐字摘录，优先取当前时期附近对白，保留真实语料缺口。 |
| 角色核心经历与禁言被当成解锁前角色自己都不知道的知识 | [条件依赖](source-format.md#条件依赖)与[人物建模](character-modeling.md)：开局影响判断的经历与禁言反应写进默认层，条件只控倾诉深度与详细背景。 |
| 默认人格提到秘密位置，条件标签说出秘密名称；或条件词条避开专名却用“生日/姐姐/睡不着”等泛词导致解锁后常亮 | [条件依赖](source-format.md#条件依赖)与[世界书制作](worldbook-authoring.md)：默认面去秘密词；条件词条收准确专名、给日常泛词加语境约束。 |
| A 条件依赖 B，但没声明前置条件 | [条件依赖](source-format.md#条件依赖)：核实应联动还是拆分，检查整个传递闭包。 |
| 所有角色都被写成“被纠正就认错、被拒绝就退让”的好说话助手，或重要关系只剩头衔 | [人物建模](character-modeling.md)：区分不代写用户与顺从用户，保留有据的反对、固执、温柔与关系反应差异。 |
| 开场只剩“你好，需要帮忙吗”，或开放卡常驻 `scenario` 写死“初见陌生来客”导致同作熟人人设及非初见备选开场冲突 | [人物建模](character-modeling.md)：提供具体可接续小事件，开放身份卡常驻场景保持中性在场缘由、兼容非初见切口，并按作品与时期相容性适配关系。 |
| `tensions` 漏写 `kind / unit_ids / scope`，误填非法的 `developmental`，或拆成 `left_author_basis` | [审读记录](source-format.md#审读与执行记录)：写齐 11 个标准键，`kind` 仅用 `temporal / contextual / inherent`，原创统一用一个 `author_basis`。 |
| 测试 `prompt` 写成“某某会怎么回应？”的第三人称问句，或把两件事拼成“1）……2）……” | [人物审读](model-review.md)：直接给演员一句现场台词或一个即时处境，一题只测一件事。 |
| 未核实共享书却标 `reference`、捏造日期式 `pinned_revision`、同作品各窗口给公共书随意起名，或在对话中手写世界书方言（根部平铺 `id/layer`、`eligibility` 放进 `extensions`、`speaker_scope` 写成 `"public"` 字符串） | [世界书](source-format.md#世界书)与[作品批次基准](integration-and-sharing.md#作品批次基准)：无真实共享书一律用 `embedded` 并对齐计划公共书 `book_id`（无内容不建空书）；批量建源只交源与用例，由 Forge 统一展开。 |
| `revision_notes` 混用 `date / note / reason`，或迁移历史源时补造未知时间与影响单元 | [修订记录](source-format.md#修订记录)与[增量更新](evolution.md)：新记录固定使用 `version / recorded_at / summary / affected_unit_ids` 四键；旧记录保留原样，不伪造缺失历史元数据。 |
| 空 system prompt 被拒绝，空世界书却通过 | [单元](source-format.md#内容单元)与[世界书](source-format.md#世界书)：区分允许的空值与无效空产物。 |
| 原创角色被要求提供不存在的原作章节 | [人物审读](model-review.md)：使用作者确认的原创情境，不伪造证据。 |
| 门禁未执行，模式却已确认 | [审读记录](source-format.md#审读与执行记录)：保持 candidate，真实执行后再裁定。 |
| 没有默认行为却有悬空路径；卡片和 Skill 双倍注入例句 | [角色投射](role-skill-authoring.md)：按实际内容生成清单并区分双宿主。 |
| 首句“他曾任职”在多条命中时串人 | [世界书制作](worldbook-authoring.md)：正文自含实体与归属，不能依赖注释。 |
| expected 外多命中一条仍判 exact 通过 | [召回契约](source-format.md#召回与暴露面审计)：按集合相等判断，不能改预期掩盖误召回。 |
| 长关键词仍因共享双字误召回，或仅纯关键词测试通过便放行 | [世界书制作](worldbook-authoring.md)：读取完整 matcher 的命中原因，先裁定关联合理性，再修区分词与辅助条件；保留自然问法正例。 |
| 把真实伤害、技能倍率或强制退场当作剧情事实，或从单次处置推成无条件人格禁令 | [来源与范围](evidence-and-scope.md)：区分玩法证据与故事证据，限定推演的对象和情境，逐项补足主张依据。 |
| 字段 JSON 往返通过但应用里消失 | [适配与回读](starry-adapter.md)：继续核对导入、存储、导出及实际装载端。 |
| 相同 unit_id 的不同角色内容被删 | [联合知识](integration-and-sharing.md)：以资产、修订、单元及范围共同定位。 |
| 条件已“解锁”只因为摘要这么写 | [权威边界](evidence-and-scope.md)：解锁状态须经宿主核验，记忆不能改设定或状态真值。 |
| 三次好结果被称为统计显著，或测试答案进了提示词 | [验证与发布](validation-and-release.md)：分开信息量控制、留出材料与效果结论。 |
| 只看包内禁用开关便称秘密安全 | [证据边界](evidence-and-scope.md)：下载者可读全部文件，真机密不分发。 |
| 改一处后无关开场、空行或依赖修订也变了 | [增量更新](evolution.md)与[平台验收](platform-publication.md)：查完整投射差异并停止非预期发布。 |
