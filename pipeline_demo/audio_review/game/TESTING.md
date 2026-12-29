# Windows 试玩版验收记录

## 2026-12-27 · 山城夜市 Plus 渲染修正版

当前单文件 `dist/Meme-Mayhem/Meme-Mayhem.exe` · [清单与完整摘要](../docs/demo/Plus-渲染核验清单.json) · [使用说明](../docs/demo/README.md) · 上版补键修正版 `dist/rollback/Plus-e810e573/Meme-Mayhem.exe`

当前 SHA-256 前缀为 `420b97faa539`，上版为 `e810e5737e05`。退出程序后可直接运行上版备份。上版没有独立渲染上限。

- **限帧**　启动探针读取到 `Engine.max_fps = 60`、物理步频 60、时间倍率 1，默认流畅且 MSAA 关闭，F2 往返保持限帧。项目明确请求垂直同步。导出包内 `project.binary` 相比上版新增 `application/run/max_fps = 60`，垂直同步和物理步频沿用引擎默认值。正常启动不进入跑分分支。
- **绘制**　星芒小半径保护、打击射线面积检查及三角形直绘、零宽进度条保护、固定方向和文字宽度缓存均保留。HUD 在残血拖尾、提示或气槽动画时由 `_process` 更新后排队重绘，静态变化仍立即重绘。HUD 原 UID 未变。未合入独立发光及四边形试验补丁。844 项回归通过，原公式的 494 组合成淡出样本中有 136 组三角化失败，修正后全部 494 组均跳过不可见尾部。该结果不代表实机错误率。
- **逻辑**　独立 QA 272 项、战斗 187 项、补键 215 项、导航 27 项全部通过。节奏统计四组共 162 局完成，属于独立统计，未计入断言数。
- **构建**　导入和导出均在独立副本运行。Win64 包内 47 项的范围、校验值及文件名与导出结果相符。运行脚本仅 HUD、放射线和界面面板三项变化。源工程与独立目录单文件均在正常时钟下无头运行，2 比 0 结束，胜方剩余血量依次为 14 和 65，退出码均为 0。
- **风险**　团队仅在 Intel UHD 关闭垂直同步、取消帧率上限的压力测试中报告 3 次驱动超时，已停止该测试。本轮未运行此类压测，未操作桌面。无头测试无法验证显示器同步、驱动稳定性、真实帧耗或画面观感。60 FPS 是渲染上限，实际性能待核验。

原始运行日志只保留在本地 `docs/demo/渲染复验/` 和 `docs/demo/补键复验/`。各版发行清单记录原始摘要。参见[核显诊断](../docs/demo/核显超时诊断.md)。

### 从主项目复验

在主项目根目录运行。独立 QA 默认读取当前仓库的 `game/`。[启动探针源码](../docs/demo/渲染复验/cap_check.gd.txt)在工程外单独执行，不打入发行包。以下命令将回归与导出放在新的临时目录，避免覆盖主项目和已有发行版。

```powershell
$editor = "$env:USERPROFILE\AppData\Local\Programs\Godot\4.8-stable\Godot_v4.8-stable_win64_console.exe"
python -X utf8 tooling/combat_qa/run.py ./game --editor $editor
if ($LASTEXITCODE) { throw "独立 QA 失败" }
$run = Join-Path ([IO.Path]::GetTempPath()) ("Mayhem-" + [guid]::NewGuid().ToString("N"))
$project = Join-Path $run "game"
New-Item -ItemType Directory -Path $project | Out-Null
Get-ChildItem -Force -LiteralPath game | Where-Object { $_.Name -notin @(".godot",".runs",".exports") } | Copy-Item -Recurse -Destination $project
& $editor --headless --path $project --import
if ($LASTEXITCODE) { throw "导入失败" }
$probe = Join-Path $run "cap_check.gd"
Copy-Item -LiteralPath "./docs/demo/渲染复验/cap_check.gd.txt" -Destination $probe
& $editor --headless --path $project --quit-after 20 --script $probe
if ($LASTEXITCODE) { throw "启动配置验证失败" }
foreach ($test in "charged_chords","regression","render_geometry","navigation","pace") {
    & $editor --headless --path $project --script "tests/$test.gd"
    if ($LASTEXITCODE) { throw "$test 失败" }
}
& $editor --headless --path $project --quit-after 9000 -- --auto
if ($LASTEXITCODE) { throw "工程对战失败" }
$exe = Join-Path $run "Meme-Mayhem.exe"
& $editor --headless --path $project --export-release Win64 $exe
if ($LASTEXITCODE) { throw "导出失败" }
$log = Join-Path $run "release.log"
$proc = Start-Process -FilePath $exe -WorkingDirectory $run -WindowStyle Hidden -Wait -PassThru -ArgumentList @("--headless","--log-file",('"' + $log + '"'),"--quit-after","9000","--","--auto")
$result = Get-Content -Raw -Encoding utf8 -LiteralPath $log
if ($proc.ExitCode -ne 0 -or $result -notmatch "MATCH COMPLETE" -or $result -match "ERROR:|WARNING:") { throw "导出包验证失败" }
$result
```

检查每项的失败数、错误和警告，确认两次对战日志都出现 `MATCH COMPLETE`。清单记录的是打包时的源码快照，本文在导出后补写。

## 历史记录 · 2026-12-27 · 山城夜市 Plus 补键修正版

补键修正版现存于 Meme-Mayhem.exe `dist/rollback/Plus-e810e573/Meme-Mayhem.exe`，来源为主项目 `game/` 的干净副本，使用本机 Godot 4.8.stable.official.6b1d9928d 标准版无头导出 Win64 Release。新包 SHA-256 前缀为 `e810e5737e05`。回退时先关闭游戏，再打开原 Plus 备份 `dist/rollback/Plus-90fac7e4/Meme-Mayhem.exe`，其摘要前缀为 `90fac7e444dd`。完整摘要见[修正版清单](../docs/demo/Plus-补键核验清单.json)。

### 复现与修复

用独立 QA 从主目录创建临时副本。双方间距 1.1 米，誓约持一格气，立誓一帧后松开 190 帧。比较同按、先按住方向与技能再晚 1 或 2 帧补防御、先按住防御再晚 1 或 2 帧补方向与技能。闪反和防反由对手在补齐时按轻击。数字为该固定场景 60 帧后的伤害。

| 满蓄招式 | 上版先技后防 | 上版先防后技 | 修正版同按及两种补键顺序 |
| --- | --- | --- | --- |
| 推掌 | 17 | 26 | 26 |
| 突进 | 14 | 23 | 23 |
| 闪反 | 17 | 26 | 26 |
| 防反 | 20 | 24，未扣气 | 29 |

先按技能会开始换誓并清空旧蓄力。修正版在换誓起手的两帧内暂存旧誓言，只有补成强化招时才按原誓言匹配蓄力。普通换誓仍立即清空，受击会作废暂存。若先按防御已触发普通精准防御，则在原动作上升级，不重置八帧判定。两种顺序都只扣一次气。方向以对手所在侧为准，重击与技能的大招判定优先于强化。

### 本轮结果

| 项目 | 结果及记录 |
| --- | --- |
| 独立玩法 QA | 修复前 267/272，修复后 272/272。两次使用同一探针，原有 144 项均通过 |
| [新增专项](tests/charged_chords.gd) | 215 项通过。覆盖 1P/2P、两种朝向、四种誓言、补键顺序与延迟、长按、气量不足、错向、换誓受击和八帧防反边界 |
| 原有测试 | 战斗 187 项通过，包含 90 局 CPU 对战。导航 27 项通过，包括切换画质、练习和重赛。原脚本未改动 |
| 发行核验 | 干净导入和导出成功。源工程和单文件均加载 LanternQuay 舞台与独立 HUD，2 比 0 正常结算，胜方分别剩 14、65 血，退出码均为 0 |

首轮沙箱导入出现安全保存错误，未计为通过。获准使用本机 Godot 后重新在干净副本执行。发行包与通过无头测试的包逐字节一致。仅战斗脚本在运行源码中发生变化，重新导出时三个场景的二进制内容和 UID 缓存也有变化。上线前仍需人工验证图形窗口、手感、音效及多人同键盘输入。本轮未操作 GUI。

---

# 历史记录 · 早期 AllStars.exe

下面保留更早版本的测试记录。旧导航计数、旧路径和窗口测试仅适用于当时的构建。

## 实测范围

Godot 4.8.stable.official.6b1d9928d 标准版，GDScript，固定 60 Hz，兼容渲染器。核心模块在本工作树 game，HUD 来自交付的 ui。干净导入的临时整合工程 .runs/playtest 额外加载同批舞台快照。未取代主工程文件。

交接使用 .exports/AllStars.exe，Windows x64 单文件，111,961,408 字节。旧的 Duel 和 Duel-Preview 是过程版本。最终包无头运行两局正常结束，比分 2 比 0，日志在 .runs/AllStars.log。窗口渲染实测八张图见 .runs/final，日志在 .runs/final-graphics.log。干净导入、导出、启动与截图记录无警告或错误。

| 检查 | 结果 |
|---|---|
| tests/regression.gd | 187 项通过，含 90 场混合难度 CPU 对战。检查所有方向技、普通攻击、进退、跳、蹲防、投与拆投、气量、命中取消、惩罚、停帧和到期边界 |
| tests/navigation.gd | 17 项通过。向主程序提交按下和松开事件，验证换人、同屏双人、菜单、暂停、下一局、重赛、四种练习靶和复位 |
| 主程序 --auto | 同种子两局 2 比 0，存活方分别剩 14、65 血。自检同时匹配日志和退出码 |
| 图形窗口 | Intel UHD Graphics，1280×720 检查选择、教学、开局、命中等截图。通过窗口输入验证方向键、回车、练习、L 立誓、K 反悔、Tab 换人、L 存招、Esc 暂停。窗口操作检查在调整新手难度前完成 |
| 音效 | 启动时合成十组短音，实机有声路径参与运行。无配乐。无声驱动跳过播放。未进行听感盲测 |

## 时间与压力

用 tests/pace.gd 固定种子。时间含命中停顿，不含选人、开场和结算。CPU 互打交错双方角色和三档难度。单档对静止靶则固定 1P 全程零输入，2P 攻击，角色每局互换。静止靶只用于观察无抵抗时的进攻速度，不能推断真人对局时长或胜率。

| 指标 | 调整前 | 调整后 |
|---|---:|---:|
| CPU 互打 90 局平均秒数 | 13.88 | 31.59 |
| 最长秒数 | 24.47 | 65.05 |
| 1P / 2P 胜局 | 51 / 39 | 50 / 40 |
| 誓约 / 回响胜局 | 52 / 38 | 41 / 49 |
| 胜方剩至少 65 血 | 26 | 18 |
| 同一攻击者相邻两次挥击同招 | 184 / 1917 | 248 / 3330 |
| 同一受击者间隔不足 35 帧再中一段新攻击 | 42 | 1 |
| 新手对静止靶 24 局平均秒数 | 14.80 | 32.22 |
| 标准对静止靶 24 局平均秒数 | 9.44 | 16.90 |
| 挑战对静止靶 24 局平均秒数 | 8.40 | 12.34 |

前后原始记录在工作树 .runs/pace-before.log 和 .runs/pace-final.log。只把 swing 事件计为挥击。新一段攻击指本次 hit 后攻击方的连击数为一，快速补刀指标也包括非致命攻击。调整涉及出手后的拉距、观察防守、重新接近、受压应对、避免重复起手、领先方减少追击和新手出招提示。

## 复现重点

- 硬直最后一帧仍然计为连击。1.15 米轻击命中后，停顿结束起第 6 帧按重击，持续防御的对方剩 84 血，显示两击。晚一帧则挡住，剩 95 血。
- 1.18 米，誓约前技一帧，松开 19 帧，轻击六帧。停顿第 1 至 4 帧或恢复首帧点前一次，均出突进。后撤闪反和精准防反分别覆盖同组时机。
- 回响 1.4 米满气，重技 54 帧，松开 318、319、320 帧分别再按技。前两组为第九击，最后一组回普通存招。第九击放出时对方不防、站防、起跳分别剩 62、80、82 血。
- 回响 1 米无盘后技仅提示，不产生伤害。2.8 米前技、撤盘分别命中一次共 15 点。1.85 米退 12 帧骗对方推掌挥空，前移 7 帧再上挑，己方无伤，对手剩 87 血。

## 仍需真人确认

正式动作与最终场景还需在主项目合并后重看。当前采用无人物原型的立体测试人形，按身位、招式高度、方向和姿态裁决。真人输入延迟、两人同键盘硬件冲突、低帧机器体验、招式预告是否充分、难度与对局乐趣仍需盲测。
