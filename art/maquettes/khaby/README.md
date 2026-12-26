# 03 卡比·拉梅《有这么复杂吗？》掌色精修

[主视角](preview/Studio.png) · [神情与双手](preview/Portrait.png) · [正面](preview/Front.png) · [正侧](preview/Profile.png) · [背面](preview/Back.png)

[定稿手板](../../concepts/卡比·拉梅_有这么复杂吗_三维卡通人物设定手板_主姿势与三视图.png) · [第二组交接](../../concepts/第二组_卡比与博尔特_静态手板交接.md) · [独立 GLB](Khaby.glb) · [原始验收报告](verification.json)

主创统筹对照旧版与精修图后内部通过。仅供静态展示，未经用户确认，未接入游戏。

本次通过 12 个手部网格的浮点顶点色细化腕部、手掌及手指色彩过渡。校验 19,628 个掌色位置，原始 GLB 的掌色与原生工程逐点比对误差为零。Blender 导入时会转为 8 位 sRGB。GLB 需支持 COLOR_0 与基础 PBR。36 个网格、33 种材质、611,766 个三角面，顶点位置和轮廓未改变。GLB 省略摄影棚和布料微纹理，局部仍有分层嵌合，未验证打印或承重。

## 文件与复验

- 根目录五张 PNG 与 `preview/` 对应图片字节一致。Git 保存预览，按同名复制即可恢复原图。`Khaby.blend` 单独本地保留。
- [原始报告](verification.json)按精修组整套工作副本生成，保持交接原文。报告中 README.md 指精修组原说明。该原说明、compare.py 与六张局部对照图仍在项目的 `.runs/art-refine-03/khaby/`，没有混入正式目录。当前说明和正式交付以[雕塑回执](../../../design/角色交接记录/03/静态雕塑组.json)的摘要为准。
- 在具备原生工程的独立副本中，可用 Blender 4.5.18 LTS 运行 `blender -b --factory-startup -t 2 --python-exit-code 1 -P ./verify.py -- --models-only` 仅核对模型。需要对比原版时把原版工程和 GLB 放在该副本同级的 `../source/`。完整重拍与复验须复制精修组工作副本，使用其中的原说明、局部对照脚本与图片。不要直接在交付目录运行重建。
- [雕塑脚本](sculpt.py) · [复验脚本](verify.py) · [本机原件及回退说明](../../../docs/静态美术归档-03-09-69.md)
