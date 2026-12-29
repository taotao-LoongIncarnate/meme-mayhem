# 誓约　1.2 C 扣件局部修订候选

[扣片位置](review/mount.png) · [594](review/pose-594.png) · [1099](review/pose-1099.png) · [1100](review/pose-1100.png) · [几何改动](review/changes.json) · [导出记录](make.txt) · [校验清单](SHA256SUMS.txt)

## 交接

目录为 `art/playable/oath_v12/fitted/micro/`。只提交此处的 1.2 C 供复验。1.2 B 继续留作首轮联调，未覆盖或替换现工程。动作接口仍对应主项目的 `.runs/next_fighters/motion/contact_fix/fighter_motion.gd`，指纹 `38e88d29bcf0f296c27eefbc0344bcbe94683d701c8fc9205388f3a94e9ec22b`。

| 用途 | 文件 | SHA-256 |
|---|---|---|
| 新候选，目标位置 res://fighters/oath.glb | [oath.glb](oath.glb) | `91b0634ce87e86ea3738409ff30dbb46eb1a9161f26e25476adb184fc6e157ad` |
| 同次导出的可编辑工程 | [oath.blend](oath.blend) | `fb0cce1388f5163cd47b08bedc5bd709ebf59f0489ec70828d943b849395adf3` |
| 上一级 B 联调件 | [旧 GLB](../oath.glb) | `c467f9ad91d2ee97e418fae4c465731463497e5d6d9d68e4f71ccc61044771a0` |
| 上一级 B 制作源 | [旧工程](../oath.blend) | `19751e94022a35d8fa7bc0c0e3ab22a7db4e653561170ad763b35be635393b07` |

## 为什么改

B 的 594 重拳原相机恰好被前臂遮住，斜看时能见到小指侧铆钉切入皮肤。1099、1100 两个反击采样中，拇指侧铆钉和皮肤相交的线段有一部分从游戏相机也能看到。[原相机证据](../review/stud-camera.json) · [旧件侧面](../review/rivet-angle.png)。静置和通常握拳没有这两处相交，问题出现在大幅屈腕时。单移一颗钉会漏掉另一侧，故将整块扣片转到偏手背的位置。

[制作脚本](buckle.py) 只对第 18 号分件 Courier mitt 中 2608 至 2727 的三个独立岛绕右腕轴刚性旋转 −120°。皮扣片 24 点，黄铜铆钉各 48 点。保留原掌指、前臂、腕带主体、绑定和其他分件。Blender 4.5.18，CPU 三线程，共享队列 oathbuckle，票 14472，峰值工作集 251 MiB、提交 294 MiB，退出码 0。

## 验证边界

[读取新旧 GLB](validate_delta.py) 确认只动 120 个几何点，对应 228 行带 UV 拆点的属性，预期刚性旋转最大残差 0.000121 毫米以内。其他法线、关节序号和权重、三角形索引、材质、顶点色、UV、6 张嵌入图像相同。[检查结果](inspection.json) 为 45 骨、7 表面、104,474 三角形和 86,238 属性顶点。两颗铆钉各与扣片有 26 对装配相交，扣片与皮腕带有 96 对装配相交，扣件不悬空。

- [28 组腕部检查](review/changes.json) 使用静置和 27 个历史正向姿势。右前臂末段与新扣片、两颗铆钉的严格横穿面片对数均为 0。钉心到前臂表面距离扣去 6 毫米包围半径后，最小余量约 23.98 毫米。原掌根 [9,920 点射线](review/wrist-grid.json) 露肤数为 0。[腕部自交及腕带前缘](review/wrist-current.json) 未见回退。
- [裸指侧壁](review/sidewalls.png) · [拇指截面](review/section-thumb-grip.png) · [手部数据](review/v12/hand.json)。静置与握力 0 至 1 每 0.1 共 12 组主手形未检出严格三角形自交。四指仍按游戏原骨架联动。
- [图版投影](review/cameras.json) 用历史 2feab2cf 的相同相机和动作，读取两份实网计算蒙皮，单线程 CPU 离线绘制。上排放大原战斗视角，下排 594 为斜侧检查，1099 和 1100 为同一相机的 32 像素区域。45 个关节投影最大偏差低于 0.001 像素。左 B，右 C。第 594 步腕内仍有明显尖折，前臂大幅靠拢腕带，局部修订没有改变这处轮廓。未把有限的穿插抽样当作全部动作或美术终验。

根据本轮范围，形成一次新工程及导出件后只核对变化和已知风险。未为 C 另行打开 Blender 全工程，未运行 C 的 Godot 重新导入、游戏画面、帧率或完整动作套件。B 的 [单人引擎记录](../engine.txt) 和 [制作来源](../README.md) 仅作为基线，不能移作 C 的测试结论。独立审查及整合由主创确认。

## 复现

[环境参数](QUEUE.md) · [输入清单](BUILD-INPUTS.sha256)。在同层级的独立空副本内复建，保留上级 B 文件与相对路径，不改已出件的目录。先经项目队列预检，核准后按指示提交一次。脚本发现已有同名工程或 GLB 会停止。几何复核使用 Python、NumPy、Pillow、本机项目 fighter-sculpt-review 的 CPU 投影模块和已保存的 [历史轨迹](inputs/v11-trace.json)。所有实拍图保留原件，不用二维贴片代替网格。

本地复建改按[交接入口](../../../../../tooling/next_fighters/v12_handoff/README.md)执行。作者树的调度脚本和旧对照模型不在本次运行范围。专业参考与许可署名见[上级制作记录](../README.md)。
