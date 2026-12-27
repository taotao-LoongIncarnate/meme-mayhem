# 誓约　OATH-v1.0.0

[稳定版标记与实测规格](STABLE.md)

成年人快递员。角色、表情、工装、包裹、双手和拳套均为三维几何。参考了原图上半幅与 `P/art/playable/concepts/oath.png`。没有贴上原图或使用外部人物模型。

本目录是主项目相对路径副本。校验清单对应本地副本，原始交付摘要另存于项目 tooling/next_fighters/receipt-oath-v1.json。渲染记录已去除个人路径、排队行与进程号。

**[打开图集](index.html)**　[游戏文件](oath.glb)　[可编辑分件](oath.blend)　[GLB 实测](inspection.json)　[Godot 加载日志](engine.log)

## 接入

仅取 `oath.glb` 接入集成副本的 `res://fighters/oath.glb`。模型按统一 `FighterRig` v1 的静置 A 姿交付，保留挂点，没有烘焙动画。姿势由运行时动作脚本提供。游戏根节点镜像与前向旋转继续交给 Body。请沿用 `P/candidates/f0d3fa29/game` 对应集成树，本工作树没有改写游戏、对局帧、判定或显示设置。

- Blender 米制，脚底 z=0，+Z 向上，−Y 朝前，角色自身左手在 +X。glTF 转换后为 (x, z, −y)。不需要额外预旋转。
- 左护筒跟随 `forearm.L`。每圈截面共用伸缩权重，连接 `hand.L` 和 `glove.L`。沿 `glove.L` 局部 +Y 伸出，`fist_socket.L` 定位拳面。右手由 `hand.R`、`thumb.R` 和 `fingers.R` 控制。背包和腰带分别跟随 `pack_socket` 与 `belt_socket`。
- 上牙跟随 `head`，下牙跟随 `jaw`。下颌与口腔用渐变权重。虹膜和瞳孔、上睑、眉毛分别用 `eye`、`lid`、`brow` 的左右骨，眼白留在头上。头发固定在头骨。模型以露齿为基础表情，支持视线、眨眼、抬眉和开口。没有制作音素口型和五指独立抓握。
- 游戏文件合并为单个蒙皮网格，颜料和短距离遮蔽来自 `COLOR_0`。布纹、皮革粒、皮肤、胡茬、发丝和金属纹理内嵌。搪瓷及高光小件使用顶点色和粗糙度。导入时保留材质的顶点色乘底色及纹理重复，避免全身变白。编辑工程分部位保留网格、材质、顶点组与骨架修改器，纹理已打包。

## 预览与复核

[英雄镜头同姿势](hero.png) · [正面](front.png) · [右侧](side.png) · [背面](back.png) · [静置斜侧](three.png) · [重拳](impact.png) · [重拳斜侧](punch_34.png) · [脸](face.png) · [闭眼张口](expression.png) · [弹簧拳](spring.png) · [半指手套](mitt.png)

英雄镜头使用主项目 `.runs/next_fighters/hero_review/preview-20261227-160027-032174/review.json` 中的誓约 `target_matrices`，本地保存为 `hero_pose.json`。光源和镜头采用本角色独立检查设置，画面中没有叠加特效。

所有图均由 Blender 4.5.18 后台 Cycles CPU 三线程渲染。重拳与表情特写使用同骨架的检查姿势。两组实战图按 Godot 采样的骨骼局部矩阵复摆，采用单人正交镜头。它们可以检查服装与关节，无法用来判断双人实际接触位置、真实游戏光照或帧率。

| 骨骼采样来源，位于 P/.runs/next_fighters/pose_review | 第 282 步 | 第 894 步 |
| --- | --- | --- |
| run-20261227-150655-629317/poses.json | [伸拳](replay-282.png) | [格挡](replay-894.png) |
| run-20261227-152609-100837/poses.json | [伸拳](motion-282.png) | [格挡](motion-894.png) |

首批记录含旧动作的长距离伸拳。动作长度和对手接触位置由动作组处理。第二批记录展示另一版姿势。立姿和极限动作用同一个线性蒙皮，深屈膝时裤脚会堆在靴口，举臂时肩带扣和袖章可能被手臂遮住。未逐帧验证所有招式。未使用本机核显，未做图形性能评测。

## 重建

从主项目根目录将本角色目录完整复制到新的实验目录。仅在实验目录运行。先将环境变量 NEXT_FIGHTERS_PROJECT 设为主项目根目录，BLENDER_BIN 和 GODOT_BIN 设为本机程序路径。检查共享队列后再执行。需要共享的 `rig/fighter_rig.py`、串行队列与本机 Blender。两批复摆原始输入见上表。`inputs/` 保留了封版时的 `fighter_rig.py` 副本和第 282、894 步所需的誓约矩阵，便于共享目录更新后复现。核验脚本需要 Python、NumPy、共享的 `rig_pose.gd` 与本机 Godot 4.8。重建会覆盖本目录同名产物，保留手调工程时请先另存。

```powershell
$P = $env:NEXT_FIGHTERS_PROJECT
$q = "$P/.runs/next_fighters/tools/run_serial.py"
$b = $env:BLENDER_BIN
$env:FIGHTER_RIG = (Resolve-Path './inputs').Path
$env:OATH_TRACE = (Resolve-Path './inputs/run-20261227-150655-629317/poses.json').Path
$env:NEXT_FIGHTERS_WAIT_SEC = "14400"
python "$q" --status
python "$q" -- "$b" -b -t 3 --factory-startup --python-exit-code 1 -P make.py -- export pose detail body face hands
python verify.py
python check_engine.py
```

仅重渲已封版的工程，可用 `python "$q" -- "$b" -b -t 3 --factory-startup --python-exit-code 1 -P render_saved.py`。该入口复查封版骨数、面数和已打包图像，直接打开 `oath.blend`，不覆盖 GLB 或分件工程。

`check_engine.py` 自行调用共享队列，使用主项目 `rig_pose.gd`、临时用户目录、无界面模式、Dummy 音频、单场景线程和 60 帧上限。只生成模型测试场景。没有复制、修改、打包或发布主游戏。

## 制作入口

| 源文件 | 内容 |
| --- | --- |
| make.py | 骨架接入，截面放样、曲线扫掠、网格构造。造型参数单位为毫米，建网时转换成米 |
| portrait.py | 下颌、颧骨、眼睑、牙弓、鼻翼、耳轮、卷须与发束 |
| tailor.py | 胸颈、袖窿、工装、肩肘与裤裆、裤腿和靴筒权重 |
| gear.py | 双手、弹簧、胸袋、袖章、对讲机和货架 |
| tension.py | 在肩、腋下、腰腹、大腿和裤膝局部加线，沿受力方向生成布面压褶 |
| studio.py · finish.py | 六张程序纹理、UV、顶点色、接触遮蔽、材质、绑定与离线摄影 |
| game.py · replay.py | 保存分件工程，合并游戏网格，导出 GLB，设置检查姿势和复摆 |
| verify.py · check_engine.py · probe/check.gd | GLB 结构、蒙皮与 Godot 双朝向测试 |

`review_v3/` 和 `review_v4/` 仅在交付方保存了较早的联调版，仅用于对照或回退。主交付始终在本目录顶层。
## 复核备注

重新打开分件工程后检查到 27 个网格对象，原工程的纹理均已打包。重渲已完成全部 17 个视角。Blender 在关闭进程时报一个约 24 字节的未释放块，串行记录返回 0，见 [渲染日志](render.log)。静置时左手掌侧深褶里近看可见一小段金属色。实战复摆以两批选帧为限。

当前工作树中的回退目录没有打进稳定版压缩包。压缩包内的 `SHA256SUMS.txt` 用于核验主产物与源码。共享启动器和 Godot 姿势接口依赖项目目录，未在压缩包内另起一套队列。

