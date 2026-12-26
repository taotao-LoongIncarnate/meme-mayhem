# 03　卡比·拉梅《有这么复杂吗？》

[主视角](preview/Studio.png) · [神情与双手](preview/Portrait.png) · [正面](preview/Front.png) · [正侧面](preview/Profile.png) · [背面](preview/Back.png)

[独立手板](../../concepts/卡比·拉梅_有这么复杂吗_三维卡通人物设定手板_主姿势与三视图.png) · [第二组交接说明](../../concepts/第二组_卡比与博尔特_静态手板交接.md)

## 查看模型

在 Blender 4.5.18 LTS 中打开 `Khaby.blend`（本机保留）。初始视口为主相机，按小键盘 0 离开相机，按住鼠标中键可旋转查看。实体视图使用简化材质，选择渲染预览或按 F12 查看紫色扎染、肤质与光照。摄影棚的四盏灯、地面和相机单列在 90 号集合。

[Khaby.glb](Khaby.glb) 可独立打开。主体、兜帽、口袋和双袖的扎染基色写入五个网格的 COLOR_0，查看器需支持顶点色。GLB 采用基础 PBR 材质，省略摄影棚、布料微纹理和额外的明暗变化。两种格式都只含静态造型，没有骨架、动作或游戏接入。

## 造型与差异

以手板左侧主姿势确定肩线、头部偏转与掌心方向。后脑、颈线和兜帽依据侧背轮廓补全。双眉做高低差，嘴角收紧，拇指独立外展，其余四指依次错开。主机位水平偏转 10°，略向下看，双手在画面中保持空隙。

相较手板，眉弓与眼下褶皱更清晰，卷发颗粒较粗，抿嘴时的下唇更饱满。手掌色差、指节、衣褶、胸前笔触和鞋面走线经过手办化简化。掌心与手背的颜色分界在斜侧较明显。衣物和指节采用多层相交曲面，适用范围为静态观赏，未做封闭实体或打印适配。

## 回读结果

按 Blender 的 X、Y、Z 排列，包围盒约 0.721 × 0.685 × 1.841 米，脚底 Z = 0。+Z 为上方，−Y 为正前方。尺寸仅表示模型尺度。36 个网格，33 种材质，611,766 个三角面。

[复验报告](verification.json)由脚本分别打开源场景、清空场景后导入 GLB 得出。逐网格比对包围盒、三角面及各材质覆盖面数，并检查静态属性、十指对象、五个网格的顶点色范围和预览图尺寸。主视角双手投影的水平间距约 0.080 米，按手部网格顶点在相机横轴上的投影计算。报告不评判人物相似度。

## 复现

在本目录启动 PowerShell。第一条 Blender 命令仅核验并写入报告。第二条会重建同名模型和五张预览，建议在副本中执行。重建后需要重新核验，原交付摘要仅适用于当前版本。

```powershell
$blender = Join-Path $env:LOCALAPPDATA "Programs/Blender Foundation/blender-4.5.18-windows-x64/blender.exe"
& $blender -b --factory-startup -t 2 --python-exit-code 1 -P .\verify.py
& $blender -b --factory-startup -t 2 --python-exit-code 1 -P .\sculpt.py -- final
```

在 Windows 上，脚本仅调整自身 Blender 进程为低优先级，并限用两个可用逻辑处理器。试渲参数 head、hands、fit、finish、digits 输出到 studies 目录。正式交付以本目录的两份模型与五张 PNG 为准。
