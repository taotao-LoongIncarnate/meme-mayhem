# 誓约与回响 · 本地接收与复核

从[双角色入口](index.html)打开[誓约原图集](../../art/playable/oath/index.html)、回响预览及两份相对路径工程。支持直接打开本地 HTML。接收范围为两件独立原创角色美术、复验资料、共用骨架与独立 02 静态样品。原游戏、候选工程、已发包及根目录总览仍沿用原版。

| 角色 | 游戏交件 | 字节 | SHA-256 |
| --- | --- | ---: | --- |
| 誓约 | [oath.glb](../../art/playable/oath/oath.glb) | 6,395,028 | `65610c876e5c0e489269d95d767ad1dac0d265d51d2b0fd368ee5fddf57cfc04` |
| 回响 | [echo.glb](../../art/playable/echo/echo.glb) | 5,832,320 | `d887dacd58e6b92e5db7802a4678099d12308bb25353e607af1bd0b98ced1a8d` |

## 收件依据

- [誓约清单](receipt-oath-v1.json)的 source 对应原始 OATH-v1.0.0.zip 内 51 项，received 对应主项目 51 项，文件名相对 art/playable/oath。原 ZIP 的 SHA-256 为 `dff1520db1cd1a8fd31feda62020368a7a527de54060ce19360a7d5d4d671d46`。没有复制 ZIP。主项目的 [SHA256SUMS.txt](../../art/playable/oath/SHA256SUMS.txt) 覆盖同目录其余 50 项。两版清单不可混用。
- 保留全部 17 张誓约渲染图，仅移去 PNG 中的 File 字段。其余 PNG 块与原始文件一致，六张纹理、网页、游戏 GLB 和姿势输入逐字节保留。脚本默认从 inputs 读取封版骨架与姿势，Godot 入口读取项目级公共接口。打包脚本只新建带 portable 标识的文件。渲染记录清除本机路径与调度信息，保留原交付渲染结束时约 24 字节未释放的提示。该记录来自交付方。
- [回响、02 与公共工具清单](receipt-echo-02.json)的路径相对主项目根目录。[原接收说明](README.md)中的未读回提示描述上一次收件，本轮补充记录见下。02 的 17 个独立静态文件仍在 art/maquette_refinements/02，包含三张对照图。既有 art/maquettes/yu 与旧手板继续保留，静态样品不进入游戏。
- 原始压缩的 oath.blend、echo.blend 分别保存于主项目 `.runs/next_fighters/repo/handoff-oath-v1/private/`，只供本机私有回退。按 original_native 核对原件，恢复到空目录，不要替换相对路径版。保留交付方原件与上游 ZIP，临时目录不受 Git 保护。本轮没有创建 Git 检查点。

## 复验

在主项目根目录以 Python 3.11 以上运行。第一条命令只读，包含上一批 63 文件、11 依赖、02 的原始双格式静态报告与 GLB 结构、两份 45 骨角色层级与权重、页面目标、清单和本次 Blender 读回证据。可选参数 `--source-zip` 接收交付方原始 ZIP 路径，`--game` 接收新集成副本的 game 目录，按实际需要提供。旧游戏与原始 f0d3fa29 均不应当作新版输入。

```powershell
python -B -X utf8 tooling/next_fighters/verify_oath.py
```

本轮另在隔离目录用单线程 NumPy 从两个 GLB 重算 inspection.json、contact.json、audit.json，三份结果均与交件 SHA-256 相同。需要重算时在空实验目录按[誓约重建说明](../../art/playable/oath/README.md)复制角色目录，单独执行 verify.py，不需生成网格。回响和 02 的实验目录及重建命令见[原说明](README.md)。核验 02 采用已有双格式报告、实物哈希和静态解析，本轮未重新渲染或导入 02。

## 工程与纹理

Blender 4.5.18 经同一队列单锁、后台两线程、禁用自动脚本读回四份工程，等待 350.9 秒，退出码 0。誓约用与主项目逐字节相同的隔离副本，回响用主项目相对版。两套副本与各自原始压缩工程的网格坐标和面角索引摘要、45 根骨骼、绑定及打包纹理一致，外链库均为 0。誓约有 27 个绑定网格、6 张打包图，6 张均与同目录文件字节一致。回响有 1 个绑定网格和 1 张内嵌织纹，使用打包数据。两套工程都未保存或回写。

[读回报告](native-oath-echo.json)按誓约相对版、回响相对版、誓约原件、回响原件排列。geometry 覆盖按网格名排序的顶点坐标和面角顶点索引。图像摘要取自打包数据。对照同时检查骨名、绑定数量、材质数、外链库数量及实际图像尺寸。未渲染，不能从这些值推断画面和帧率。

如需再次读回，预设 BLENDER_BIN 为本机 Blender 4.5.18 路径。先确认主项目的共享启动器可用，当前已有同一任务时勿重复提交。以下命令只读两份相对版，结果写入独立文件。

```powershell
$P = (Get-Location).Path
$q = "$P/.runs/next_fighters/tools/run_serial.py"
$h = "$P/tooling/next_fighters"
$out = (New-Item -ItemType Directory -Path (Join-Path "$P/.runs" ([guid]::NewGuid().ToString()))).FullName
$env:NEXT_FIGHTERS_WAIT_SEC = '14400'
$env:OMP_NUM_THREADS = '2'
$env:OPENBLAS_NUM_THREADS = '1'
$env:CUDA_VISIBLE_DEVICES = '-1'
$env:BLENDER_USER_RESOURCES = $out
python -B "$q" --status
if ($LASTEXITCODE) { throw 'queue' }
python -B "$q" -- "$env:BLENDER_BIN" --background -t 2 --factory-startup --disable-autoexec --python-exit-code 1 -P "$h/read_native.py" -- "$out/read.json" "$P/art/playable/oath/oath.blend" "$P/art/playable/echo/echo.blend"
if ($LASTEXITCODE) { throw 'Blender' }
python -B -X utf8 "$h/verify_oath.py" --readback "$out/read.json"
```

## 最终归档仍待处理

- 以整包冻结时的工程清单重核两份 GLB、动作文件、HUD、集成工程、回归结果与包内资源。当前仅核对了开发副本中的两份 GLB。双人动作穿插、游戏内光照、实际帧率和可执行文件均未在本轮验证。
- 正式归档要纳入两份模型、图集、源脚本、输入、公共模块、读回证据、接收记录与必要的本机资产恢复清单。保留当前文件字节与行尾。原生工程、原始压缩文件与脱敏前材料保持本机私有，不混入 Git。排队状态、用户目录、实验副本和重建临时包不归档。
