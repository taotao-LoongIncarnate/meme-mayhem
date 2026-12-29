# 返修工作台 · 冻结件 30107a1d

工作目录为 art/playable/echo_v13/repair。仅离线验证和 Blender 增量，无正式游戏输出，不改动旧成果。共享队列沿用原互斥规则，已有产物不得重投。

```powershell
$q='.runs/next_fighters/tools/run_serial.py'
python -B $q --status
python -B $q --plan -- python.exe -B -X utf8 fit.py
# 已核准、无本人的其它票后启动
python -B $q --require-review -- python.exe -B -X utf8 fit.py
```

fit.py 仅用标准库和 NumPy，不启动引擎和子程序，不联网。读取 FIT_INPUTS.txt 内的两个输入各一次，不执行外部脚本，数学线程上限一。一次仅保留一个姿态和一组权重方案的 CPU 网格。每批 16 个三角做包围盒剔除，在局部区域比较静息、倒地、扫腿、594 和 162 的面交叉及受力指标，写 fit.json。候选只选一个，不按姿势改变几何。

poses.json 由 prepare.py 从现有输入提取，来源见 origins.sha256。保留原 26 个姿势、594 与 162 两个原复现输入及 10 个其它位姿。新位姿不参与材料参数选择。之前的 limits.json 原数值也包含在内，便于同口径比对。

## 28 组姿势与静态审查

```powershell
python -B $q --plan -- python.exe -B -X utf8 audit.py
python -B $q --require-review -- python.exe -B -X utf8 audit.py
```

AUDIT_INPUTS.txt 为两个原始输入及审查脚本指纹。单进程 CPU，数学库单线程，原 GLB 与矩阵组只读一次，无重型库、无外部脚本或子进程，不输出模型。audit.json 只创建一次。相对于 fit.py，改进后固定保留距分界线 36 毫米内的侧缝，过渡到 62 毫米。原件重新计算与旧 28 个姿势原始记录逐帧一致才继续。新指标额外包含完整袋片、围边沿实际纵深线段是否交叠和原新影响区域并集，不更改原面号或放宽穿插限制。另加静置。

## 双侧修正的同口径审查

```powershell
python -B $q --plan -- python.exe -B -X utf8 paired.py
python -B $q --require-review -- python.exe -B -X utf8 paired.py
```

与上一步相同的两个输入，详见 PAIRED_INPUTS.txt。左右后袋高点对称压入，外髋 x 绝对值 221 至 242 毫米渐退至原权重。即使局部顶点恢复原权重，仍将 audit.py 原验区整个并入评测集，另外保留原 28 组旧指标的逐帧断言。产物为 paired.json，不修改 audit.json。

## 左外髋折返处

```powershell
python -B $q --plan -- python.exe -B -X utf8 wing.py
python -B $q --require-review -- python.exe -B -X utf8 wing.py
```

输入见 WING_INPUTS.txt，只读一次。仅测试左侧髋部高位弧形过渡的宽度和权重系数。原件与固定的 5×3 网格分别查腾空、扫腿和收掌局部，每次只有一组权重和一个姿势在内存中。未修改右袋修正或十个保留输入。写 wing.json，无正式资产。

## 合并验证和图版

```powershell
python -B $q --plan -- python.exe -B -X utf8 proof.py
python -B $q --require-review -- python.exe -B -X utf8 proof.py
```

输入为 PROOF_INPUTS.txt 所列的 30107a1d 与原有 poses.json。单线程数学库，原件和姿势各读一次。先算基线 28 组和静息，保存 regular.json；有新增交叉面或围边脱离时提前返回。十组预留样本单独写 independent.json，同一标准通过后才写 delta.json 和 front.png、back.png 两张 1024×2048 图。图版逐格 512×512 计算，只保留两个拼版缓冲，非渲染引擎。采用固定前后裁片参数，无按帧切换，无游戏包或 GLB 写入。

左外髋的加权过渡采用 wing.py 的 42、0.62，低于 878 毫米时渐变到连续弧线，以降低袋底下方的边长峰值。完整后袋包括 Canvas 的 25634…25729 与 38084…38179，另查每侧 28 条围边深度方向的实际连接线段。腹侧和侧面的旧缝交界仍置于上轮核查范围内。

## 裤内侧张力复核

```powershell
python -B $q --plan -- python.exe -B -X utf8 relax.py
python -B $q --require-review -- python.exe -B -X utf8 relax.py
```

输入见 RELAX_INPUTS.txt。使用 proof.py 同一静息形与右手，改动仅限低于 813 毫米的权重过渡。对 12 种下缘退让参数，逐组以 28 组常规姿势和静态的最坏边长增加值比较。只选一个适用于所有动作的固定过渡。评测范围始终保留 proof.py 的区域，即使某些点权重已恢复。单进程 CPU，数学单线程，边长试算只取同一组局部三角，余下步骤与 proof.py 相同。输出均在新建的 relief/ 中，先写 stretch.json 和 regular.json，通过才写 independent.json；两个集合无新增接触后才写 delta.json、front.png 和 back.png。十个预留姿势供独立回归，不参与参数筛选。
