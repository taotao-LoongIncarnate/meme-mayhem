# 誓约 1.2 D · 模型交接增量

[首选页](../index.html) · [当前指针](../current.json) · [作者说明](../../../../art/playable/oath_v12/lidfit/README.md) · [来源对应](receipt.json) · [增量摘要](SHA256SUMS)

以当前指针的 models 为准。誓约唯一作者 8e98，D 版替代 91b0634c 用于后续联调。回响唯一作者 6a40，沿用 30107a1d。既有 [authority.json](../authority.json) 与 [SHA256SUMS](../SHA256SUMS) 为上一批锁定输入，未改写。上一级 verify.py 只核历史批次，当前增量用本目录 verify.py。

## 验收范围

[历史相机独立复核](../../anatomy_review/lidfit_406a4aac.json)与[图版](../../anatomy_review/lidfit_406a4aac.png)显示正反受击近侧右眼均未露白或露出虹膜。487 步远侧左眼被遮挡，两眼另按局部视角核对。[补测](../../anatomy_review/lidfit_local_406a4aac.json)中全闭、闭合抬眼均未露白或露出虹膜。半闭抬眼时上睑内缘与虹膜层有内部横穿，全闭时上下睑有内部重叠，抽样未见穿出眼皮。仅审查本版造型及指定姿势，未完成新组合游戏验证。

## 本机恢复

- 从主项目根运行 `python -B -X utf8 tooling/next_fighters/v12_handoff/lidfit_406a4aac/verify.py`。默认按首次接收摘要和大小核模型、图片，复核其他文件与证据。恢复后加 `--full` 重算本批全部 SHA-256。均无需 Blender 或 Godot。
- SHA256SUMS 的路径相对项目根，含本次管理文件、证据和交件。原件仍在 8e98 分区的 art/playable/oath_v12/lidfit。按 receipt.json 对照原文件与主项目文件名、摘要。模型与图像原字节保留。eye.py 改用相对项目目录并接入已存 C 版骨架输入，说明和导出节选移除个人绝对路径与队列实例号。试算文件仅在原作者分区。未另建模型包，清单不包含原始文件内容。
- 回退只在独立副本选择 [C 版原工程](../../../../art/playable/oath_v12/fitted/micro/oath.blend) 与 [C 版 GLB](../../../../art/playable/oath_v12/fitted/micro/oath.glb)。重建依赖同一层级的 [输入清单](../../../../art/playable/oath_v12/lidfit/BUILD-INPUTS.sha256)、fitted/game.py、fitted/micro/inputs 和项目检查技能。跨目录复验时 FIGHTER_PROJECT_ROOT 指向主项目，保留相对层级。原作者已完成唯一获准导出，未重复排队、重开模型或运行游戏。
