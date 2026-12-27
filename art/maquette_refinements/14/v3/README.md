# 14 ｜ 克里斯蒂亚诺·罗纳尔多 · 落地庆祝　第三轮

[金色勾边定妆](Ronaldo_Gold.png)　[手板与第三轮](Reference.png)　[第二轮与第三轮](Passes.png)　[原归档与第三轮](Compare.png)

[全身](Ronaldo_Studio.png)　[面部](Ronaldo_Detail.png)　[手掌](Ronaldo_Hand.png)　[正侧背](Ronaldo_Views.png)　[灰模](Ronaldo_Clay.png)

[可编辑 Blender 文件](Ronaldo.blend)　[独立 GLB](Ronaldo.glb)　[技术验证](validation.json)　[高标准验收表](../高标准验收表.md)

本件仅供静态雕塑展示。全程着装，固定单一姿势，无骨骼、动作、形态键、视频、声音或游戏接入。参考[设定图](../../../concepts/克里斯蒂亚诺·罗纳尔多_Siuuu_三维卡通人物设定手板_主姿势与三视图.png)左栏主姿势，辅助三视只用于辨认结构。肌肉、衣褶和重心包含造型推定。

## 看哪一张

- 先看 Passes，左侧为已校验的第二轮，右侧为本轮。Compare 左侧换成原归档。全身图相机、正交范围、灯位、功率、光色、世界、画幅及色彩管理一致。两栏直接排入 960 × 1240 图源，保留原像素。
- Reference 左侧等比取手板主姿势，右侧仍用同一张标准棚拍。设定图与模型的机位、透视和光照不同。
- Gold 单独重布暖色轮廓光、正面柔光与玫瑰色背景。使用同一模型，输出独立展示照。原生文件默认打开标准摄影棚，定妆灯光保存在 plates.py 的 gold 分支，不回写场景。
- 双手轮廓见全身和三视，手掌特写取人物右手。三视只在渲染时临时共享同一网格，两个交付模型各仅一尊。

## 造型自查

| 区域 | 从第二轮到第三轮 | 对照手板仍有的差距 |
|---|---|---|
| 眉眼与嘴 | 头部再上仰约 2°，调整虹膜在眼裂内的位置，收窄唇缘、齿列和口腔。沿用眉骨压眼和连续鼻颧面 | 眼裂较窄，近侧眼上望感稍弱，眉峰较重，发束偏整齐，脸颊至下颌的折面更硬 |
| 胸腹 | 去掉隆起的竖条，保留低反差针织纹。胸下压褶在中间变浅，腋下两侧分别牵向腹部。画面左腰向上提拉，褶尾错开并在下摆压叠 | 远看竖织纹比手板更淡，靠近侧缝的细褶较少 |
| 裤腰与髋 | 腰胯外轮廓沿上衣下缘连续放宽，大腿褶从裆缝向两侧发散 | 前裆与裤脚的层叠仍概括化 |
| 双臂与手 | 前臂肌腹外扩，区分肘窝、桡侧肌群与近腕肌腱，增加暗面层次。保留掌根与大鱼际的连接、错开的指节弯曲与指腹弧度 | 掌纹、指关节和腕部肌腱仍有简化 |
| 膝盖 | 区分髌骨前面、内外侧凹陷、股内侧肌与胫骨上端，使用局部肤色过渡补充阴影 | 髌骨正面的转折偏方，侧面前凸较强，膝盖到小腿的肌理比手板少 |

## 模型测量

以下数值直接读取三套 GLB，单位为模型毫米。口腔取头部局部坐标内壁横向极差。前臂取人物右臂距地 1078.77 毫米、上下约 2 毫米薄层内的横向极差，受手臂方向影响。两者只用于复核模型改动，均不能当作真人测量。网格数与三角面数供交接核对，美术判断依据图像和模型。

| 版本 | 口腔内宽 | 右前臂采样宽度 | 网格 | 三角面 |
|---|---:|---:|---:|---:|
| 原归档 | 54.42 | 100.82 | 39 | 507,660 |
| 第二轮 | 63.39 | 94.98 | 39 | 648,394 |
| 第三轮 | 54.75 | 111.66 | 39 | 594,082 |

## 文件与复验边界

原生场景使用米制，Z 向上、正面朝 −Y。网格、材质和摄影棚可编辑。GLB 为 Y 向上、正面朝 +Z，使用 PBR、顶点色和两张内嵌织物色图，无需外部纹理。程序化皮肤微纹、织物凹凸和摄影棚灯光仅在 Blender 中保留。独立查看器的光照与显示变换会改变外观。

verify.py 比对原归档和第三轮棚拍设置，再检查原生模型，清空场景后独立导入 GLB。逐件检查材质、三角面、位置、边配对、手掌连通性、各手五个远端分支与鞋钉落点。UV 缝按同坐标归并后核对边。接缝与装饰件有分层搭接，未穷举曲面间交叉，未做全身实体合并或打印认证。原创可动角色的变形、实战镜头与性能检查不适用于本件。

## 复现和回退

[原归档](../../../maquettes/ronaldo/README.md)和[第二轮](../README.md)独立保留。需要回退时，直接打开[第二轮原生模型](../Ronaldo.blend)或[第二轮 GLB](../Ronaldo.glb)，[第二轮验证记录](../validation.json)可查。重建前另存本目录副本，脚本会更新所在目录的同名文件。sculpt.py 继承原建模脚本的基础曲面工具、部分衣装和球鞋，自行生成网格，不载入旧模型。排版、比较和量测需要保留上述项目相对目录。

在本目录用 PowerShell 7 运行，将 `$blender` 指向 Blender 4.5.18 LTS。检查共享队列，已有请求时不重投。每步成功后再执行下一步，使用后台 CPU 两线程。layout.ps1 使用 Windows 系统绘图组件，measure.py 需要外部 Python 和 NumPy。

```powershell
$q = (Resolve-Path '../../../../.runs/next_fighters/tools/run_serial.py').Path
python "$q" --status
python "$q" -- "$blender" -b --factory-startup -t 2 --python-exit-code 1 -P ./sculpt.py -- final
python "$q" -- "$blender" -b --factory-startup -t 2 --python-exit-code 1 -P ./plates.py -- gold
python "$q" -- "$blender" -b --factory-startup -t 2 --python-exit-code 1 -P ./plates.py -- detail
python "$q" -- "$blender" -b --factory-startup -t 2 --python-exit-code 1 -P ./plates.py -- views
python "$q" -- "$blender" -b --factory-startup -t 2 --python-exit-code 1 -P ./plates.py -- clay
& ./layout.ps1
python "$q" -- "$blender" -b --factory-startup -t 2 --python-exit-code 1 -P ./verify.py -- check
python -B ./measure.py
```
