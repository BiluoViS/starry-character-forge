# 语义审读台账与漏修闭环

## 何时使用

新建、完整复查、语义修复进入本规范。台账是独立作者文件，不写进角色正文、不作为世界书或宿主输入。先独立执行语义台账 audit，再用原生 audit-model --require-ready 检查人物记录。后者不读取外置台账。结构校验与待审构建均不代表审读通过。

## 流程

1. 从当次真实 `source.json` 运行 `semantic_review.py init`，得到当前目标文本与指纹。它只盘点，没有替作者拆句或审读；全部内容仍未执行。
2. 人工把每个目标文本分解为可独立裁决的主张。一个载体段落可指向多条；一条语义主张可连接多个同义表述。为每个 `mention` 保存 JSON pointer、字符区间 `[start,end)`、原文片段及完整目标指纹。覆盖所有非空白字符只是漏项检查，不能证明拆分正确；标题、说明和作者策略也明确标 `policy/original`，不强行绑定原作。目标覆盖作者单元正文与适用范围、公开人物身份及卡片文本/标签、条件 label/requires、世界书名称/说明和条目注释/关键词/正文、建模与既定作者文本面；引用单元的正文只在唯一作者单元审读一次，不把 ID、结构化开关、扩展元数据或原始引文作新主张。旧全量台账若漏审这些目标，按真实新目标重新审读，不只补指纹。
3. 每条主张独立填写说话者、施事、对象、时期、条件、量词、因果、认知状态、事件、选项分支和行动状态。未知就写未知，不用空值或熟悉人名补位。
4. 回读实际证据文件足以判定的邻域。`readings` 保存 evidence ID/指纹、原文绝对路径/文件 SHA、明确编码、实际读取范围、审读者与带时区时间。`--evidence-root` 显式允许本次文件根，不自动扫描或联网。文件hash及引文命中只能验字节；邻域足够与语义支持仍由人判断。
5. 对反证选择 retain/narrow/split/downgrade/remove/pending，并写搜索范围和具体理由。没有搜索写“未搜索”，不能据此认证稳定模式。拒绝反证必须有时期/条件等证据，不能把每个反例都封为不算的特例。pending不关闭；被移除主张留外置历史，不继续占当前台账或角色知识。
6. 审读每个 mention，保留实际结论，而非统一“同步完成”。`coverage` 每个目标一项，写拆分说明、当前指纹、审读者与时间。长复合句未拆/邻域未读就是缺口，不用unit.review替代。
7. 联合审读初始身份、关系、共同历史与开场，填 `entry_review`：历史依据、没有重新初识、没有重演已完成事件、等待用户选择、职业不是唯一入口。
8. 修订先 `impact --before`。它追踪前后依赖、证据变更与**人工声明的语义组**；`candidates` 的共同证据不证明同义。额外人工搜索 units/brief/card/conditions/worldbooks/profile/modeling 中未声明的同义限制、否定句、顺序与测试预期，逐域填 `sweeps`。未搜到不证明绝无隐性矛盾，不编自动语义命中率。
9. 逐处改当前源，再更新所有关联mention/coverage，实际复核后运行 `audit --before`。只改顶层hash、遗漏未变的下游、漏目标、旧引文/文件指纹、无原文根均不能通过。报告始终注明是台账完整性与证据字节检查，不是自动真值认证。
10. 从唯一源重新生成/构建到新目录，再回读实际默认与条件资产。台账审源与字节全投射是两条检查；宿主最终prompt另验。压缩上下文后先回读当前台账、源与差异，按未覆盖项接续，不拿旧摘要当读取证明。

## 命令

以下参数均为当次解析的真实绝对路径，输出文件必须不存在；Windows使用PowerShell与 `python -B`。

```bash
python3 -B "$FORGE/scripts/semantic_review.py" init --source /路径/source.json --output /路径/semantic-ledger.json
python3 -B "$FORGE/scripts/semantic_review.py" impact --source /路径/新source.json --before /路径/旧source.json --ledger /路径/semantic-ledger.json
python3 -B "$FORGE/scripts/semantic_review.py" audit --source /路径/source.json --ledger /路径/semantic-ledger.json --before /路径/旧source.json --evidence-root /路径/作者原文
python3 -B "$FORGE/scripts/forge.py" audit-model --source /路径/source.json --require-ready
```

`scope=full`覆盖全部当前目标；`targeted`仅允许报告指定范围，不能宣布全人物签发。新建由原子主张起步，旧迁移债务逐项消化；不为消除缺口而删掉有效人格、前史或亲近。
