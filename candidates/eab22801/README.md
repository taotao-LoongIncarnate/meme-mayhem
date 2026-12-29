# retake02 · 源码交接看板

**本版已接收冻结源码、本地 Windows x64 交付包、CPU 实帧与独立 QA 证据。** 保留全部旧版入口，未外部发布。主仓接收时的本地提交为 `8c372c877920a4731792bfde99cce9e15e9dd95c`，本批尚未提交。

| 项目 | 交接状态与依据 |
| --- | --- |
| [工程](game/project.godot) | source02/game，141 文件，20,799,220 字节。保留 51 个 UID、8 份导入设置和源码自带的验证脚本。没有 .godot 缓存、其他试版或导出包。 |
| [誓约](game/fighters/oath.glb) · [回响](game/fighters/echo.glb) | 65610c87、d887dacd，与第一批接收模型逐字节一致。只含两位原创角色。18 件独立静态展品留在原档。 |
| [动作](game/visual/fighter_motion.gd) | 锁定 2feab2cf。以本工程内文件为准，旧美术采样用的 215b30fc 不适用。 |
| [V2 材质](game/visual/fighter_material.gd) · [着色器](game/visual/fighter_surface.gdshader) | 91a17b97、b73f0b63，与交接源记录一致。工程 Body 调用材质模块。 |
| [字体](game/fonts/NOTICE.txt) · [许可](game/fonts/OFL.txt) | 10 个字体交件全部匹配。Medium、Bold、Black 三份内嵌字库，项目主题指向 Medium。 |
| [界面](game/ui/hud.gd) · [对战](game/combat/duel.gd) | HUD c3ebf0e5、头像 b055d15d。duel.gd 和 brain.gd 与 f0d3fa29 一致。设置默认流畅，60 帧上限、60 Hz 逻辑和垂直同步为配置核对。 |
| [屋顶交锋](../../art/playable/rooftop/preview/Rooftop-Blender-CPU.png) · [交接清单](../../art/playable/rooftop/交接清单.md) | Blender CPU 离线静态三维摆姿。保留原图、工程和去路径预览。原件含本机路径，只允许私有恢复。 |
| 整体结论 | 主玩法及本地输出有通过记录，动作和取景待修复，见下表与独立 QA。 |

## 成品接收与待修项

[完整验收和复跑说明](evidence/交接与复核.md) · [独立 QA 证据](evidence/next_fighters_qa/evidence/retake02/README.md) · [操作手册](../../dist/Meme-Mayhem-Heroes-eab22801/操作手册.md) · [练习课程](../../dist/Meme-Mayhem-Heroes-eab22801/练习课程.md)

**可作本地玩法与美术基线。新增动作与取景检查未通过，等待下一版精修复验。** 游戏沿用第一版双角色。此前 23＋4、主玩法与 Windows 无头输出检查均已保留。新问题仍须分别解决。

- 誓约后誓右肘两次跳变，左右两侧合计 4 个越限样本，另有 10 个出画样本。最差出画约 42.59 设计像素。
- 回响支撑脚在前进和后退时每步滑动约 8.2、5.9 毫米。此项由独立 QA 单列，未计入上述 14 次越限。

| [开场 · 64 步](evidence/opening.png) | [格挡 · 157 步](evidence/guard.png) |
| --- | --- |
| ![开场场景](evidence/opening.png) | ![拳盾接触](evidence/guard.png) |

两张 1280×720 PNG 为同版 Godot 工程经 CPU 软件渲染的独立视口读回。格挡时对手为 98 HP，停帧 4 步。两个场景分开取样。未从 Windows 程序采图，不能据此判断实机帧率或连续动作。Windows 141 原因未明。

- [本机 Windows x64 ZIP](../../dist/Meme-Mayhem-Heroes-eab22801/Meme-Mayhem-Heroes-eab22801-Windows-x64.zip) SHA-256 为 `e1f5c2dea4c91e05b205c874b33465b2ba8305c2242bb5238823bb0383571038`。
- [单文件检验记录](evidence/package/检验记录.txt)对应 EXE SHA-256 `89abd2c03983b9ddcbc1d27093bcb13f891df9bed3784f840dd8e57cc635f838`。打包组无头自动赛 2∶0，挂载检查 265 项通过。本轮仅做静态复核。

## 核对本地版本

QA 指纹为 `eab22801856c7a8cdaafb219cc49625ebf85996c5d700eefb9b6413a5215c2cc`。逐文件计算原始字节的 SHA-256。键取相对 game 的正斜线路径，值取小写十六进制摘要。按键排序、ASCII 转义、紧凑 JSON 编码，再对整个字节流取 SHA-256。对应 [manifest.json](manifest.json) 本身的摘要。

[文件与字节数](files.tsv) · [来源校验表](game.sha256) · [关键组件指纹](intake.json) · [只读核验器](verify_source.py)

```powershell
python -B -X utf8 candidates/eab22801/verify_source.py
```

以 Python 3.11 以上从项目根目录执行。只读取文件，额外缓存或漏件均报错。不要在此冻结目录打开编辑器、导入或导出。游戏工程内 TESTING.md 引用的外部构建工具和测试结果不在本次纯源码收件范围。工程内随附的测试源码保持上游原样。

## 恢复边界

保留原来 172 项的 `dist/.runs/restore-retake02-eab22801/`，它对应接收程序包以前的源码与屋顶静态成片。新版增量位于 `dist/.runs/restore-retake02-eab22801-delivery/`，包含本版看板、实帧、独立 QA 及原发布 ZIP 和配套校验。按增量目录说明在全新目录合并恢复。旧包及已验程序不改动。本机私有，禁止上传。

```powershell
python -B -X utf8 candidates/eab22801/evidence/verify_delivery.py
```

此命令校验收件完整性，动作与取景失败仍会显示。
