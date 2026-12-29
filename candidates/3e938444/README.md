# 3e938444 · 防架候选交接

**可回退，战斗逻辑通过，三组动作连续性待修**

Windows 版已交付并保留作回退。本版动作连续性暂不签发，首版主推荐待下一版动作修正复验后决定。未取得实机图，截图留给修订版。无实机画质或硬件帧率结论。

[独立 QA 中文报告](evidence/qa/README.md) · [六例复现入口](evidence/qa/复现.md) · [程序 27 项](evidence/program/passed.tsv) · [防架补测](evidence/program/parry_entry.log) · [近防终审](../../tooling/next_fighters/anatomy_review/近防终审_3c773bfe.md) · [首轮失败与复验](evidence/README.md) · [当前状态](evidence/validation.json)

## 已交付的回退版本

[Windows EXE](../../dist/Meme-Mayhem-Heroes-3e938444/Meme-Mayhem.exe) · [便携 ZIP](../../dist/Meme-Mayhem-Heroes-3e938444/Meme-Mayhem-Heroes-3e938444-Windows-x64.zip) · [中文操作手册](../../dist/Meme-Mayhem-Heroes-3e938444/操作手册.md) · [交付记录](evidence/package/README.md)

## 验收结论

- 190 段输入、270 次接触、21,470 对镜像与旧基准一致。3,616 个停帧角色样本骨架漂移为零。59 招、11 课、750 次输入、114 个反制条件、85 项交叉检查和 385＋26 项独立回归通过。原后誓跳肘、出画、鞋底滑动在既有复现条件下消除。
- 23 项主程序、4 项视觉专项和防架补测均通过。第 1088、1089 步拳头与头部投影分离 31.40、5.89 px。1090 步两侧投影凸包分别重叠约 1.03、1.33 px，仍需目视复核。
- 双向输入复现了下列 6 个连续动作帧超限，采集错误数为 0。过线阈值为 400 mm，动作组局部近防结论不涵盖这些输入。

| 真实输入 | 动作帧 | 单步肘移 |
| --- | --- | ---: |
| 誓约墙角近投 | 9→10 | 449.89 mm |
| 回响前进 30 步点轻，空挥 | 2→3 | 419.45 mm |
| 回响前进 31 步点轻，命中 | 2→3 | 409.51 mm |

## 冻结源码与来源

收件时点的 [原说明](README.intake.md) 和 intake.json 只记录初次接收，最新结果见上表。保留历史收据 receipt.intake.sha256，其中两项 README.md 对应本地同目录 README.intake.md。

[工程](game/project.godot) · [纯源指纹](manifest.json) · [逐件大小与摘要](files.tsv) · [原始摘要表](game.sha256) · [接收索引](intake.json) · [证据区](evidence/README.md) · [本地复核脚本](verify_source.py)

来源为程序组 ead5 分区 retake03 的 ready-3e938444/source/game。141 项，20,392,551 字节，含 51 份 UID、8 份导入设置和 10 份字体相关文件。工程内只有两位原创角色，无编辑缓存、外部参考或安装工具。保留作者原文件与换行，工程中的历史测试说明按各自版本理解。静态配置为帧率上限 60、垂直同步开启和每秒 60 逻辑步，未测硬件帧率。

## 模型、材质与动作

| 用途 | 工程实件 | 本版来源与限制 |
| --- | --- | --- |
| 誓约 1.2 D · 8e98 | [406a4aac](game/fighters/oath.glb) | [可编辑工程 6c9ec7cd](../../art/playable/oath_v12/lidfit/oath.blend) · [作者交接](../../art/playable/oath_v12/lidfit/README.md)。上睑闭眼局部审查仍保留内部重叠说明。 |
| 回响掌垫版 · 6a40 | [30107a1d](game/fighters/echo.glb) | [可编辑工程 05d7ba72](../../art/playable/echo_v12/bearing/echo.blend) · [作者交接](../../art/playable/echo_v12/HANDOFF.md)。腕部表现按本组合另验。 |
| 表面与材质 | [着色器 ae2b23af](game/visual/fighter_surface.gdshader) · [材质脚本 91a17b97](game/visual/fighter_material.gd) | 两项均沿用 517fed6b。7 张嵌入纹理的生成路径、导入资源及摘要见 [映射表](evidence/source/textures.tsv)。 |
| 防架动作 | [脚本 3c773bfe](game/visual/fighter_motion.gd) · [UID](game/visual/fighter_motion.gd.uid) | 与 [动作组原件](../../.runs/next_fighters/motion/parry_3c773bfe/fighter_motion.gd) 逐字节一致。工程内文件可独立使用，无需外部工作树。 |
| 玩法与摄像 | [战斗](game/combat/duel.gd) · [角色表现](game/visual/body.gd) · [主程序](game/main.gd) | 与父版清单一致。 |

[双人模型指针](../../tooling/next_fighters/v12_handoff/current.json) 的接收时版本与完整 SHA-256 已写入 intake.json。编辑工程留在主项目美术目录，未复制进游戏。

**复核范围**　[动作组摘要](../../.runs/next_fighters/motion/parry_3c773bfe/hashes.json)、[纵深](../../tooling/next_fighters/anatomy_review/parry3c_depth.json)、[步位](../../tooling/next_fighters/anatomy_review/parry3c_steps.json) 和 [袖部](../../tooling/next_fighters/anatomy_review/parry3c_sleeve.json) 的输入为誓约 C 版 91b0634c、回响 30107a1d。这里的誓约已是 D 版 406a4aac。上述结果仅作动作来源参考，不能作为当前双人组合的实测结论。正式 D 组合的本版检查另见[程序复验](evidence/program/README.md)与[独立 QA](evidence/qa/README.md)。未将旧图或离线投影充作本次实机图。

## 父版与缓存

- [父版全量导入摘要](evidence/source/parent-517fed6b/import-summary.json) 记录 Godot 4.8 无头、Dummy 音频、导入完成标记和退出码 0。23＋4 个通过项只属于 517fed6b。原始环境、日志和用户路径留在来源分区，本地仅保留标记摘要与测试名。
- [由父版变更](evidence/source/from-517fed6b.tsv) 仅 visual/fighter_motion.gd 由 e5504d66 变为 3c773bfe。父子纯源和带缓存清单均只有这一项不同。本版没有重新导入。193 项副本在原分区，清单多出的 52 项中有 38 项位于 .godot，另有 7 张提取纹理和对应 7 份导入设置。这里只保留收据。
- [相对上一轮 eab22801](evidence/source/from-retake02.tsv) 有四项变化，分别为两个 GLB、表面着色器、动作脚本。原版清单与程序未改。

## 独立恢复

本目录完整保留 141 项纯源。连同同级收据和 evidence/source 可脱离来源分区复核，外部模型与动作索引仅用于查源。用 Python 3.11 或更新版本在主项目根执行。第一行轻量核对，第二行在恢复后重算全部源码。第三行仅在需要恢复时执行，目标必须尚不存在，父目录已存在。

~~~powershell
python -B -X utf8 candidates/3e938444/verify_source.py --light
python -B -X utf8 candidates/3e938444/verify_source.py
python -B -X utf8 candidates/3e938444/verify_source.py --restore .runs/recovered-3e938444
~~~

恢复只写纯工程，不启动引擎。原始输入清单和 [管理文件摘要](receipt.sha256) 必须与本版配套。此处无第二份数据包，清单本身不能替代丢失的源文件。若只剩旧 eab22801 及四个增量，可在新目录按变更表逐项取回再对照 141 项摘要。恢复纯工程并不还原已导入缓存字节。后续指定验证应使用来源分区 ready-3e938444/imported/game 的独立副本，按 [193 项清单](evidence/source/imported.sha256) 对照，不在冻结目录运行。
