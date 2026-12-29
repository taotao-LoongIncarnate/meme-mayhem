# 14 V5 本机队列核查｜只读命令说明

主项目根目录执行。原票 7980 的实发命令如下。尚在等待时不要再提交。无替代队列、锁或内存门槛参数。

~~~powershell
python -B .runs/next_fighters/tools/run_serial.py -- 'blender.exe' -b --factory-startup -t 2 --python-exit-code 1 -P 'art/maquette_refinements/14/v5/sculpt.py' -- draft
~~~

- 程序 4.5.18 x64，SHA-256 8959B9801E03F57181DF777B851119C82259820BC765E43754BFFB0468B4254F。两线程、后台、低优先级，CPU Cycles。Python 依赖全部由 Blender 内置，bpy、bmesh、mathutils、BVHTree 与标准库，未启动子进程。
- sculpt.py 初投摘要 33DBB036C5E8388138FE9270A3654C68CAB9FE147C043D4D97AFB6B2E88265AE。在未启动期修订匹配原作者的腕部重心坐标，目前应按 6C37D0DB17B0D62887D32F361195DA062B6B432F84AE41736BD462FF9A6A8442 审。原票仍按 Blender 通用门槛等待。
- 相对当前脚本目录输入 ../v4/Ronaldo.blend，3942E76F92B109AF5011B22AA64E60834925CAB4B52557C9B3E6857FA0D3D91D。按需 library link 的本地 append，仅 04.2、04.3 双臂与甲片，无整件场景导入。
- 仅校验摘要读取 ../v4/Ronaldo.glb，27CA69D089A5B64D9ECF7E4758F093840E708D197A193D3BDD6C420B4311159B。读取 ../v4/validation.json，30BA477BEAC12C6AEF34D666627E1F2F86DDD33DC4436C66F769046DC01D1CDD。
- 草稿输出仅 proof/draft.png。双手逐一更新，试模仅右手五角度 1160 × 464 的一次 CPU 渲染，3 采样。渲染前复制手臂网格并截除每格超界前臂。草稿不导出整件。

## 进一步拆分的独立无渲染几何阶段

~~~powershell
python -B .runs/next_fighters/tools/run_serial.py --require-review -- 'blender.exe' -b --factory-startup -t 2 --disable-autoexec --offline-mode --python-exit-code 1 -P art/maquette_refinements/14/v5/control.py -- cage
~~~

control.py 摘要 7A61C0190647DB60D999195963F47A8F667C0D48FDF2F1660FF3DF0CC1E7F27E。输入仅内置手掌控制点，无外部文件，无 Cycles、无 glTF、无场景读入。左右逐只建立约 2000 个控制四边形，2 级细分后以 BVH 测试无共享点的面片相交、统计腕口边和方向，每只测试完即释放数据。只写 proof/cage.json。此处仅提交审核清单，未和 7980 同时运行。若 7980 已正常结束，无须重复跑此拆分诊断。

正式制作另分单个 .blend 重建、GLB 四图元替换、局部对照、全身摄影、独立导回验证。未请求对正式制作放宽。

## 正式制作分段参数与当前指纹

以下为后续计划，与草稿命令相同的程序、独占锁和开关，变更 -P 脚本和 -- 后模式。全部在项目根。脚本若据试模调整，重新检查摘要。

~~~text
control.py 7A61C0190647DB60D999195963F47A8F667C0D48FDF2F1660FF3DF0CC1E7F27E
evidence.py D613070578E1E26EAAEA81DAE95A2AD45B66AF5546E3140793692A9F5AD12590
plates.py 6380A3324CE8D31BBC1F3C0432D524997428F08F9796F5D0CD2EB62E0AE68088
publish.py 170C926C874546190F08DAD1E421BD8A00BEF1C6FB1210A68A4C60C2F1CD54DD
sculpt.py 6C37D0DB17B0D62887D32F361195DA062B6B432F84AE41736BD462FF9A6A8442
verify.py 6BB63368B681803D41DE198AB5FD58F7E8FE2C5B73A0D389FD1088AE5CD29FAC
~~~

- publish.py 读入同目录 sculpt.py 定义，使用上方固定的 V4B 源及其两个校验文件。model 开一个完整 V4B 场景，仅顺序重建双手和腕部、做相交测试后保存 V5 的 Ronaldo.blend，未调用 Cycles 或 glTF 插件。头部及衣服网格不重复生成。此阶段不导出 GLB。
- export 仅读取 V5 源的两臂与两甲片对象，以及上方 V4B 文件。逐段改写 V4B GLB 指定的 14 条访问器数据，释放阶段中间量。仅输出 Ronaldo.glb。
- 采用低内存 evidence.py 替代 compare 的 Cycles 路径。只读取 ../v4/Ronaldo.glb 和新 Ronaldo.glb（每件限制 18 MB）、固定 e6232657 的项目技能 review.py，内存映射提取两只手臂和甲片，逐只、逐个 432 像素区块，投影 65,000 样本分块，法线 24,000 像素分块，单线程。写 Hand_Right.png、Hand_Left.png。
- plates.py 只读 V5 源。studio 开一份全身棚拍 960×1240，review 单次 608×604 局部及 620×800 灰模，views 1480×918 共享网格实例。各调用独立。
- verify.py 逐个打开 V4B、V5 源和导回 GLB，绝不同时保留两份场景。确认 V4B 报告散列、完整模型、手部接合、导回一致性以及成片校验信息，无渲染。verify 参考上一轮 V4B 实测峰值工作集 423 MiB、提交 466 MiB；本次增加了手部 BVH，实测待补。

~~~powershell
python -B .runs/next_fighters/tools/run_serial.py -- 'blender.exe' -b --factory-startup -t 2 --python-exit-code 1 -P 'art/maquette_refinements/14/v5/publish.py' -- model
python -B .runs/next_fighters/tools/run_serial.py -- 'blender.exe' -b --factory-startup -t 2 --python-exit-code 1 -P 'art/maquette_refinements/14/v5/publish.py' -- export
python -B .runs/next_fighters/tools/run_serial.py -- python -B art/maquette_refinements/14/v5/evidence.py
python -B .runs/next_fighters/tools/run_serial.py -- 'blender.exe' -b --factory-startup -t 2 --python-exit-code 1 -P 'art/maquette_refinements/14/v5/plates.py' -- studio
python -B .runs/next_fighters/tools/run_serial.py -- 'blender.exe' -b --factory-startup -t 2 --python-exit-code 1 -P 'art/maquette_refinements/14/v5/plates.py' -- review
python -B .runs/next_fighters/tools/run_serial.py -- 'blender.exe' -b --factory-startup -t 2 --python-exit-code 1 -P 'art/maquette_refinements/14/v5/plates.py' -- views
python -B .runs/next_fighters/tools/run_serial.py -- 'blender.exe' -b --factory-startup -t 2 --python-exit-code 1 -P 'art/maquette_refinements/14/v5/verify.py' -- check
~~~

正式复验前需先在本目录调用 layout.ps1 同光拼版。正式阶段尚未提交，按需依次核查。


独立 cage14 已跑完，工作集峰值 195 MiB，提交峰值 198 MiB，无碰撞。按当时实际审核命令运行。7980 保留至自然执行或超时，未重投。

