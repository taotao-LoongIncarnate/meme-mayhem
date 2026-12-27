# 回响稳定版与 02 静态精修 · 本机接收记录

从主项目根目录复验。收件和游戏发行分别管理，本批不变更游戏。以下所有路径均相对项目根目录。

```powershell
python -B -X utf8 tooling/next_fighters/verify_receipt.py
```

[暂存清单](receipt-echo-02.json)保留逐文件 SHA-256，source 记录接收前字节，received 记录落地字节，inputs 指向固定的项目内依赖。校验程序检查 45 骨层级、GLB 数量与顶点影响、静态双格式报告、版本及参考件。交接清单不等于 Git 暂存区，不包含任何工作树绝对路径。

- [回响](../../art/playable/echo/STABLE.md)的 GLB 保持 d887dacd。9 张图仅移除 PNG File 文本块，全部图像数据保持一致。原生工程的文档路径和纹理路径改为 Blender 相对路径，清掉图像路径尾部旧字节，以未压缩 Blender 4.5 文件保存。原始压缩件保留在交付方。结构对照不替代 Blender 实际读回。没有重渲染。
- [俞涛](../../art/maquette_refinements/02/README.md)为新独立静态版本。17 项包含三张 studies 对照、脚本和原始报告，逐字节保留。保留旧版 art/maquettes/yu/ 与手板。不要将这套样品放入游戏。
- [骨架合同](rig/CONTRACT.md)与两份 JSON 是双角色共用基准。保留 rig/fighter_rig.py、rig_pose.gd、verify_blender.py 和 checks 的最小工程及验证脚本，剔除试件、缓存和用户目录。motion/fighter_motion.gd 只对应回响本轮导入采样，不代表已验证最新双人对战。Duel 从 candidates/f0d3fa29/game/combat/duel.gd 读取。
- 仅保留回响正式交件中的短文本 headless.log 作为原始导入证据，不包含本机路径。contact-source.json 只收录 282 与 894 两个历史接触时点的回响骨架输入。保留早期展示用 motion.json、本轮 live_motion.json 和单人图。手势、接触和帧率仍需整合版核验。

## 在独立副本重建

只在主仓运行一次 `python -B tooling/next_fighters/restore_queue.py`。已有共享启动器时保持原样。全新恢复环境才会从随附源码补回共享启动器。所有工作树指向同一主仓和[共享队列](tools/README.md)，不得在副本里另开队列。先确认队列与内存状况。

下列 PowerShell 示例以主仓为当前目录，使用 Python 3.11 以上和 NumPy。旧版参考的完整复建另需本机保留的 YuTao.blend、两张原图及 Pillow。Blender 4.5.18 与 Godot 4.8 的可执行文件路径分别由环境变量 BLENDER_BIN、GODOT_BIN 提供。只在允许的环境执行渲染与引擎复验。

```powershell
$ErrorActionPreference = 'Stop'
$env:NEXT_FIGHTERS_PROJECT = (Get-Location).Path
$lab = (New-Item -ItemType Directory -Path (Join-Path '.runs' ([guid]::NewGuid().ToString()))).FullName
Copy-Item -LiteralPath art/playable/echo -Destination "$lab/echo" -Recurse
Copy-Item -LiteralPath art/maquette_refinements/02 -Destination "$lab/02" -Recurse
python -B "$lab/echo/replay.py"
if ($LASTEXITCODE) { throw 'contact' }
python -B "$lab/echo/audit.py"
if ($LASTEXITCODE) { throw 'audit' }
python -B .runs/next_fighters/tools/run_serial.py --status
```

后续按[回响交接说明](../../art/playable/echo/交接.md)在 `$lab/echo` 依次用 PowerShell 子进程调用 rebuild.ps1、inspect.ps1，前者只在副本重建，后者使用隔离用户目录和无头静音模式。按[02 说明](../../art/maquette_refinements/02/README.md)在 `$lab/02` 以 `-Project $env:NEXT_FIGHTERS_PROJECT -Blender $env:BLENDER_BIN` 指定主仓与程序。先 check，再按需重建。生成物不要回写本批受检目录。新渲染图、保存后的原生工程和重建 ZIP 可能带本机信息，需重新脱敏和核验。
