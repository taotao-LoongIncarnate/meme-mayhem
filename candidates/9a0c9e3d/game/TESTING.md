# Windows 试玩候选 · 复验方法

适用本目录的 Godot 4.8 标准版工程。玩家请先读 [操作手册](CONTROLS.md)。从仓库根目录或任何只含 game 的新目录均可执行工程回归。测试不依赖 Git、开发者工作树、已安装的发行包或外部美术目录。

## 串行无头回归

下例在 PowerShell 中运行，Godot 4.8 控制台程序由 GODOT4 指定，或使用示例安装路径。导入和测试都使用 Dummy 音频驱动。用专用引擎副本及其同目录的空白 _sc_ 标记可隔离编辑器配置。游戏无头模式跳过个人设置文件，设置保存测试只用临时路径。

```powershell
$ErrorActionPreference = "Stop"
$editor = $env:GODOT4
if (!$editor) { $editor = "$env:USERPROFILE/AppData/Local/Programs/Godot/4.8-stable/Godot_v4.8-stable_win64_console.exe" }
$logs = New-Item -ItemType Directory -Force .runs/verification
$log = Join-Path $logs.FullName "import.log"
& $editor --headless --audio-driver Dummy --single-threaded-scene --path game --log-file $log --import
if ($LASTEXITCODE -or (Select-String -LiteralPath $log -Pattern 'ERROR:|WARNING:')) { throw "import" }
./game/tests/Verify-Game.ps1 -Editor $editor -MeasureAudio
```

- 日志和生成的测试文件在 game 同级的 .runs/verification，按需新建。验证脚本逐项检查进程退出码、预期标志、脚本错误、失败和警告。仅运行最后一条时应先有完整导入缓存。
- 可选 -MeasureAudio 需要 Python 3 和 NumPy。它重复采集事件核对确定性，仅用离线 PCM 重建 48 kHz 混音并写出 audio/metrics.json。旧音效和旧动作脚本均作为 .gd.txt 测试夹具随附。省略该开关仍执行 38 个音效场景和正式场景接线测试。-Pace 另跑节奏统计。
- camera_bounds.gd 以 60 Hz 逻辑分别模拟每步、隔步更新镜头。38 组真实输入覆盖单跳、双跳、近投跳脱、交错起落、击飞、墙边与 5 组越顶换边。按 1280×720 等效尺寸检查模型顶点与视口、上栏、底部气槽的间距。camera-full.csv 和 camera-half.csv 分别记录 3894、1947 个取样点。这里只测几何范围，不测渲染帧率。
- 仓库中若已有独立验收入口，可再运行 `python -B -X utf8 tooling/combat_qa/verify.py ./game`。默认只做无头检查。它在临时副本内补发回焦通知，兼容两种招式写法，原探针保持原样。独立检查不属于工程运行依赖。
- 导出预设使用 all_resources 和内嵌 PCK，排除 tests/* 和 training/verify.gd。测试、夹具、临时音频和开发日志均不供游戏启动使用。导出验证需另行执行。

## 本版证据边界

- 游戏主场景、训练、菜单、重赛和难度对照通过脚本输入复核。手柄使用模拟连接及按键。失焦、设备断线和窗口选择仅由代码模拟。第九击在最后一步先裁决释放，超时后只按技恢复普通存招。重开大招清除旧第九击。F3 按真实恢复与格挡状态更新提示。
- 动作组提供既有实机画面，显示致胜接触被 K.O. 横幅遮挡。伸缩掌托修正版与横幅后移 5 步在本工程仅做无头几何及状态验证。没有本次最终整合版的图形、帧耗、真实手柄、扬声器或打包验收。
- 原版 4.8 Windows 发行包与早期 Plus 截图属于历史版本。此前不限帧压力测试曾报告核显驱动超时。保持垂直同步、60 FPS 上限与 60 Hz 逻辑，推荐流畅档。实际帧率、音频设备延迟和听感需在目标硬件确认。
