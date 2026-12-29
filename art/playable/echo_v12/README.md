# 回响 · Echo 1.2 手部修订

**交给联调和独立复核的是 [bearing/echo.glb](bearing/echo.glb) 与 [bearing/echo.blend](bearing/echo.blend)**。本目录根部的同名文件是之前已联调的 5f8bc2be，保留作本轮回退。相邻 echo_v11 与 echo 均只读。尚未在主项目替换文件。

| 交接对象 | SHA-256 |
|---|---|
| 最终掌垫版 GLB | 30107a1dceec06b351b154f33a8961fd4ff4e7f05cef71f4268d426d72042b0d |
| 对应 Blender 工程 | 05d7ba724dd41881712a97309bbd2c02ed3ee314c8e38a9ef175e1493e4034ed |
| 修正前 1.2 GLB | 5f8bc2be27d729ac8feb7638e0261d611650de13c774d0c7b814125632902ab7 |
| 修正前 1.2 工程 | ea1f9d6ff3a17861bb638abaa30f7e1b20357b5afd622b55f5eefe1f671bb4a4 |
| 封存 1.1 GLB | 103a78bbd58aacb0fab29b93772a35de122f763ab731f6b7762c63c8d706c8b5 |
| 封存 1.1 工程 | 9f34565cfd8005912e45ea627f18de648f6c23fc6f0aeac72c4df557e98201d7 |
| 本次验证所用 fighter_motion.gd | 38e88d29bcf0f296c27eefbc0344bcbe94683d701c8fc9205388f3a94e9ec22b |

## 手型与握持

- [palm.py](palm.py) 重建腕截面、大小鱼际、掌弓和拇指开口，四指以错位蹼谷过渡到独立指根。十指有各自中轴、关节截面、指腹和覆在甲床上的指甲。1.1 的分件式手掌、十根独立管形手指和细管折痕已从 kit.py 移除。手指沿用原骨架的共用指组，不能单指驱动。
- [局部掌心](local_hand/front.png) · [掌背](local_hand/rear.png) · [指缝侧壁](local_hand/web.png) · [握板](local_hand/grasp.png) · [对捏](local_hand/thumb.png) · [侧视](local_hand/curl.png)。这些是用同套参数生成的静置 OBJ 的单线程深度预览。只保留板壳，未加正式模型的其余部件。phase_1/ 是掌弓、指根和拇指调整前的过程版。
- 整人 122,000 个三角形、72,560 个 GLB 顶点、1 个蒙皮网格、7 个表面、45 骨、1 张织物纹理，5,492,160 字节。相对 1.1 增加 2,662 个三角形。双手皮肤分别只有一个连通部件，无开边或三面共边。右手 2,343 点，左手 2,599 点，指甲为独立表面。右手腕轴 122.31、147.27、164.71 mm 处均有四个独立闭合长指截面，最小投影间隙分别为 4.64、10.18、13.19 mm。握板面 U 为 −12.27、−22.43 mm 处亦各有四个独立截面，最小投影间隙分别为 4.96、7.66 mm。[截面原始记录](branches.json)
- [平板近距截面](proof/pad_detail.png) · [三处支点](proof/plate_sections.png) · [食指与小指](proof/plate_edges.png)。静置取自 1.1 和 5f8bc2be 两件 GLB。30107a1d 保留定位、全部点坐标及三个承力指腹权重，故静置数据同样适用。分组检查外壳、背屏及装饰。表内面积指间距 ≤ 0.25 mm 的投影面积，不能等同真实压力或受力面积。

| 指腹 | 1.1 最小间距 mm | 1.2 最小间距 mm | 1.2 近接投影 mm² |
|---|---:|---:|---:|
| 食指 | 1.8127 | 0.38 | 0 |
| 中指 | 1.4749 | 0.001 | 189.05 |
| 无名指 | 1.8565 | 0.001 | 178.15 |
| 小指 | 2.7638 | 0.93 | 0 |
| 拇指 | −0.1196 | 0.001 | 318.87 |

## 掌垫最终修正与边界

[问题定位](WRIST.md) 和 [示意图](proof/wrist.png) 对应修正前 5f8bc2be。在 release、ninth、seal 与旧帧 894，拇指根下方的掌垫穿入板背，三个主指腹仍保持近贴。扩大试算涉及 78 点，未写回。[bearing.py](bearing.py) 的最终方案只改原 49 个掌垫样本中的 27 个顶点，将局部手骨权重按衰减系数转给 prop_socket.L。板、指尖、腕部、袖口、其他衣物、腿、脸、眼镜、发束、挂点、材质与判定均未随该步骤修改。GLB 只改了 168 字节，前后文件等长。

[实际权重与 120 条矩阵](bearing/weights.json) · [导出日志](bearing.txt) · [Godot 4.8 无头导入](bearing/headless.txt)。左手与板壳、背屏、装饰在全部 120 个非静置键中未检出三角相交。包含多个来源的别名及重复姿势，未覆盖帧间插值。seal 最差净距约 0.834 mm，另三帧约 1.195 mm。原模型左右手的静置自交均为 0。原动作中腕根的动态自交仍存在。掌垫修正没有让任一采样的手部自交数增加。右手未改。手腕极端扭转由动作组负责，新动作首轮离线结果不计入本报告。

两件 1.2 的 Godot 26 组采样输出 SHA-256 均为 9d0c91c7d1d0372a1f0afd90394a3be52175da48f90a789c05c8c0cbd34cb6fe。4.5.18 导出时的活动顶点色警告已保留，Godot 复核显示 7 个表面都启用顶点色、Canvas 保留纹理、Citrine 保留透明设置。后台无头导入没有验证实际游戏灯光、帧率与画面。

## 复建与原件

见 [BUILD.md](BUILD.md)、[QUEUE.md](QUEUE.md) 与 [成品指纹](bearing/ASSETS.txt)。原件及图版仅用作观察，不导入游戏，不运行外部脚本。静态参考来自主项目 .runs/next_fighters/pro_reference/ 与 art/playable/review/pro_reference/。

- [Snow Rig](https://studio.blender.org/characters/snow/v5/) (CC) Blender Foundation | studio.blender.org，[Rain Rig](https://studio.blender.org/characters/rain/v4/) (CC) Blender Foundation | studio.blender.org，均为 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。参考掌骨拱形、指节轮廓、蹼谷连接。
- [Ellie — Sprite Fright](https://studio.blender.org/characters/ellie/v1/), Blender Studio, © Blender Foundation, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (unmodified)。参考简化五指。
- [Auguste Rodin, Large Clenched Hand](https://zenodo.org/records/21567671)，Fitzwilliam Museum，CC BY 4.0。参考屈曲与掌弓。[Studio of Hiram Powers, Life Cast of Left Forearm and Hand](https://zenodo.org/records/21528782)，Smithsonian American Art Museum，1968.155.136，CC0。只观察完整部分的腕掌和虎口。


## 仓库与正式图版

请按 [HANDOFF.md](HANDOFF.md) 取件。正式静置与动作图版见 [掌背与掌心](bearing/palm.png)、[虎口与蹼谷](bearing/web.png)、[握板](bearing/grip.png)、[右手](bearing/right.png)、[左手](bearing/left.png)。图中采用 38e88d29 和留存旧帧 894，未使用开发中的腕扭修正。
