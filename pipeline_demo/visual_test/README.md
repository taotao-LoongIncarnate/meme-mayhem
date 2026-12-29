# 通用机械练习人 · 显示层接入

[本地对照与招式浏览](index.html) · [五段对练动图](proof/sparring.gif) · [动作检查](proof/audit.json)

## 接入只需一个文件

把 [visual/body.gd](visual/body.gd) 放到目标游戏的 `res://visual/body.gd`，沿用现有的 `res://combat/duel.gd`。程序现有调用保持不变。先把实例加入场景树，调用一次 `setup(f.id)`，然后每帧调用 `show_pose(f, dt)`，打击停顿时传入 0。测试目录中的 combat、stage、main、capture、audit、before 和 proof 都不用放进游戏。

- `fighters/<id>.tscn` 和 `fighters/<id>.glb` 仍按原顺序优先加载。没有外部资产时才显示程序化练习人。外部模型动画映射延用原实现，本次只验收程序化分支。
- 身体局部 +X 为前，+Y 为上，摄像机从 +Z 看向舞台。由 `f.face` 镜像。横移、跳跃、受击位移、碰撞、掉血和判定继续由主程序决定。此文件不写入 Fighter 对象。
- 橙色练习人使用厚肩甲、方盔和大拳套，白色练习人使用后掠盔翼、窄前臂和轻型护胫。外壳、转轴、灯条和发光镜片分为四个 MultiMesh 批次，每个角色另有原来的脚下阴影。没有引入外部贴图或插件。
- 攻击从 MOVES 读取起手、有效和恢复时长。轻重拳区分前后手。上挑先前伸再抬升，扫腿由脚部完成，低防压低膝髋。远程技只画发力姿势，弹道和特效归原程序。拳头位置不定义攻击距离。

## 验收记录

Godot 4.8 标准版，GL Compatibility，Intel UHD Graphics。程序副本在原有导航和回归测试下分别通过 17 和 187 项。镜像及姿势检查覆盖 2 种机体、2 个方向、21 个招式与 10 个基础状态，共 4,236 个样本，逐样本重复调用零时间步检查关节不变。记录见 [audit.json](proof/audit.json)。地面下界按各装甲局部轮廓和世界变换保守估计，最小值约 1 毫米。前进行走稳定支撑期，按相邻逻辑帧测得的最大水平漂移为 0.106 毫米以内。该数字不覆盖倒退、转向、碰撞推挤、击退或冲刺。

动图由五场独立输入回放组成，使用原版 duel.tick，每两帧抓取一次，以约三分之二速度播放并加段间停顿。轻拳命中扣 5 点，重拳格挡不扣血，上挑扣 10 点，扫腿破高防扣 8 点，终局片段将受击方初始生命设为 5 点。其他 PNG 采用指定状态和逻辑帧摆拍，便于检查轮廓。截图使用夜市场景本地快照，关闭舞台脚本逐帧更新，未叠加 HUD、镜头震动或火花。未实测整机帧率，也未穷举所有取消、极限距离和多段攻击组合。

## 独立复现

在本目录运行以下 PowerShell 命令。需要本机 Godot 4.8 和装有 Pillow 的 Python。夜市快照在本地 stage 目录，未纳入本次程序交付。若缺少该目录，捕获工程使用自带的 dojo。复现会更新本目录中的截图和报告。

```powershell
$godot = 'Godot_v4.8-stable_win64_console.exe'
New-Item -ItemType Directory -Force -Path .capture, proof | Out-Null
& $godot --headless --path . --import
& $godot --headless --path . --script res://audit.gd
& $godot --path . --resolution 1152x648 --audio-driver Dummy -- before
& $godot --path . --resolution 1152x648 --audio-driver Dummy -- poses
& $godot --path . --resolution 800x450 --audio-driver Dummy -- reel
python assemble.py
```

原始人物脚本快照 [visual/before.gd](visual/before.gd) 的 SHA-256 为 `c0ce667e76fd6ee9a0a8de74006d9643afb5c75f5e6b18d36f7f10f3f6e7bfe9`。本次测试的 [combat/duel.gd](combat/duel.gd) 快照为 `515603b2e7f63626a914e30567bf94feff404b09578926b501fb5d9e5aa6e694`。
