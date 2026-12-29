# 誓约与回响 · 夜间显示候选

**状态为无头验收通过，待授权后再做图形对照。** 本目录来自本机 main 的 `a98dc15` 快照。主项目、发行包和正式角色资源未改动。接入只取 [game/visual/body.gd](game/visual/body.gd)，保留目标 [body.gd.uid](game/visual/body.gd.uid) 的 `uid://dig5ctfo1ll4s`。原有 `setup(id)`、`show_pose(f, dt)`、`root` 和外部模型优先级不变。回退可用 [原脚本文本](body.a98dc15.gd.txt)。请勿整体覆盖游戏目录。

| 内容 | SHA-256 |
|---|---|
| 基线 body.gd | `a553881aff0a1eb56feb864811ec78a0e4b35ffe0d86946a2e445efb9d5052c4` |
| 候选 body.gd | `956b50a3aea0c799cd1976a7380f5ceeeabf55d8b81345e1d912ac8c882282eb` |

## 画面与动作

主项目 docs/demo/duel.png 的守势中，肩甲上沿和盔底靠得太近。hit.png 与 blocked.png 的拳套、面罩及打击特效在画面中线重叠。候选压低肩甲，收薄下颌，留出深色颈圈。护面手降低并稍向前挪。板甲使用较粗糙的涂层，关节保留金属反光。反馈集中在镜头侧肩轴，左右换位仍朝向镜头。

- 誓约保持红橙厚肩甲。未立誓时锁梁打开，普通誓言生效才合锁，满 1、2、3 秒各增加一格。抬拳、前指、内收和高防分别对应不用重击、前进、后退和防御。消耗誓言后松锁。大招誓言单独读取五秒计时，计时中锁闭，释放或到期后打开。
- 回响保留白青薄甲与后掠盔翼。肩部转盘空仓时指针暗，平指代表快击，斜向上代表上挑。第九击待发时八格环灯亮起，指针指向预留方向。消耗或到期后熄灭。留招后后手贴身，快击向前，留存上挑向上释放。
- 轻拳提早出手，重拳多压髋再送肩。保持原步幅、脚尖支点、命中有效帧、停帧和握拳构造。没有写入战斗对象或修改判定。

## 本轮验证

[轨迹记录](reports/trajectory.json) 覆盖 2 台机、2 个方向、21 招与 10 个基础状态，共 4,236 个姿势样本。检查了变换、肢段、地面下界和停帧。采样中的几何最低下界约 1 毫米。稳定前进时支撑脚最大单帧水平漂移约 0.106 毫米，不涵盖击退、切换方向和所有取消组合。

[机制与基线对照](reports/cues.json) 通过 3,678 个逻辑帧的输入演练及姿势对比，共 11,125 次断言。覆盖换誓、违约、超时、存快击、存上挑、第九击消耗和过期。重拳起手髋部最低点比轻拳低约 16.6 厘米。回响释放上挑时，第 19 个零起始逻辑帧的前拳比快击高约 56.2 厘米。静立时头部与近肩中心纵向距离，誓约从 31.9 增至 40.7 厘米，回响从 31.9 增至 40.1 厘米。中心距离不能证明最终画面无遮挡。

| 每台机 | 誓约 | 回响 |
|---|---:|---:|
| MultiMesh 批次 | 4 → 4 | 4 → 4 |
| 可见实例 | 137 → 124 | 136 → 128 |
| 网格三角面合计，未计阴影等重复绘制 | 12,096 → 10,432 | 12,032 → 10,816 |

Godot 4.8 标准版无头复测 [补键](reports/charged_chords.log) 215、[战斗](reports/regression.log) 187、[界面几何](reports/render_geometry.log) 844、[导航](reports/navigation.log) 27 项，合计 1,273 项无失败。此处是候选快照测试，未重打发行包。首次无头导入退出码 0，出现一条 [Safe save failed](reports/import.log)，具体路径未给出。五份贴图缓存均生成，导航测试已加载 LanternQuay 和外部 HUD；未申请提权或改系统设置。无头运行没有验证显卡帧率、反光、实际遮挡或闪烁。

## 本地复核

仅在本目录内使用原样快照。附加测试脚本位于 game/tests，结果保存在 reports。以下指令按顺序运行，保持项目的 60 帧上限和垂直同步。

```powershell
$godot = 'Godot_v4.8-stable_win64_console.exe'
foreach ($name in 'night_trajectory','night_cues','charged_chords','regression','render_geometry','navigation') {
    $log = Join-Path (Get-Location) "reports/$name.log"
    & $godot --headless --max-fps 60 --single-threaded-scene --path game --log-file $log --script "res://tests/$name.gd" --quit-after 600
    if ($LASTEXITCODE -ne 0 -or (Select-String -LiteralPath $log -Pattern 'SCRIPT ERROR|ERROR:|FAIL |WARNING:')) { throw $name }
}
```

图形对照待另行通知。优先查看近身格挡时的颈部暗缝、誓约合锁与满格后解锁、回响存招到第九击的转盘、强光下双侧可读性。
