# Echo 右掌局部对照

在 art/playable/echo_v13 内执行。共享队列绝对路径为 .runs/next_fighters/tools/run_serial.py。三个输入的绝对路径和 SHA-256 见 INPUTS.txt。只做新目录 trial/ 的内存几何对照。若目录存在，停止。

```powershell
$q='.runs/next_fighters/tools/run_serial.py'
python -B $q --status
python -B $q --plan -- python.exe -B -X utf8 trial.py
# 匹配核准档且不存在旧票时运行一次
python -B $q --require-review -- python.exe -B -X utf8 trial.py
```

只使用标准库和 numpy，BLAS/OMP 各限制单线程。每次处理一个姿势，七个分面逐个投到姿势空间，局部 AABB 每批 16 个三角，原网格与新网格每次只绘制一对 1024×512 灰模图。输出仅为 trial/{palm,angle,side,guard,block,release}.png 和 trial/result.json，无 Blender、Godot、系统调用、动态加载脚本、联网或模型文件写入。

live_motion.json 是 2b866e6d 的 fighter_motion.gd 与 duel.gd 在 Godot 4.8 无头模式隔离取样的 26 个姿势，使用同一 30107a1d 原始模型。取样已结束，不需重跑。

## 上挑袖下诊断

脚本 cuff.py 及 12 项输入见 CUFF_INPUTS.txt，独立于右手试形。固定 30107a1d，独立测试组实录第 234 至 238 步双方朝向的矩阵及第 236 步原始截图。原图仅按数值采样，不写其中的内容。新增结果在 armpit/。若目录存在则会停止。

```powershell
python -B $q --status
python -B $q --plan -- python.exe -B -X utf8 cuff.py
# 核准后一次执行
python -B $q --require-review -- python.exe -B -X utf8 cuff.py
```

按 GLB 每面组的真实索引和权重投影，Godot 世界蒙皮矩阵经网格变换取局部，世界到相机包含抖动。用 45 个关节点核对投影误差。脚本逐帧矩形采样，每次只保留一个 96 × 88 像素的关节区域。仅用标准库、NumPy 和 Pillow，无外部脚本载入、无启动引擎或 DCC、无网络；单线程 CPU。深度排序按三角面在像素中心做透视校正。颜色图和暖光强度图来自模型数据与冻结版的公式。没有法线导数、纹理过滤及最终色调映射，输出不是引擎复刻或新的实战截图。可见面和深度为主证据。

## 后袋独立权重试算

脚本 seat.py 及三项固定输入见 SEAT_INPUTS.txt。读取冻结模型和独立组的 594 格挡与 162 召回矩阵。CPU 单进程，数学库单线程，每个输入仅读一次，不生成候选资产。以原始和一次局部权重场的两组结果渲染静态和上述动作，机位沿用 full_motion 的髋部斜后视角。包围盒每批 16 面，三角到点距离按单点循环。输出 seat/hip.png 与 seat/result.json。仅在上一作业结束且本批通过计划复核时执行一次。

```powershell
python -B $q --status
python -B $q --plan -- python.exe -B -X utf8 seat.py
python -B $q --require-review -- python.exe -B -X utf8 seat.py
```

## 一次性候选

seal.py 与 5 个输入见 SEAL_INPUTS.txt。程序直接包含两处局部计算，不会执行其它脚本。先以 NumPy 计算 26 个冻结版样本及 594/162 的变形。单批 16 个三角，单点测量兜面间隙。先将 28 组新旧检查写到 limits.json。出现新的非相邻裤面交叉对、袋片与裤面新增交叉对或手掌穿越计数上升则提前返回。仅通过时载入项目 4.5.18 版原工程。Blender 不启用外来脚本、不渲染、不联网，操作者仅创建 deliver/echo.blend、deliver/echo.glb 和 deliver/delta.json，保留原版。根目录已存在 limits.json 或 deliver/ 时不重投。

```powershell
$b='blender.exe'
$job=@($b,'-b','-t','2','--factory-startup','--disable-autoexec','--python-exit-code','1','-P','seal.py','--')
python -B $q --status
python -B $q --plan -- @job
python -B $q --require-review -- @job
```

