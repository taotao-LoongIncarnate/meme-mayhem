# Relay · 机械关节练习人

本模型用于从建模到绑定、战斗动作的流程测试。以独立刚性零件表现关节，不含骨架、权重和动作。所有材质均为 Blender Principled BSDF 参数材质，GLB 自带材质，无贴图依赖。

![Relay 三分之四视图](preview/Relay.png)

## 给绑定同事

优先从 `Relay.blend` 另存副本。场景只有 17 个网格，均无父对象，已烘焙旋转、缩放，原点在各自的关节中心。手掌和手指视为一体。脚底在 Z = 0，高 1.825 米，A 姿宽 1.643 米、深 0.437 米。

- Blender 以米计，+Z 向上，−Y 朝前，角色自身左侧为 +X（.L）。GLB 为 +Y 向上，+Z 朝前。由 Blender 坐标换算为 GLB 坐标时用 (x, z, −y)。重新用 Blender 导入时转换已由导入器完成。
- 读取 `joints.json` 的 joints 字段，以网格名创建同名骨骼。head、tail 为 Blender 世界坐标。按 parent 建立层级，保持偏移，允许骨骼首尾分离。可在世界原点增加 Root 控制整体位移。
- 中轴链为 Pelvis → Spine → Chest → Neck → Head。Chest 分出左右 UpperArm → Forearm → Hand，Pelvis 分出左右 Thigh → Shin → Foot。
- 在绑定副本里，每个零件的全部顶点只赋给同名骨骼，权重为 1。也可做刚性骨骼父级绑定并保留世界变换。避免自动平滑权重把硬壳拉弯。
- 先试屈肘、屈膝、抬肩、踝部俯仰和原地转身。极限活动范围和穿插需在绑定阶段验证。脚底中心和踝轴有前后偏移，落地时以鞋底为准。

## 重建及验证

使用 [Blender 4.5.18 LTS 官方便携包](https://download.blender.org/release/Blender4.5/blender-4.5.18-windows-x64.zip)。已比对[官方 SHA-256 清单](https://download.blender.org/release/Blender4.5/blender-4.5.18.sha256)，安装包摘要为 `a30713554b8fe83e92114d7792a75cbc5204333b6edd886852c82195572a6c34`。

在此目录运行以下 PowerShell 命令。`build.py` 会清空当前 Blender 进程的场景并覆盖同目录下的 Relay.blend、Relay.glb、Relay.png 和 joints.json，请在独立后台进程执行。只检查现有交付物时可跳过 build.py。

```powershell
$blender = Join-Path $env:LOCALAPPDATA "Programs/Blender Foundation/blender-4.5.18-windows-x64/blender.exe"
& $blender -b --factory-startup -t 8 --python-exit-code 1 --python .\build.py
& $blender -b --factory-startup --python-exit-code 1 --python .\verify.py
```

`verify.py` 分别打开源文件和导入 GLB，检查名称、父级标记、原点、缩放、旋转、材质名、三角面数、各部件包围盒和地面高度，成功后写入 `verification.json`。预览使用脚本临时创建的 Cycles 摄影棚，灯光、相机和地面不会进入模型文件。
