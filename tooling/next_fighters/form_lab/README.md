# 回响 · 屈膝时的裤腿支撑与折叠

[打开本地对照页](index.html)　[斜侧 A](evidence/three_quarter-A.png)　[斜侧 B](evidence/three_quarter-B.png)　[斜侧 C](evidence/three_quarter-C.png)　[原始日志](evidence/console.log)

**建议把两段修形和局部法线处理交回原作者，在原拓扑上迁移。暂不直接接入游戏。** 右膝前侧轮廓恢复，深屈膝的裤面自交在所测范围内消失。原动作里手指进入裤腿的现象仍在，需动作组另调手腕轨迹。新建物仅含测试代码、局部差量和观测数据，没有新增角色或改写游戏。

## 快速看图

三组同机位正交灰模。A 为封版原蒙皮，B 只开两个姿态形态键，C 保持 B 求值后所有顶点坐标完全不变，单独重算膝前局部角法线。相机、灰材质、灯光和随机种子固定。三镜头均为 recall。另有全身、后侧和 air 的 A/B。5 采样去噪只供几何对比，透明眼镜也换成了灰色。

| 视角 | A | B | C |
|---|---|---|---|
| 侧面 | ![原始](evidence/profile-A.png) | ![补形](evidence/profile-B.png) | ![法线](evidence/profile-C.png) |
| 斜侧 | ![原始](evidence/three_quarter-A.png) | ![补形](evidence/three_quarter-B.png) | ![法线](evidence/three_quarter-C.png) |
| 正面 | ![原始](evidence/front-A.png) | ![补形](evidence/front-B.png) | ![法线](evidence/front-C.png) |

## 结论及取舍

- **大形。** 深屈膝时膝前支撑不足。以原 GLB 静置膝心上下各 8 毫米、前向超出 85 毫米的固定顶点为观察带。沿每个姿势的膝外角平分方向取投影 P95，静置为 127.25 mm。recall 从 73.90 增至 97.37 mm，补回约 44% 的静置差额。保留压缩感，不追求恢复到静置尺寸。全身观感是局部改善，不是整身比例的更改。
- **穿插。** 右腿前、后修形彼此独立。用同位置合并到微米精度的主布面，观察 2,854 个三角面，过滤共顶点的面。recall 和 slide 原来各有 140 对相交，单开前键仍各有 140 对，两键同时开均为 0。另 13 个样本未发现新自交。第一轮较窄范围的 114 和 113 不可拿来和这里的 140 直接比较。非相邻自交统计不包含其他衣料、饰件或全身碰撞。
- **折痕转向。** recall 有 22 个、slide 有 21 个三角面相对原蒙皮的几何法线转过 90°。这些面均在膝后，全部是原来背向参考法线的折返面。以骨骼旋转传递的静置法线为近似参考，背向的总面数分别由 49、47 降到 0。这个指标独立于渲染角法线，不能替代碰撞检查。[方向记录](evidence/orientation.json)
- **代价。** 在更宽的 5,331 个局部三角面上，recall 相对静置的三角面积比 P95 从 1.535 增至 1.639。此处仍有拉伸，量产前要在有织纹的模型上看滚动与拉丝。局部扭转与其他动作的连续变化没有全测。[数值记录](evidence/metrics.json)
- **阶梯暗边。** 已将旧的分段线性衰减改为单调三次插值。B 正面和斜侧仍出现台阶。C 对膝前 2,316 个角按同一静置位置聚合面积加权几何法线，分裂顶点同位置角法线相对组均值的最大偏差从 6.46° 降到 0.028°。形态键、相机和顶点均未改变，单改法线即可消除主要断层。C 是离线对照。若导出到游戏，须验证形态法线、UV 缝和切线处理；不可把 C 当成原引擎自动具备的效果。[求值记录](evidence/readback.json)
- **附属件。** 以四个最近的原裤面顶点作逆距离平方加权随动参考，recall 两条侧滚边相对位移变化最大 0.36 和 0.63 mm，抽取的工装袋区域连通件最大 1.64 mm。该值为相对运动量，不能视为绝对离缝。仍需看口袋下缘压进裤腿的位置。[附属件记录](evidence/trim_check.json)
- **两处凸点。** 斜侧 A 图左上角为原点。像素 (253,145) 和 (249,175) 首先命中 echo.Skin / fingers.R 的第 20777、20369 号三角形。指尖沿镜头方向领先裤面 5.91 和 3.74 mm。B 中指尖坐标不动，变成裤面领先。recall 右手皮肤与主裤面相交仍有 58 对三角形，原来为 124 对。请动作师检查 recall 右腕绕膝轨迹和掌指朝向，不要再用裤面鼓起掩盖。交点数不能换算为真实穿透深度。[射线记录](evidence/rays.json)

## 技法、来源及许可

从 [Scenario Skills 的固定提交](https://github.com/scenario-labs/skills/tree/09fccd7cce77cf9b3e358ea806e593d8a2ee302f/skills/dcc/blender) 读取。技能头未提供独立语义版本，版本以此提交和 [逐文件 Git blob SHA](src/SOURCES.json) 标识。仓库许可证为 [MIT](src/LICENSE-scenario.txt)，保留 Scenario Inc. 2026 版权及许可声明。它仅说明所用工具源码许可，项目角色的授权不由该许可决定。

1. [雕刻方法](https://github.com/scenario-labs/skills/blob/09fccd7cce77cf9b3e358ea806e593d8a2ee302f/skills/dcc/blender/scenario-blender-sculpting/SKILL.md) 要求先定粗体块与明确转折，再做细节，以多向灰模判断。参考其姿态变化单独存键、静置基底不动的做法。审读了 bx_sculpt.py 的平面限制、OpenVDB 路径及写键逻辑。
2. [重拓扑方法](https://github.com/scenario-labs/skills/blob/09fccd7cce77cf9b3e358ea806e593d8a2ee302f/skills/dcc/blender/scenario-blender-retopology/SKILL.md) 强调变形区布置关节环和支撑环，转折与折线由作者指定。审读了 bx_retopo.py 的关节采样、测地轮廓及套筒。当前裤型已有连续环，采用稀疏形变控制网保住顶点顺序、权重与 UV。未在三角化成品上重做拓扑或运行自动重网格，不对完整重拓扑能力作结论。
3. [执行背景](https://github.com/scenario-labs/skills/blob/09fccd7cce77cf9b3e358ea806e593d8a2ee302f/skills/dcc/blender/scenario-blender-expert/SKILL.md) 和两套 procedures、expert-notes、critique 资料用于核对适用边界。上游文档主要面向 5.2 / 5.2.1。完整脚本涉及 bpy、bmesh、mathutils、NumPy，Clay 体素分支另用 OpenVDB。真实交互笔刷及画面叠加依赖窗口，用后台数据 API 替代。未调用 GUI 笔刷、MCP 或托管接口。
4. **实际执行范围。** 从固定提交摘出并逐行审查了 [joint_stations 和 write_shape_key 两个函数](src/scenario_parts.py)。在 Blender 5.3.1，构建 6dba84d904e6，Python 3.13.13 和 NumPy 2.3.4 下直接执行，分别生成关节采样和写两个键。没有安装完整技能包、插件或第三方服务。其余算法与测试均为本项目的最小适配实现，不宣称完整技能兼容。控制台有 use_nodes 后续版本弃用提示，本版运行成功。

## 给原作者的操作信息

- 输入锁定 art/playable/echo/echo.glb，SHA-256 为 d887dacd58e6b92e5db7802a4678099d12308bb25353e607af1bd0b98ced1a8d。姿势取同目录 live_motion.json 的 15 个采样，记录在 [封版姿势快照](evidence/live_motion.json)。recall 作标定，其他姿势用于交叉检查。slide 与 recall 很近，并非独立人群验证。
- 以已知髋、膝、踝点定位前后支持环，相邻距离约 45.56 mm。用 9 层 × 12 方位的粗控制网规定膝前承力面和边缘过渡。后侧单独沿屈曲轴上下分离，最大设定 26 mm，中心衰减宽度 75 mm。控制点见 [cage.json](evidence/cage.json)，后侧幅度试验见 [ramp-trial.log](evidence/ramp-trial.log)。
- 预期形变先在目标姿势中定义，再逐顶点求蒙皮线性部分的逆来得到绑定空间差量。前键随髋膝踝形成的屈曲角在 52°–124° 间平滑升起，后键在 101°–120° 间生效；伸直时都为 0。读入的 15 个姿势均验证关键归位，Blender 求值与独立线性蒙皮的坐标最大差小于 0.002 mm。271 步测试只扫权重曲线，不能代替连续动作碰撞复测。
- [knee_R.npz](knee_R.npz) 只含原 GLB 索引、对应静置坐标及两套稀疏差量，共 1,794 个受影响顶点。只允许对同一 SHA、同一顶点顺序的新导入副本使用 [apply_key.py](src/apply_key.py) 的 install。键值默认均为 0，姿势驱动示例见 [test.py](src/test.py)。不同拓扑或 v11 请迁移控制网和 [反算方法](src/correct.py)，不能硬套索引。C 的临时求值法线在 test.py 的 shade_control 中，不包含在 NPZ 内。
- 下一轮优先在原作者的连续面上保留膝前转折并统一缝边法线，验证形态键导出后的实际表现。若只需要清除深蹲裤面自交，可先单测膝后键。不要在游戏中每帧运行 Blender 或这里的 CPU 检查器。

## 复现

从主项目根目录用 PowerShell 运行。启动器只在 .runs/next_fighters/form_lab 内新建时间目录，核对 5.3.1 二进制及输入文件，隔离用户配置，经共享队列运行后台 CPU 双线程。不保存 .blend 或新角色。等待已有任务完成再提交，避免重复。

~~~powershell
python -B .runs/next_fighters/tools/run_serial.py --status
python -I -B -X utf8 tooling/next_fighters/form_lab/src/run.py "$((Get-Location).Path)"
~~~

运行完成后，将下面的 $out 设为启动器打印的新目录。三个附加脚本使用普通 Python 和 NumPy，只写该次证据目录。

~~~powershell
python -B tooling/next_fighters/form_lab/src/rays_final.py "$out"
python -B tooling/next_fighters/form_lab/src/direction.py "$out"
python -B tooling/next_fighters/form_lab/src/trim_check.py "$out"
~~~

本次留档目录为 .runs/next_fighters/form_lab/test-20261227-205423-630561。基线和测试图均为离线形体检视，不代表游戏画面、实时性能或完整衣物模拟。
