# Windows 试玩候选 · 复验方法

Godot 4.8 标准版。玩家操作见 [操作手册](CONTROLS.md)。启动和构建必须包含两份正式 GLB 和动作模块。

## 串行无头回归

在 next_fighters 下执行。Queue 指向共享的 run_serial.py，Editor 指向 Godot 4.8 控制台版。验证自动复制干净的 game，隔离引擎缓存、用户设置和临时文件。默认只检查，不打包。

```powershell
./tools/Build.ps1 -Queue $env:FIGHTER_QUEUE -Editor $env:GODOT4
```

- 日志和生成的测试文件在 game 同级的 .runs/verification，按需新建。验证脚本逐项检查进程退出码、预期标志、脚本错误、失败和警告。脚本在隔离副本中调用 tests/Verify-Game.ps1。
- 可选 -MeasureAudio 需要 Python 3 和 NumPy。它重复采集事件核对确定性，仅用离线 PCM 重建 48 kHz 混音并写出 audio/metrics.json。仅旧音效作为 .gd.txt 测试夹具随附。省略该开关仍执行 38 个音效场景和正式场景接线测试。-Pace 另跑节奏统计。
- camera_bounds.gd 以 60 Hz 逻辑分别模拟每步、隔步更新镜头。38 组真实输入覆盖单跳、双跳、近投跳脱、交错起落、击飞、墙边与 5 组越顶换边。按 1280×720 等效尺寸检查蒙皮关节极值代表点与视口、上栏、底部气槽的间距。camera-full.csv 和 camera-half.csv 分别记录 3894、1947 个取样点。这里只测几何范围，不测渲染帧率。
- 导出预设使用 all_resources 和内嵌 PCK，排除 tests/* 和 training/verify.gd。测试、夹具、临时音频和开发日志均不供游戏启动使用。导出验证需另行执行。

- night_trajectory.gd 对所有表面检查绑定和权重，按主影响骨骼选择局部轴向极值顶点，保留混合权重和逆绑定矩阵。转动前臂后验证真实顶点位移，并检验镜像、同角色独立配色、逐招挂点及停帧。几何采样不能排除极值点之外的全部穿插。night_cues.gd 用实际战斗指令复核四种立誓和留击的指示时机。

## 本版证据边界

旧图和旧画面测试记录不适用于这两名新角色。无头测试不包括显卡实机画面、抗锯齿、帧耗、真实手柄、扬声器和发行包验收。具体通过范围以新候选日志为准。

## 近景双人专项

- tests/guard_impact.gd 复现本地双人第 157 步破誓推掌，双向分别测试格挡与直接命中，重复开启减少闪烁。检查伤害、停帧、角色材质、盾与眼睛、出手点、浮字和左右锚点。只验证几何投影与实际代码运行，效果仍需实帧复拍。
- camera_bounds.gd 使用 expanded 和 expanded half 另测 46 组场景，覆盖举拳胜利、开场、第九击和誓约。主工程无头检查在 Verify-Game.ps1 中串行执行。
- 工程外 tools/Verify-Visual.ps1 需要传入已导入副本 Imported 和新日志目录 OutDir，只向额外创建的副本加入材质、倒地与上挑探针。通过 Verify-Game 不能代替这组专项。
