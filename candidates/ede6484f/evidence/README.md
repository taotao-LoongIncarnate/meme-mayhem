# ede6484f · 复核与交付

## 首发归档进度

**程序组已完成无头验收，Windows x64 已封装。独立 QA 与本版实拍待交接。** 原 23＋4 项及三项专项通过，双人按键赛 2∶0 完赛，再战清零、满血且双方可出招。新增距离检查仍有 40 个低防右肘超限样本和两类双向穿掌。保留 400 毫米门槛。没有 Windows 硬件帧率结论。

[程序报告](program/README.md) · [84 件程序组交付清单](program/SHA256SUMS) · [Windows 首发与恢复](package/handoff-ede6484f/README.md) · [写入凭据](package/handoff-ede6484f/delivery.json) · [手册](../../../dist/Meme-Mayhem-Heroes-ede6484f/操作手册.md) · [初收记录](README.intake.md)

程序清单 SHA-256 为 041af7b7dfc1b9bdd3cf8515cd3ab927680633e3eb02cd7a41180fdd0631a548，清单自身及其中 83 项均已核对。程序组核实了源目录和六份测试副本。仓库组未重跑引擎。

### Windows 本机留存

- EXE 共 123,010,760 字节，写入摘要 be8ba01e994af2febb6e9a31676f1c39f758d0387afc4ce062c3aa5e7490e335。
- ZIP 共 58,543,672 字节，写入摘要 77ef3cb6e0a92c37a2a48a9afce90259655d82b9335158a8ce92776830e41e84。
- 仓库组核对交付记录、两件体积、手册与许可等原文的 SHA-256，未读取、运行或解包二进制。按原路径补齐首发原件才可使用下载和启动入口。

[准备](package/prepare_ede6484f.py) · [导出](package/export_ede6484f.py) · [预检](package/preflight.py) · [封装](package/handoff-ede6484f/bundle_ede6484f.py) · [现场输入清单](package/handoff-ede6484f/inputs.sha256)

脚本按交付时目录设计，须配合原始导入快照、本地配置、工具和日志使用。带个人路径的配置、队列和日志未入库。共享队列已更新到 a2b9c54b。通过在内存中从专用队列 30d7224a 去除 queue_entry.py 声明的两处新增文本，恢复的旧脚本摘要与首发清单 a8ae50a1 一致。没有改写或启动任何队列。上游交接说明中的队列生成步骤只适用旧版输入。

[返回候选](../README.md) · [程序组版本身份](source/identity.json) · [动作输入](motion/tenth_hashes.json)

## 原有样本

动作组交付的[连段 230 组](motion/links10_both.json)和[近投及轻击 132 组](motion/sweep10_both.json)合计 362 组。原 400 毫米肘移门槛保留，最高 345.83 毫米。3e 的墙角近投与两种步数点轻问题已在 2b 修正，本次原组未再超限。动作组报告 3,276 个姿势及 508 项回放检查通过。此处接收[差分摘要](motion/tenth_delta.json)和[对照条件](motion/tenth_equivalence.json)，没有重跑这些检查。

[144 份关键记录](motion/tenth_unchanged.json)包括 106 份双人镜头与 38 份防反记录，均与各自基准一致。第 157 步为远距强化格挡，第 236 步为回响下＋技「蒸汽对空」rise。记录一致不代表新材质的实拍画面已验收。旧版穿掌和拳面侧翻记录留在 [2b 证据页](../../2b866e6d/evidence/README.md)。

## 扩展距离仍有失败

| 条件 | 结论 |
| --- | --- |
| 回响切入低防，誓约轻击第 0 帧 | [扩展 168 组](motion/expand10_delta.json)有 40 条超限记录，最高为 lightlow_0_1 第 152 步右肘 485.98 毫米，超过门槛 85.98 毫米 |
| 1.615 米挥空轻击 | 动作组报告一例穿掌，挥空未触发被挡后的收手条件 |
| 1.625 米扫击 | 动作组报告一例穿掌，超出此版小于 1.53 米的收拳范围 |

两例穿掌的详细复现输入待补。新增距离条件不计入原 362 组的通过数。后续修订须独立封版，保留本次失败。
