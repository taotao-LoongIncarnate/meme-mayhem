# 王境泽「真香」 · 静态卡通手办

[正面](preview/Front.png) · [斜侧](preview/ThreeQuarter.png) · [斜背](preview/Back.png) · [近景](preview/Portrait.png)

## 查看

用 Blender 4.5.18 LTS 打开 `Zhenxiang.blend`（本机保留），按 F12 可按正面机位渲染。按小键盘 0 退出相机视图后可绕模型查看。场景的 90 号集合含摄影棚地面、四盏面光和一台相机，可单独隐藏。服装和肤质使用程序纹理，渲染预览与实体视图的观感有所区别。

[Zhenxiang.glb](Zhenxiang.glb) 仅含人物、碗筷和食物，使用自带的 PBR 基础材质，不依赖外部贴图。GLB 未烘焙 Cycles 的程序纹理和摄影棚光照，两种格式均无骨骼、形态键和动画。

造型以[单人手板](../../concepts/王境泽_真香_三维卡通人物设定手板_主姿势与三视图.png)的主姿势为准，五官与衣着同时参考[双人图左侧](../../concepts/王境泽与俞涛_独立并排_三维卡通全身概念图.png)和[造型说明](../../concepts/王境泽与俞涛_独立并排_三维卡通全身概念图.md)。使用曲面和分层网格制作，笑口和脸部转折做了卡通化处理。发束、手指握法、褶皱及青花纹样按视图重构，局部存在叠合。仅供静态观赏，未做实体打印的封闭性处理。

## 数据与复现

在 Blender 中，+Z 朝上，−Y 朝前，鞋底 Z = 0。造型包围盒宽 0.655 米、深 0.532 米、高 1.757 米。尺寸用于场景比例，不是本人实测身高。共 22 个网格、38 种材质、436,286 个三角面。

在本目录用 PowerShell 运行下面两条 Blender 命令。第一条在全新进程中重建并覆盖同目录下的模型与四张图。第二条可独立复验，不需要重建。

```powershell
$blender = Join-Path $env:LOCALAPPDATA "Programs/Blender Foundation/blender-4.5.18-windows-x64/blender.exe"
& $blender -b --factory-startup -t 9 --python-exit-code 1 -P .\sculpt.py -- final
& $blender -b --factory-startup -t 2 --python-exit-code 1 -P .\verify.py
```

[验证结果](verification.json)来自重新打开源场景和清空场景后导入 GLB 的对比，检查网格名称、每个网格的三角面数、包围盒、材质名称、静态属性和鞋底位置。studies 子目录存放造型过程中的小样，以本目录的四张正式图为准。
