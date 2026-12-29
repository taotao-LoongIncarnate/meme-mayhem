# 屋顶交锋 · Impact v12D

**2b866e6d 配套美术封面，主创已看高清预览并批准采用。** 红拳和双手姿势向[原创参考上半幅](../concepts/reference.png)靠拢。Blender 4.5.18 LTS、Cycles CPU 离线摆姿，保留[第一张 Rooftop-v12D](../rooftop_v12/README.md)。

[1600 × 800 JPEG 预览](Impact-v12D-1600.jpg) · [2560 × 1280 RGB16 原画](Impact-v12D.png) · [可编辑工程](Impact-v12D.blend) · [交接与恢复](HANDOFF.md)

## 同一对模型，三个不同用途

| 用途 | 版本与边界 |
| --- | --- |
| 本张屋顶静帧 | 沿用两份正式游戏模型，在 Rooftop 工程上回放获批试片的骨姿，调整护盾与撞击特效。画面专用于封面，没有实战步号。 |
| [真实远距格挡视口 · 第 157 步](../../../candidates/2b866e6d/evidence/guard.png) | [采集记录](../../../candidates/2b866e6d/evidence/frames/capture-index.json)来自 Godot 4.8、Linux、llvmpipe 软件渲染。保留原版格挡姿势，无法据此推导 Windows 硬件帧率。 |
| [第 157 步转腕建议](guard157/README.md) | [双向矩阵试算](guard157/guard157.json)的 −90° 方案，拳背采样占比 93.64%／95.54%，盾沿投影重叠约 3.6 像素。独立研究，未应用到本图或 2b866e6d 动作。 |

## 制作与来源

- 《全明星大乱斗》主创涛涛选定参考与试片，确认本次高清预览。双人屋顶封面组负责姿势、布光、场景、分区拍摄和拼接。仓库组负责本机接收。
- 8e98 负责誓约上睑版 406a4aac。[模型原件](../oath_v12/lidfit/oath.glb) · [2b 游戏模型](../../../candidates/2b866e6d/game/fighters/oath.glb)
- 6a40 负责回响掌垫版 30107a1d。[模型原件](../echo_v12/bearing/echo.glb) · [2b 游戏模型](../../../candidates/2b866e6d/game/fighters/echo.glb)
- [接收记录](inputs.json) · [三件成品 SHA-256](SHA256SUMS.txt) · [本目录文件清单](handoff.sha256)。专业原件仅留本机美术目录，未接入游戏或修改展示页面。
