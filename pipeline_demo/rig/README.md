# Relay 机械练习人 · 绑定交接

在 Blender 4.5 LTS 打开 `Relay_Rig.blend`（本机保留），选择 `RelayRig`，切到姿态模式。建议动作工程另存到动作目录，重跑绑定脚本会更新此处的生成文件。

![左侧为静止骨架示意，右侧为右肘弯曲 90°、左肩前摆 55°](preview/Relay_Rig.png)

左侧圆点表示各骨骼起点，细线表示肩和髋的父子关系。预览省略地面根骨。右侧同时摆动两条手臂，验收脚本逐侧、逐关节单独测量。两份绑定资产都保持初始姿势，无关键帧。

## 给直拳动作师

- Blender 世界坐标以米计，Z 向上，角色面向 −Y，自身左侧为 +X。身高 1.825 米。GLB 导出后以 +Y 为上、+Z 为正面，左右后缀均按角色自身。
- 一件刚性网格对应一根同名骨骼，所有顶点权重为 1。通过姿态骨控制网格，网格对象自身的原点不会跟随蒙皮移动。腕点取 `Hand.R.head`，拳端参考点取 `Hand.R.tail`。转换到世界坐标时左乘骨架的 `matrix_world`。实际命中范围需由动作和玩法环节另定。
- 两侧上臂、前臂均用 XYZ 欧拉角，局部 +Y 指向骨尾，局部 +Z 沿正前方在骨骼垂直平面内的投影。绕局部 +X 旋转可向前摆动。初始手臂略有外展、屈肘，局部角度是相对初始姿势的增量。
- 仅提供 FK。手为一块刚性拳套，无独立手指、IK 或武器挂点。出拳时调整胸部、上臂、前臂和手的朝向。应在原生工程里制作动作，GLB 重新导入时软件可能重建骨尾与局部轴。

```text
Root
└─ Pelvis
   ├─ Spine → Chest
   │          ├─ Neck → Head
   │          ├─ UpperArm.R → Forearm.R → Hand.R
   │          └─ UpperArm.L → Forearm.L → Hand.L
   ├─ Thigh.R → Shin.R → Foot.R
   └─ Thigh.L → Shin.L → Foot.L
```

在未打关键帧的工程中复现右肘测试，可在 Blender Python 控制台执行以下代码。

```python
import bpy, math
rig = bpy.data.objects["RelayRig"]
arm = rig.pose.bones["Forearm.R"]
arm.rotation_euler.x = math.radians(90)
bpy.context.view_layer.update()
print(rig.matrix_world @ rig.pose.bones["Hand.R"].tail)
arm.rotation_euler.x = 0
bpy.context.view_layer.update()
```

## 重建与核验

在项目根目录用 PowerShell 运行。脚本从同级的 `model/Relay.blend` 与 `model/joints.json` 读取静态网格、父子关系和骨骼端点。只在 `rig/` 生成交付文件。

```powershell
$blender = Join-Path $env:LOCALAPPDATA "Programs/Blender Foundation/blender-4.5.18-windows-x64/blender.exe"
& $blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python pipeline_demo/rig/bind.py
if ($LASTEXITCODE -ne 0) { throw '绑定验证失败' }
```

`bind.py` 在本目录的临时子目录生成绑定工程和 GLB，回读验证后自动调用 `preview.py` 渲染预览。所有检查通过后，脚本依次替换工程、GLB、预览图和验收记录，再次比对输入与输出的 SHA-256。制作动作前请确认 [验收记录](validation.json) 中的 `input_sha256` 与建模目录的 `verification.json` 及实际文件一致。

两种格式都按部件与源模型逐三角面核对。脚本将拆分后的顶点匹配到最近的源顶点，逐面比较三点、绕序、材质名和重复次数。坐标容差为 0.02 毫米。报告还包含骨架层级、静止局部轴、关节起点和刚性权重的检查结果。左右肩分别前摆 55°、左右肘分别弯曲 90°，逐点比较预期刚性旋转、未参与部件的静止状态和归位位置。记录中的 `hand_forward_m` 是手部网格所有顶点的平均前移量，拆点后与原生工程可有差异。

验收范围限于 Blender 回读和上述动作。未进行全角度碰撞检测、道具握持或 Godot 运行测试。
