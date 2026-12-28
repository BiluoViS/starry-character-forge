# Character Forge 维护约定

本目录是 `starry-character-forge` 的独立仓库，位于 Starry 多仓工作区内，
与 Flutter 主应用 `../starry` 同级。

## 文件归属

- `SKILL.md`、`references/`、`assets/` 是制作 Skill 的唯一文档维护源。
- `scripts/forge.py` 是独立分发的启动入口。
- 原生实现由 `../starry/lib/core/forge` 与主应用 CLI 维护，共用实际锁定的 Dart 产品包。
  `bin/starry-forge`、平台对应的预览 companion 和 `.NOTICES` 均由已锁定源码生成、随对应平台包交付；维护源仓 Git 不保存编译副本。
- `../starry/assets/skills/starry-character-forge` 是生成的内置文档副本，
  `../.trae/skills/starry-character-forge` 是工作区安装副本，不单独修改。
- 角色成果和验收附件放工作区 `deliverables/`，不混入 Skill。

## 同步与验证

修改文档后，在 `../starry` 执行：

```sh
dart run tools/dart/prepare_builtin_skills.dart
dart run tools/dart/prepare_builtin_skills.dart --check
dart run tools/dart/prepare_forge_runtime.dart
dart run tools/dart/prepare_forge_runtime.dart --check
```

文档清单或运行实现改变后，在系统临时目录重新构建原生工具：

```sh
sh tools/build_forge.sh /绝对路径/临时目录/starry-forge
python3 tools/package_forge_skill.py /绝对路径/临时打包目录 \
  --macos-arm64-binary /绝对路径/临时目录/starry-forge --install-workspace
```

核验通过后，仅在该次专属打包目录或已批准安装目录保留对应平台的程序、预览组件和 `.NOTICES`；不将生成件提交回源仓。
打包器只收入口、规范、模板和工具，不将本文件或 Git 元数据分发给 Agent。
在维护仓运行脚本时，`STARRY_FORGE_BIN` 必须指向本次配对安装中同组合已验证原生程序的绝对路径。使用该工具验证教学作者源（源仓本身不包含生成程序）：

```sh
STARRY_FORGE_BIN=/绝对路径/已验证程序 python3 scripts/forge.py validate \
  --source assets/minimal-runnable-example.json \
  --cases assets/minimal-trigger-cases.json
```

不自动提交、推送、建远端仓或触发 CI；相关操作须有用户明确授权。

## 独立工具与工作区验证

- 原生工具维护校验、投影、草稿、编解码和人物测试判据。scripts/semantic_review.py 只处理外置台账，scripts/batch_ops.py 调用原生工具编排显式清单。运行 `python -B scripts/test_review_ops.py` 验证两者。
- Windows 本机先核对预览组件 SHA-256，以 STARRY_FORGE_PREVIEW_SHA256 编译主仓 tools/dart/packaged_forge.dart。在主仓用 tools/package_forge_skill.py 加 --install-workspace、--windows-binary 和 --windows-preview 安装到 .trae/skills，再加 --check 回读。该本地安装不作为可分发包。
- 文档包与内置副本不携带可执行脚本。更新本地安装只改维护源后重新生成，不直接编辑安装目录。测试时 STARRY_FORGE_BIN 指向本次构建，禁止使用旧版工具验收本次变更。
