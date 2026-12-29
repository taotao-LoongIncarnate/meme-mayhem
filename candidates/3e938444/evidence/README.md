# 3e938444 · 可回退，战斗逻辑通过，三组动作连续性待修

[回到候选目录](../README.md) · [当前结论](validation.json) · [证据来源与脱敏对应](sources.json) · [首轮收件说明](README.intake.md)

| 检查 | 证据与适用范围 |
| --- | --- |
| 正式组合 | [本版身份](program/source.json)对应誓约 406a4aac、回响 30107a1d、动作 3c773bfe。[程序报告](program/README.md)与[本版 27 项摘要](program/passed.tsv)为独立运行。与父版摘要相同，没有沿用父版结论。 |
| 反击补测 | [实测日志](program/parry_entry.log) · [补测脚本](program/parry_entry.gd)。两席共 22 个样本，1090 进入反击第 0 帧，六帧停顿稳定，第 1099 步命中。 |
| 独立逻辑 | [中文报告](qa/README.md) · [逻辑摘要](qa/summary.json) · [接触事件](qa/contacts.tsv) · [手册](qa/data-check.txt) · [385＋26](qa/external.txt)。190 段输入、270 次接触、21,470 对镜像及 3,616 个停帧角色样本。 |
| 仍然失败 | [六例复现](qa/复现.md) · [原脚本](qa/boundary.gd) · [原输出](qa/boundary.log)。三组输入镜像各一次，共 6 次超过 400 mm，动作连续性未签发。 |
| 近防 | [动作组终审](../../../tooling/next_fighters/anatomy_review/近防终审_3c773bfe.md)针对局部造型与防反衔接。动作组早期采样使用誓约 C 版。[正式 D 组合逐席投影](qa/opponent/cover.tsv)中 1088、1089 的余量为 31.40、5.89 px，1090 的头部凸包重叠 1.03、1.33 px，待目视。重叠不直接证明三维穿透。 |
| Windows | [已交付路径与打包记录](package/README.md)。只核文档，未复开 EXE 或 ZIP。 |
| 实机图 | 本版未取得实机图，截图转至后续修订版。本次无硬件画质、帧率或实体手柄结论。 |

## 首轮失败清单与修正

- [首轮两项清单](qa/initial/failures.json)与[含菜单失败的三项清单](qa/initial/external/failures.json)保留原错误名和退出码，日志位置已相对化。原件哈希见[QA 原始清单](qa/evidence.sha256)。
- 误将源顶点数用作引擎导入数。誓约 86,238 → 87,333，回响 72,560 → 74,916。[首次 clip](qa/initial/clip.log) 的 22 次计数全错，hero 也受影响。修正检查入口后保留原面数和全顶点门槛，[clip](qa/topology/clip.log) 和 [hero](qa/topology/hero.log) 通过。两次 clip.tsv 与 hero.json 各自字节相同。
- [菜单 save 退出 2](qa/initial/external/ext-save.txt) 源于隔离目录名不符。只将 QA 私有目录前缀改为 NightExternal- 后完整复跑 385＋26，未放宽原菜单断言。这些已纠正的测试错误与六例真实超限分开处理。

## 证据范围

保留 [QA 172 项原始清单](qa/evidence.sha256) 与 [程序 45 项原始清单](program/report.sha256)。这里只归档直接支撑结论的小文件。两份完整清单用于查源，未复制大型压缩骨架轨迹、个人配置或全部控制台输出。上游摘要与本地节选逐项对应在 sources.json 中。

[源码身份](source/identity.json) · [带缓存清单](source/imported.sha256) · [纹理映射](source/textures.tsv) · [父版原生导入](source/parent-517fed6b/import-summary.json) · [归档检查脚本](verify_evidence.py)
