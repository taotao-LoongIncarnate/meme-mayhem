# 誓约 · 右膝补形实验交接

**仅供 Blender 离线试形。** [看对照](index.html) · [试件工程](OathD-anglekeys.blend) · [原方法与使用说明](README.md) · [保存前实测](readout.json)

作者为誓约建模人 8e98。本次只收试验副本，游戏仍采用 [1.2D 的正式 GLB](../../../oath_v12/lidfit/oath.glb)（406a4aac），原生工程为 [oath.blend](../../../oath_v12/lidfit/oath.blend)（6c9ec7cd）。试件仅增加右裤管和侧缝的两档修正。保留原始骨架、静息网格、蒙皮与材质。Godot 不会自动还原 Blender 的角度驱动，本件不进入游戏、动画或发行包。

## 怎么看

1. 先看[格挡](D-vs-keys-894.png)与[重拳](D-vs-keys-591.png)的同姿势对照，再看[留出动作](held.png)和[连续五步](rapid.png)。图版来自模型与补形增量的 CPU 几何投影，游戏机位列使用诊断着色。图中没有游戏输出画面。
2. 试用时保留交件，使用试件副本。Blender 4.5.18 LTS 中选择 FighterRig，在姿态模式弯曲角色自身的 shin.R。选择工装网格 11 | Overalls - saddle and legs，勾选或禁用 Knee.R - Gather 与 Knee.R - Compression 可在同一姿势比较。恢复静息姿势后两键为零。无需插件或启用外部脚本。
3. [角度曲线](weights.svg)依靠髋、膝、踝三点距离求实际屈膝角。74° 以下不补，74° 到 95° 平滑聚褶，95° 到 117° 从浅屈过渡到深压。修正量由姿态目标反算回蒙皮前，涉及 1,501 处静息位置。没有按招式或步号触发的逻辑。方法参考见[作者原说明末节](README.md)。

## 测量定义

[原轨迹](sequence.json)和[合成过渡](synthetic.json)分开记录。由右裤面 3,874 个三角形中选取至少一角静息高度低于 675 毫米的 2,832 个，检测它们与整片右裤面的非共面严格相交，排除共有焊接顶点。体积采用同一材料区间的变形截面封口求代数体积绝对值。二维轮廓空隙不能换算成最近三维距离。

作者在 Blender 保存前核对 4 个姿势，每姿势 37 个点，最大坐标偏差 0.02655 毫米。留出样本第 590、592、593、1098 步下段裤面自交分别从 93、76、42、36 对降为 0。12 条姿势记录包含 3 条反向复检，另有 3 个[贴墙投技采样](throw.json)与 11 个合成姿势。第 591 步后外侧仍有短缝和一处极细三角法线疑点。鞋带遮挡在[第 894 步](boot-894.json)由 70.71% 升至 72.66%，[第 591 步](boot-591.json)由 49.80% 升至 56.48%。未穷尽全身相交、极端扭转、完整对局或超过 117° 的实际姿势。

## 独立恢复

- 原字节恢复需保留本目录内容，按 [SHA256SUMS.txt](SHA256SUMS.txt) 和相对路径恢复到空目录。[收据](receipt.json)区分作者已有指纹、收件指纹与本地路径调整。试件及图版在复制时一次计算 SHA-256，作者未提供试件的输出摘要。原生文件限本机保存，勿外发。
- 仅重建 Blender 试件时，按 [BUILD-INPUTS.sha256](BUILD-INPUTS.sha256) 将 [basis-copy.blend](basis-copy.blend)、[build_trial.py](build_trial.py)、[OathD_Knee.json](OathD_Knee.json)、[fixtures.json](fixtures.json) 原字节放入全新空目录。无需研究脚本或临时工作树。原作者建键脚本仅在共享单实例队列内、Blender 4.5.18 LTS 后台 CPU 且关闭自动脚本时执行，输出名必须空闲。按 [README.md](README.md) 的计划方式使用[队列入口](../../../../../.runs/next_fighters/tools/run_serial.py)。重建文件的二进制摘要不保证相同。
- 定量研究另用目录副本，保留 study、study/poses 和根下原脚本与记录。需要 Python、NumPy、Pillow 及生成对照字标用的 Arial Bold。保留主项目相对结构或把当前进程的 OATH_PROJECT 指向项目根，用于定位[公共计算模块](../../../../../tooling/skills/fighter-sculpt-review/scripts/review.py)及正式 GLB。16 个姿势输入与腿部数值研究样本已归档。除共享模块与 GLB 外，无需从作者工作树取件。导出图和靴口脚本会写同名文件，只可在复现副本中执行。
- 作者原始版本标识及路径适配见收据。bridge.py 和 study/base.py 改为从 study 读取计算模块与姿势，freeze.py 对照本地 basis-copy.blend，原有摘要约束保留。README.md 改为本地链接。仓库组只核对文件、文本记录与依赖，未执行试件、渲染或回读工程。

以下为作者研究步骤的副本用法，按项目约定经共享队列串行运行。第一组验证数值，第二组生成局部对照。

~~~text
python -B freeze.py
python -B fixtures.py
python -B holdout.py 588 590 590.1 591 591.1 592 593 894 894.1 1085 1098 1111
python -B verify_curve.py law sequence synthetic throw

python -B compare_keys.py 894 591 588 held rapid
python -B screen_motion.py
python -B boot_check.py 894 591
python -B curve_chart.py
~~~
