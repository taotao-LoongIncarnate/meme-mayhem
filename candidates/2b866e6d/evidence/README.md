# 2b866e6d · 本轮证据

**可用、可回退。程序组 23＋4 项和 3 个专项通过。独立玩法复测通过。** [候选入口](../README.md) · [当前状态](validation.json) · [来源及归档摘要](sources.json) · [轻量校验](verify_evidence.py)

## 独立组复测

[验收范围与恢复](qa/归档.md) · [中文报告](qa/README.md) · [动作复核条件](qa/动作作者速查.md) · [骨骼索引](qa/hero-bones/index.tsv) · [初测退出 1](qa/additional/ranges.log) · [分步复测退出 0](qa/retimed/ranges.log)

旧三组肘部跳动的左右六例均通过。近投收势穿掌、远盾拳面侧翻保留。誓约换拳及贴墙轻击重启待目视复核。第 236 步袖片诊断为模型组补充，原采集文字与独立组无头复测的时点结论照存。下一份修订尚未封版。

## 三张真实游戏视口图

| 原始 PNG | 逻辑步 | 生命与停帧 | 主创审阅记录 |
| --- | ---: | --- | --- |
| [开场对峙](opening.png) | 64 | 100／100，0 步 | 已看 |
| [远距强化格挡](guard.png) | 157 | 100／98，4 步 | 拳面视觉侧翻，保留旧版故障 |
| [回响 · 下＋技·蒸汽对空命中](echo.png) | 236 | 89／98，7 步 | [Canvas 暖边光与蒙皮法线](qa/sleeve/ARM.md)，未见皮肤或背景破洞 |

第 236 步为回响【下＋技·蒸汽对空】（`rise`）命中。重击上挑（`upper`）是另一招。采集原文保留旧称，事件以[逐帧记录](frames/frames.json)和[招式说明](../game/CONTROLS.md)为准。

[采集组原说明](frames/README.md) · [出图索引](frames/capture-index.json) · [预演](frames/preflight.json) · [视口帧状态](frames/frames.json) · [输入摘要](frames/inputs.json) · [采集摘要原表](frames/SHA256SUMS.txt) · [启动记录](frames/launch.json) · [采集日志](frames/capture-log.txt) · [资源用量](frames/metrics.json)

Godot 4.8 运行在 QEMU Linux 客体，Xvfb 与 Mesa llvmpipe 纯 CPU 软件光栅。1280 × 720，流畅档，3D 比例 1.0，MSAA 枚举 1，60 FPS 上限。垂直同步请求为 1，离屏实际为 0。三帧的游戏逻辑与预演逐字段一致，另有 PNG 摘要、渲染器及采集方式字段。客体用时 1320.75 秒，整组峰值提交 677 MiB。采集组记录退出 0。这里没有 Windows 硬件截图、帧率或驱动稳定性结论。

收件时三张图按原字节流式复制，摘要逐件匹配。采集组此前已在接收时核尺寸、CRC 和结束标记。本次没有解码、复看或重拍。采集组原说明的“未进行人工画质评审”对应采集时点，此后主创已看完三张。recovery_v4 的封签由采集组维护。

## 程序组无头回归与专项

[报告](program/README.md) · [27 项结果](program/passed.tsv) · [2 比 0 自动完赛](program/match.log) · [防架 22 个采样](program/parry_entry.log) · [边界六例](program/boundary.tsv) · [362 组扫测](program/strike_sweep.log) · [与 3e 比对](program/against-3e938444.json)

双侧墙角近投、前进 30 和 31 步轻击分别为 244.78、323.07、314.28 毫米，六例均低于 400 毫米。单招 132 组、连掌 230 组，四肘单步最大 345.83 毫米，4,984 对镜像和 1,934 个停帧样本零漂移。防反第 1099 步命中。第 1090 步拳沿贴近眼镜仍需留意，三张采集图未覆盖该步。

首轮 [测试脚本](program/initial/strike_sweep.gd) 对原地轻击多算一步，数组越界，[首测](program/initial-strike_sweep.log)只有 361 组且报 3 项错误。程序组修正测试器后仅重跑此项，保留[修订脚本](program/strike_sweep.gd)、[六例脚本](program/boundary.gd)、[防架脚本](program/parry_entry.gd)和[原始清单](program/report.sha256)。报告末尾的复跑命令依赖程序组的隔离环境和缓存，不能在这里直接执行。

## 其他证据与保留范围

- [动作与补采](motion/README.md) · [近投独立短评](review/近投与连掌_5414d48c.md) · [穿掌回归](review/穿掌回归_用法.md)。第 193 步近投归防存在穿掌，独立几何审查要求局部返修。旧版[三组失败记录](../../3e938444/evidence/qa/复现.md)保留供回退对照。
- [Windows 交付与边界](package/README.md)。EXE 与 ZIP 原位保留，未打开、解包或运行。正式独立复测见[独立组归档](qa/归档.md)。
- 原始采集清单 18 项和程序清单 53 项均为各自来源的索引。只收必要记录，未收运行环境、虚拟盘、完整串口、大镜头表和用户设置。启动记录隐去本机路径，采集日志隐去临时盘标识，图片接收凭据只保留摘要与长度，options 日志略去隔离路径。局部审查两篇说明的链接改指项目原证据。原文与本地摘要的对应关系见 sources.json。
- [最初收件说明](README.intake.md)只记录接收源码的时点。当前核验可在项目根执行 `python -B -X utf8 candidates/2b866e6d/evidence/verify_evidence.py`，只读文字凭据和成品大小。
