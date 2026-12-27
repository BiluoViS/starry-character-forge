# 批次、草稿与保护

只处理[明确清单](../assets/batch-manifest.template.json)中的角色。所有路径用绝对路径，输出父目录必须存在。先核对角色 ID、版本、源文件、触发用例和授权范围。未授权角色原位保留，不自动遍历历史。

- 原生 draft 与 build 输入参数相同。draft 只产生待审投影，verify-draft 检查文件清单、指纹与重算结果。check-projections 对完整目录重算投影，format_only 列出仅格式差异，不能由此认定人物错误。
- 正式交付仍需独立 build 到新目录并 verify。检查首轮身份、关系、前史和开场是否互相矛盾，再逐个登记审读、实聊和实际导入结果。
- 独立分发版使用 Python 3.10+，配置 STARRY_FORGE_BIN 后运行 python -B scripts/batch_ops.py 命令 --manifest 清单 --output 输出。snapshot 对 roots 建保护清单，check-protection 读取该快照核对变化，archive 按 groups 建新 ZIP 并回读，均不删除或写入原件目录。snapshot、check-protection 与 archive 的所有结果及可选报告必须是保护目录外、彼此不同的新路径；归档在写入前拒绝大小写不敏感的成员重名以及文件/目录前缀冲突，确保可正常恢复。
- build 读取 roles，按 id 建独立目录。重复运行核对现有包、源、用例、工具版本与 ZIP。遇到残缺或过期结果先保留原件，改用新输出目录。可加 --report 新文件保存报告。归档内的文件数、历史快照数与独立角色数分别报告。
