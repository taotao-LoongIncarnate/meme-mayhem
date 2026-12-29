# 2b866e6d · 近投与轻掌修订候选

**品质状态　待独立实测**　当前只完成纯源接收。保留 [3e 回退入口与三组失败记录](../3e938444/README.md)。本版暂未列为首选，未替换原游戏或旧交付。

[工程](game/project.godot) · [来源与编辑档索引](intake.json) · [逐件大小和摘要](files.tsv) · [原始清单](manifest.json) · [证据进度](evidence/README.md) · [本地复核](verify_source.py)

程序组 ead5 的 retake03 / ready-2b866e6d / source/game，141 项共 20,394,909 字节。清单 SHA-256 为 2b866e6d70978f9de056d43542d11a6387bd41737a9a58924aa28e77096f9ab9。保留原始换行、51 个 UID、8 项导入配置和 10 项字体文件。项目配置为最高 60 FPS、垂直同步开启、每秒 60 个物理步。硬件帧率待测。工程内旧说明和原测试记录以各自的版本为准。

## 模型与脚本

| 项目 | 工程文件 | 取件依据 |
| --- | --- | --- |
| 誓约 1.2D · 8e98 | [406a4aac](game/fighters/oath.glb) | [工程 6c9ec7cd](../../art/playable/oath_v12/lidfit/oath.blend) · [作者说明](../../art/playable/oath_v12/lidfit/README.md)。保留上睑内部重叠的限制。 |
| 回响掌垫版 · 6a40 | [30107a1d](game/fighters/echo.glb) | [工程 05d7ba72](../../art/playable/echo_v12/bearing/echo.blend) · [作者说明](../../art/playable/echo_v12/HANDOFF.md)。手腕表现按本版动作实测。 |
| 材质与纹理 | [着色器 ae2b23af](game/visual/fighter_surface.gdshader) · [材质 91a17b97](game/visual/fighter_material.gd) | 沿用父版，见[两套模型及七张纹理的导入映射](evidence/source/textures.tsv) |
| 动作 | [5414d48c](game/visual/fighter_motion.gd) · [原 UID](game/visual/fighter_motion.gd.uid) | 动作组 strike_5414d48c 原件同摘要，[六项输入](evidence/source/strike_5414d48c.json)已比对。 |
| 玩法与表现 | [判定](game/combat/duel.gd) · [角色](game/visual/body.gd) · [主程序](game/main.gd) | 与 517 和 3e 一致。 |

[接收时的双人指针](../../tooling/next_fighters/v12_handoff/current.json)和动作组的原始出处在 intake.json 中以主项目相对路径及摘要记录。接收时对照了编辑工程的已有指纹记录和大小，未重开旧模型。本目录内的游戏源与复核脚本不依赖编辑工程或工作树。

## 版本与导入

[版本身份](evidence/source/identity.json) · [从 517 到本版](evidence/source/from-517fed6b.tsv) · [从 3e 到本版](evidence/source/from-3e938444.tsv) · [相对 retake02](evidence/source/from-retake02.tsv)

两套清单逐项对比，517fed6b 的 e5504d66、3e938444 的 3c773bfe 分别变为 5414d48c，唯一变化是 visual/fighter_motion.gd。原始全量导入来自 [517fed6b](evidence/source/parent-517fed6b/import-summary.json)，Godot 4.8 无头、Dummy 音频、退出 0。六份原始导入凭据的指纹与留档一致。本版沿用缓存，未重导。

[193 项带缓存清单](evidence/source/imported.sha256)中另有 38 项 .godot 文件、7 张提取纹理和 7 份对应的导入配置，均按清单继承。未读取缓存实件，未将它们复制到纯源。完整缓存副本留在程序组 ready-2b866e6d 的 imported/game。

## 恢复

保留整个 2b866e6d 目录即可离线校验。下列命令在项目根用 Python 3.11 或更新版本运行。首行对照清单、小文件及大文件大小。第二行供日后全量复核。第三行将 141 件纯源复制到候选目录之外的新目录并核验，要求父目录存在且目标不存在。

~~~powershell
python -B -X utf8 candidates/2b866e6d/verify_source.py --light
python -B -X utf8 candidates/2b866e6d/verify_source.py
python -B -X utf8 candidates/2b866e6d/verify_source.py --restore .runs/restore-2b866e6d
~~~

[原始逐件摘要](game.sha256)与[收件凭据](receipt.sha256)用于核对。仅保留清单无法恢复文件内容。恢复目标是纯源，未包含缓存、编辑档、构建物或用户数据。后续实测请另用独立副本。
