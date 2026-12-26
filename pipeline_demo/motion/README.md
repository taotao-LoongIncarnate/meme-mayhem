# Relay · 站立右直拳

[看原速与半速对照](Relay_Straight_R.mp4)　[看半速循环 GIF](Relay_Straight_R.gif)　`Relay_Straight_R.blend`（本机保留）　[带动画 GLB](Relay_Straight_R.glb)

左脚在前，右脚在后。重心先压向后脚，髋部启动后右肩前送，右肘伸至约 168°，左手回护面部。收拳时重心略微回摆，再回到守势。预览采用 36 个渲染姿势，在快速出拳阶段逐帧取样。原工程和 GLB 保留完整的 60 Hz 动作。

## 接触帧

片段 `Relay_Straight_R` 全长 1 秒。Blender 帧号从 1 开始，第 61 帧复用起始姿势。第 F 帧对应 Godot 时间 (F − 1) / 60 秒。

| Blender 帧 | 动作 | Godot 实测右腕前向位置 |
|---|---|---|
| 1–6 | 守势 | 第 1 帧 0.312 米 |
| 7–16 | 下沉、蓄力 | 第 16 帧 0.190 米 |
| 17–25 | 转髋、送肩、伸肘 | 第 25 帧 0.819 米 |
| **26–29** | **拳到最远处，建议接触窗口** | **0.855 米** |
| 30–46 | 屈肘收拳、重心回摆 | 第 46 帧 0.280 米 |
| 47–61 | 恢复守势 | 第 61 帧 0.312 米 |

程序如需测试，可按零起始逻辑帧 25–28 开启接触检测，在第 29 个零起始逻辑帧关闭，即 [0.4167, 0.4833) 秒。每次出拳对同一目标只结算一次。此处仅提供动作接触候选区间，未接入游戏攻击框、伤害或对手碰撞。

## Godot 4.8 验收

独立工程按 60 FPS 导入，关闭根节点下 AnimationPlayer 的关键帧优化。对比 [Godot 采样](godot_samples.json) 与 [Blender 采样](blender_samples.json)，共 61 个时点。前向取 Godot 世界 +Z，右腕取 Hand.R 骨骼原点。右腕从守势向前移动 0.54256 米，终点回到初始位置。两脚骨骼原点最大漂移约 0.00046 毫米，最大角度变化小于 0.00007°。该检查覆盖动作帧上的骨骼变换，不覆盖连续碰撞、材质观感或全部部件的穿插。

[验收报告](validation.json) 记录模型、绑定工程与动作文件的 SHA-256。仅针对这台 Relay 机械练习机核对 18 根骨骼、17 个绑定网格与具体骨名。导出 GLB 时给网格节点加 Shell_ 前缀，以保留原有骨名。

## 重建

从本目录在 PowerShell 运行。使用 Blender 4.5.18、Python 3 和 Pillow，以及 [Godot 小项目](../engine/README.md)。脚本读取上游文件，在本目录覆盖同名交付件。仅复验已有 GLB 时可单独运行最后一行。

```powershell
$blender = Join-Path $env:LOCALAPPDATA "Programs/Blender Foundation/blender-4.5.18-windows-x64/blender.exe"
foreach ($script in 'build.py','render.py','video.py') {
    & $blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python $script
    if ($LASTEXITCODE -ne 0) { throw $script }
}
python preview.py
if ($LASTEXITCODE -ne 0) { throw 'GIF generation failed' }
python verify.py
```
