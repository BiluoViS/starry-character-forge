# 平台发布、依赖修订回读与历史保真验收

本规范仅在任务包含**线上平台导入/发布、共享依赖修订升级或历史版本差异复验**时按需读取执行。涉及账号写入、线上环境变更或外部付费模型调用的操作，须先获得当前会话用户的明确授权。

## 一、共享依赖与快照完整回读核验

发布角色包或升级其共享资源前，按 `assets/publication-review.template.json` 建立核验记录，不凭本地草稿推定线上状态：

1. **共享世界书修订核对（`shared_worldbooks`）**：
   - 凡 `reference_type: "reference"` 的 `world` 或 `faction` 世界书，回读线上实际绑定的 `pinned_revision`、`pinned_content_digest` 及该修订的完整世界书数据，用 Starry 的 `worldbookContentDigest`（对规范化世界书数据计算 64 位 FNV-1a）重算比对。下载文件的 SHA-256 属于文件完整性记录（如 `artifacts` 中的文件摘要），不能混填进 `pinned_content_digest`。
   - 确认该修订在默认存档下可召回的条目均未超出本角色的 `brief.timeline`，且未混入其他角色的私人视角；`enabled: true` 仅代表作者启用，仍须核验资格字段未被丢失。
2. **角色 Skill 快照解码保真（`role_skill_binding`）**：
   - 从平台接口或 `.starry` 包回读绑定的 Skill 快照，将 base64 等传输编码完整解码还原为原始文本。
   - 逐文件核对相对路径、`content_version`、`load_mode`、`eager_paths`、`hosted_eager_paths` 与条件文件完整性，确认长文件头尾、中段、Unicode 字符、连续空行及末尾换行符（`\n`）完整无损，不凭编码长度推断正文已正确装载。

## 二、历史版本差异独立构造与逐字比对（`historical_diff`）

对既有角色包做版本升级、修复复验或迁移审计时，结合 `starry-forge diff`（核对作者源 `before_subject_sha256` / `after_subject_sha256`）与两版完整展开资产比对，防止引入截断或意外漂移：

- **独立构造预期差异**：从旧版与新版完整资产分别展开全部文件，先列出预期变更路径（`expected_changed_paths`），再执行全量比对，不只看局部补丁摘要。`artifacts.source_sha256` 与 `previous_source_sha256` 记录对应源文件的原始 SHA-256。
- **保留显式空值与换行**：比对时保留 JSON 中的 `null`、`[]`、`""` 以及文本中的连续空行与末尾换行符，不通过重排键值、删减对白空行或截断长段来掩盖差异。
- **阻断非预期变更**：一旦 `unexpected_changed_paths` 非空（如仅修一条个人词条却改动了无关开场或丢失了条件文件），立即停止发布并回查引用与构建链路。

## 三、真实页面回读与归档

- 经授权完成线上导入或发布后，从真实线上入口重新回读已生效的角色卡、世界书绑定与角色 Skill 版本，如实记录 `environment`、`record_url_or_id` 与带时区的 `published_at`。
- 无线上访问权限或仅离线准备发布包时，保持 `authorized_by_user: false` 与 `readback_status: "not_executed"`，交付完整离线产物与待上线核对项。
