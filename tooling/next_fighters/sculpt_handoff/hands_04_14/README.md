# 04 与 14 · 静态手部增量恢复

[当前首选看板](../index.html) · [两项指针](../current.json) · [逐件 SHA-256](files.json) · [本次管理文件摘要](SHA256SUMS) · [核验入口](verify.py)

本批沿用编号，不改变 18 件总数。只用于静态展示，未接入游戏。旧 [README](../README.md) 和 [原锁版清单](../manifest.json) 属于此前的交付快照，保留原样。查首选时先按 current.json 的 preferred 查编号，未列编号沿用原记录。

## 恢复次序

1. 从本机保存的项目文件中按 files.json 的 files 各键取回相对路径，优先取 role 为 preferred 的四个原件。只在新目录恢复，不覆盖同名旧件。本次没有第二份模型包，清单不能代替原件。管理文件按 SHA256SUMS 取回，保留本目录及上一级 index.html、current.json。
2. 04 右手由 [knuckle.py](../../../../art/maquette_refinements/04_hands/knuckle.py) 与 [fingers.py](../../../../art/maquette_refinements/04_hands/fingers.py) 在 774728c7 上修订。回退时取 [closeup 原工程](../../../../art/maquette_refinements/04_hands/wrist/closeup/Bolt.blend) 和 [旧 GLB](../../../../art/maquette_refinements/04_hands/wrist/closeup/Bolt.glb)，保留 [原版清单](../../../../art/maquette_refinements/04_hands/wrist/closeup/manifest.json)。左臂报告及左手图仍沿用该版。只保留历史首批包不能恢复此中间版本。
3. 14 V5 回退到 [V4B](../../../../art/maquette_refinements/14/v4/README.md)。作者脚本和实测阶段见 [V5 交接](../../../../art/maquette_refinements/14/v5/README.md)。正式只取 V5 根目录的 Ronaldo.blend、Ronaldo.glb。private.intermediate 为本机中间件，包括未经目录清理的 assembled.blend。private.history 是原始阶段记录，可能带本机环境信息。两类均不对外分发。
4. prior_sha256_not_rehashed 只列上一版已有的摘要，不重新读取旧模型。references_only 为旧图、索引辅助等路径依赖，不包含内容。独立复审的历史脚本环境仍按原项目保留。本次不执行建模、重开工程、回导 GLB 或重新渲染。

## 只读核验

从项目根运行 `python -B -X utf8 tooling/next_fighters/sculpt_handoff/hands_04_14/verify.py`。逐件串行核本次清单、作者指纹和证据对应关系，检查新增入口、报告与链接。加 `--light` 则模型、图片和数组只比大小。此工具独立于历史 verify.py，未纳入可玩资产或旧版全库检查。
