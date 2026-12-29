# 山城夜市 · ede6484f Windows x64 首发记录

## 交付和复原

首发位于 `dist/Meme-Mayhem-Heroes-ede6484f/`。保留 2b866e6d、3e938444 和更早版本。新程序使用 Godot 4.8.stable.official.6b1d9928d，Win64 Release，PCK 内嵌。安装时将 ZIP 完整解压至新目录即可。保留 licenses 目录与说明。不同版可能共用用户设置。

| 文件 | 字节 | 写入时 SHA-256 |
|---|---:|---|
| Meme-Mayhem.exe | 123010760 | `be8ba01e994af2febb6e9a31676f1c39f758d0387afc4ce062c3aa5e7490e335` |
| Meme-Mayhem-Heroes-ede6484f-Windows-x64.zip | 58543672 | `77ef3cb6e0a92c37a2a48a9afce90259655d82b9335158a8ce92776830e41e84` |

同级 SHA256.txt 记录 EXE、上手页、手册、练习、许可和日志摘录，ZIP-SHA256.txt 记录外层 ZIP。便携包内部包含版本目录、SHA256.txt 和全部使用资料。外层 ZIP-SHA256.txt 单独存放。交接目录 delivery.json 来自同一写入过程。要恢复原始 ZIP 字节，请保留并使用首发 ZIP。重新压缩的文件时间等元数据可能不同。

以下 PowerShell 命令仅用于日后确需恢复时，从项目根目录解压到不存在的新位置。本次没有执行解压或成品校验。

```powershell
$zip = 'dist/Meme-Mayhem-Heroes-ede6484f/Meme-Mayhem-Heroes-ede6484f-Windows-x64.zip'
$to = 'dist/restore-ede6484f'
if (Test-Path -LiteralPath $to) { throw '恢复目录已存在，请换一个新目录' }
Expand-Archive -LiteralPath $zip -DestinationPath $to -ErrorAction Stop
```

## 版本与证据

- 源码为 candidates/ede6484f/game 对应的签发版本。实际打包输入为 ready-ede6484f/imported/game 的独立副本。141 项源码清单 `ede6484fc3301610a9daf5b3d89e01bf9a31ba2faded44d8c11f1cdb40443124`。
- 193 项含缓存清单 `eb24f4fd2e20862e4f3059e606ec2279ac9a5a9fd0933748863c47de043744c7`。原生导入发生在 517fed6b，复用 52 项派生文件及原时间戳。
- identity.json 为 `e492b2eaa7636f8408fd14fb66f2853ea1e15f23ae552792d01698969b5f3ac9`，handoff.sha256 为 `ae0dda0c1f98dbd38b50ce0943c6b2ad9e22f6105c6e4b738728ce281eefdec5`。
- 相对 fc96a5d0 仅更新动作 61156fb1。相对 2b866e6d 另含 V4.1 角色着色器 3ff736bc、夜市 a34e3ea5 与特效 04032ca4。两份 GLB 为 406a4aac、30107a1d，无试验补形或表情。完整摘要在 bundle_ede6484f.py 及发行目录检验记录.txt。
- 北京时间 2026-12-28 05:19 原票 3056 等待 419.9 秒后成功导出。实例 c15d2dec9b96b58c49cfb417，Job 上限 1225 MiB，直接工作集及提交峰值 822 / 741 MiB，退出 0。Godot 使用无头模式、Dummy 音频、单线程场景和 60 帧上限。savepack 正常结束，104 条资源，已检查双角色 SCN、13 张 CTEX、动作与三项画面更新、三档中文字体及许可。
- 北京时间 2026-12-29 封装票 25116，实例 76ad103e871b629f86131110，共享锁准入 1535 / 1279 MiB，启动余量 1925 / 3359 MiB，Job 上限 255 MiB，直接工作集及提交峰值 22 / 14 MiB，退出 0。以既有中间导出为输入，一次流式写出 EXE、ZIP 和摘要。未再次导出、启动游戏、解包或回读成品。未做硬件图形、实战或跨机验收。
- 默认流畅、垂直同步、上限 60。暂停后继续，至少隔一个物理步再续招。已知交接边界包括回响切入低防时右肘位移 485.98 毫米超出 400 毫米，以及 1.615 米挥空轻击与 1.625 米扫击穿掌。保留独立 QA 的判定范围。原机曾出现 Windows 141 图形超时。

## 打包命令和适用范围

以下为原始做法。队列与作业号严格绑定，现有交付已完成，不要再次提交。可在独立复原工作区只保留导出中间件、原始日志、输入及工具，使用第二组命令重新封装。恢复已交付版本优先使用首发 ZIP。

第一组在 `.runs/next_fighters/packaging` 下使用。准备脚本生成新时间戳目录。下列导出脚本仅适用于本次封存作业。若必须重新导出，先按新目录和新 export.ready.json 摘要单独登记队列和导出脚本，待新日志产生后重新绑定封装脚本与准入。不得套用本次签名直接重投。

```powershell
python -B -X utf8 prepare_ede6484f.py --seal win64-ede6484f.json --stage
python -I -B -X utf8 export_ede6484f.py plan
python -I -B -X utf8 export_ede6484f.py export
```

第二组在 `.runs/next_fighters/packaging/handoff-ede6484f` 下使用。要求原始目录结构、原机 Python、Godot 许可及已签发的导出现场都保留，且尚无目标目录、bundle 和 delivery.json。queue_entry.py 仅在专用入口不存在时生成该入口，原 run_serial.py 保留。两个入口同级，共用 .serial 的队列、互斥与峰值保护。计划须返回 win3bundle，遇到拒绝即停。

```powershell
python -I -B -X utf8 bundle_ede6484f.py --inputs-only
if ($LASTEXITCODE -ne 0) { throw '输入或日志不符' }
$q = '../../tools/run_serial_ede6484f.py'
if (-not (Test-Path -LiteralPath $q)) {
    python -I -B -X utf8 queue_entry.py
    if ($LASTEXITCODE -ne 0) { throw '队列版本不匹配' }
}
python -B $q --plan -- python.exe -I -B -X utf8 bundle_ede6484f.py
if ($LASTEXITCODE -ne 0) { throw '计划未通过' }
python -B $q --require-review -- python.exe -I -B -X utf8 bundle_ede6484f.py
```

## 仓库组交接范围

可归档本目录 README.md、delivery.json、bundle_ede6484f.py、queue_entry.py、inputs.sha256。原准备、无头导出脚本及其配置位于上一级。win64-ede6484f.json、export.ready.json 及共享队列含本机绝对路径，按本地资料留存。原版队列不变，专用入口可由 queue_entry.py 生成。无需将工具二进制、工作树、.godot、.serial、用户配置、中间件或整份 .runs 纳入源码仓库。发行物与源代码分别交接。

现场相对 packaging 为 `runs/cached-ede6484fc330-20261228-051144-189207/`。保留 export.ready.json、export.engine.log、export.queue.log、work 中的打包输入及 release 中间件。引擎声明来自 `runs/20261227-181415-510360/Godot-LICENSE.txt`。本地输入摘要见 inputs.sha256，路径相对 packaging。
