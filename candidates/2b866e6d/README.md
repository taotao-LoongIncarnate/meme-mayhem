# 2b866e6d · 近投与轻掌修订候选

**可用、可回退。程序组 23＋4 项和 3 个专项通过，独立玩法与连续攻击复测通过。** 主创已审阅三张游戏视口图。保留本版，下一份修订尚未封版。

[独立 QA 与骨骼交接](evidence/qa/归档.md) · [157 远盾](evidence/qa/hero-bones/trajectory.tsv.157.0.json) · [236 蒸汽对空](evidence/qa/hero-bones/trajectory.tsv.236.0.json) · [双向 20 份矩阵](evidence/qa/hero-bones/index.tsv) · [动作复核清单](evidence/qa/动作作者速查.md)

独立组 190 段输入、270 次接触、21 招、59 条手册、750／114／85、11 课及分步 385＋26 通过。连续攻击峰值 385.36 毫米。[暂停首轮六次失败](evidence/qa/additional/ranges.log)仍保留，跨页后改在下一物理步续击，[104 例分步复测](evidence/qa/retimed/range-summary.tsv)通过。

[Windows 交付](evidence/package/README.md) · [操作手册](../../dist/Meme-Mayhem-Heroes-2b866e6d/操作手册.md) · [程序组报告](evidence/program/README.md) · [动作与连掌补采](evidence/motion/README.md) · [当前记录](evidence/validation.json) · [3e 失败及回退记录](../3e938444/README.md)

[开场 64](evidence/opening.png) · [强化格挡 157](evidence/guard.png) · [回响 · 下＋技·蒸汽对空 236](evidence/echo.png) · [采集记录](evidence/frames/capture-index.json)

第 236 步为回响【下＋技·蒸汽对空】（`rise`）命中。重击上挑（`upper`）是另一招。采集原文保留旧称，事件以[逐帧记录](evidence/frames/frames.json)和[招式说明](game/CONTROLS.md)为准。

三张均为 Godot 4.8 真实游戏视口，Linux 虚拟机内使用 llvmpipe 软件渲染。Windows 可执行文件按制作组记录交付，未重开。未验证 Windows 核显表现。

| 问题 | 已有证据与后续 |
| --- | --- |
| 三组肘部跳动 | [两席六例](evidence/program/boundary.tsv)在程序组回归中均低于 400 毫米。近投 244.78，轻击 323.07／314.28。 |
| 近投归防穿掌 | [独立几何短评](evidence/review/近投与连掌_5414d48c.md)确认第 191、193 步回响右拇指进入誓约左拳套，最深 59.92、93.98 毫米。局部退修，保留[回归方法](evidence/review/穿掌回归_用法.md)。 |
| 格挡拳面视觉侧翻 | 第 157 步保留为旧版故障。[转腕试值](../../art/playable/impact_v12/guard157/README.md)未应用。 |
| 蒸汽对空时腋下粉色楔形 | [第 236 步专项](evidence/qa/sleeve/ARM.md)确认是 Canvas 暖边光与蒙皮法线作用，指定区域未见露肤或背景破洞。12 条滚边嵌合，3 条同点 UV 拆分。 |
| 仍需目视复核 | 誓约大招同帧换拳 609.23 毫米、贴墙轻击重启 455.97 毫米，另列于[跨状态筛查](evidence/qa/style.tsv)。 |

## 纯源与恢复

[初次收件看板](README.intake.md)和 intake.json 保留当时状态，当前进度以本页及 evidence/validation.json 为准。初次收据见 [receipt.intake.sha256](receipt.intake.sha256)。下列恢复命令只恢复纯源。采集原图和 Windows 交付需单独保留。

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
