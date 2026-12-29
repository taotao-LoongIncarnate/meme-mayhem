> 作者当时的制作记录。仅在独立副本按交接入口复建。变量 FIGHTER_PROJECT_ROOT 指向项目根，BLENDER_45 指向原版 4.5.18 可执行文件。历史试验、调度脚本和 1.1 原件不随本批分发。

# Echo v12 分拆队列审查

原票 PID 23784 等待期间不重复提交。请环境组仅审核，不代跑。第一步为局部实网，单进程 CPython 标准库，逐手拟合约 3000 点、512² 浮点深度缓存和 RGB 帧各一份，先写 OBJ 再逐张光栅。只读 QUEUE_INPUTS.txt 前六项，含主项目共享骨架。没有模型文件输入、第三方依赖、子进程、网络或 Blender。预估进程峰值小于 100 MiB，尚未实测。本地 local_hand/ 仅供中间审看，包含掌、指甲与平板四层壳，正式结果以整人 Blender 导出和实际蒙皮验证为准。

```powershell
Set-Location -LiteralPath (Join-Path $env:FIGHTER_PROJECT_ROOT 'art/playable/echo_v12')
$n=(Join-Path $env:FIGHTER_PROJECT_ROOT ".runs/next_fighters")
$q="$n/tools/run_serial.py"
$b=$env:BLENDER_45
python "$q" --plan -- python.exe -B -X utf8 hand_stage.py
python "$q" --plan -- "$b" -b -t 2 --factory-startup --offline-mode --disable-autoexec --python-exit-code 1 -P echo.py -- asset
python "$q" --plan -- "$b" -b -t 2 --factory-startup --offline-mode --disable-autoexec --python-exit-code 1 -P review.py -- detail C open
python "$q" --plan -- "$b" -b -t 2 --factory-startup --offline-mode --disable-autoexec --python-exit-code 1 -P hand_audit.py --
```

原始组合任务 echo.py -- asset handcheck 会同一次进程完成整人导出、重新读盘、三张近景和审查。分拆时 asset 只加载主项目 rig/fighter_rig.py 与本角色建模模块，使用程序化纹理，仅导出 .blend 和 .glb。review.py 只导入导出的本地单 GLB，单镜头 680×680，6 样本。hand_audit.py 不开场景，使用 Blender 所带 mathutils 的 BVHTree、NumPy 和本地 audit.py 与 sections.py，从只读 v11 及本目录 GLB 分次提取 Skin，测量左右手和板壳、装饰。需首个整人导出完成后补新 GLB 指纹。各阶段只在确认前一票已退出无子作业后按队列规定单投，未核准不得降档。

## ce0942 整件已生成

实测直接峰值 370 MiB。成品及模型输入摘要见 ASSETS.txt 与 QUEUE_INPUTS.txt，仅读回 echo_v12/echo.glb、echo.blend 和冻结 echo_v11/echo.glb。以下为独立复核命令，工作目录和变量仍同上，命令按需单项投递。

```powershell
$opts=@('-b','-t','2','--factory-startup','--offline-mode','--disable-autoexec','--python-exit-code','1','-P')
python -B $q --plan -- "$b" @opts batch.py -- hold
python -B $q --plan -- "$b" @opts batch.py -- final
python -B $q --plan -- "$b" @opts batch.py -- check
python -B $q --plan -- "$b" @opts batch.py -- anatomy
python -B $q --plan -- "$b" @opts batch.py -- palm
python -B $q --plan -- "$b" @opts batch.py -- opposition
python -B $q --plan -- "$b" @opts batch.py -- extreme
python -B $q --plan -- "$b" @opts batch.py -- scale
python -B $q --plan -- "$b" @opts batch.py -- contact
python -B $q --plan -- "$b" @opts batch.py -- hands
```

首要为 hold 实际皮肤 BVH、平板分组、板和指缝截面，以及非手材质逐项比对。hold 不加载场景，不渲染，分别执行 hand_audit.py 和 branches.py。final 打开一次源文件并完成 verify.py，check 复算 94 条关键姿势、主裤片和发束。其余是多角度重读同一成品，每次清空场景，单张最大 780×780，scale 裁边 616×618。若余量紧，可拆为 review.py -- palm C palmar 等单镜头，列表见 batch.py。

## 腕根与不变部位复查

```powershell
python -B $q --plan -- "$b" @opts wrist_probe.py --
```

wrist_probe.py 以与已运行 hold 相同的输入审查 120 条非静置蒙皮矩阵，按静置腕骨轴系定位非相邻自交对和板件碰撞。另将 Canvas 和 Satin 去手指甲后的每个有向面转为按属性循环移位的标准序列，分开对比形状和属性，排除仅顶点或面顺序变化。仅写 wrist_report.json，不加载场景。

## 已存基准图

V11_PHOTOS.txt 是从同级冻结 1.1 原文件按像素原样复制的 12 张基准图，文件名的 C 改记 A。为避免重复渲染，优先单独补 C 对照。anatomy、palm、opposition、extreme 仍须按 batch.py 对 A 与 C 同时取新的局部机位。以下仅提交此前没有的镜头。

```powershell
python -B $q --plan -- "$b" @opts review.py -- stage C idle guard turn
python -B $q --plan -- "$b" @opts review.py -- detail C open grip reverse
python -B $q --plan -- "$b" @opts review.py -- fabric C front-roof
python -B $q --plan -- "$b" @opts review.py -- seam C 282 894
python -B $q --plan -- "$b" @opts review.py -- clayAll C front side back
python -B $q --plan -- "$b" @opts review.py -- palm C wrist-idle wrist-light strike-release brace-seal carry-ninth
```


## 左掌垫只读全网试算

```powershell
python -B $q --plan -- "$b" @opts pad_probe.py --
```

入口与 wrist_probe.py 的最新摘要见 WRIST_INPUTS.txt。输入完全沿用 echowrist 的白名单，不新增模型，不保存工程。单侧 2599 顶点，逐条套用同一批矩阵，最后只写 pad_probe.json。模型作者仅负责板边这一小块权重，过扭由动作组另行处理。

## 低内存手腕视图

```powershell
python -B $q --plan -- python.exe -B -X utf8 hands_raster.py
```

hands_raster.py 的指纹见 RASTER_INPUT.txt。只读 echo_v11 和 echo_v12 两件原 GLB、branches.py 开头的共享坐标函数、audit.py 头部的二进制读取函数、主项目 rig/fighter_rig.py、live_motion.json 与 contact.json。单进程 CPU，逐件逐镜逐三角渲染原手部区域，输出 wrist_views 下三十张 512×512 PNG，使用顶点色和实际蒙皮法线，不渲衣料纹理和阴影。限手腕诊断，并为 15 个新机位提供 1.1 与 1.2 成对实网图。预计低于 160 MiB，未实测。

## 49 点以内的局部修正版 · 单次导出

```powershell
python -B $q --plan -- "$b" @opts bearing.py --
```

BEARING_INPUTS.txt 列出入口及新增输入，另沿用上次 echopad 的审核输入。只读既有 v12 的 .blend、GLB，严限 heel_math.json 留存的 49 个掌垫样本之内，复算 120 条矩阵，断言不增加自交、板壳背屏装饰碰撞为 0。仅限左手 hand.L 与 prop_socket.L 两个权重，原始 GLB 的两项 Skin 顶点数组按实际索引更新，其余字节不变，源工程按相同顶点位置落实同一改动。不渲染、不开第二进程。只允许一次生成全新的 bearing/echo.blend、bearing/echo.glb、bearing/weights.json，目录已存在则拒绝覆盖。预计峰值约 360 MiB，未实测。


## 只针对 30107a1d 正式修正件

```powershell
python -B $q --plan -- "$b" @opts bearing_check.py --
python -B $q --plan -- python.exe -B -X utf8 bearing_views.py
```

BEARING_REVIEW.txt 中有这两项的确切输入。第一项后台双线程只读，先后打开 5f8bc2be 与 30107a1d 两个对应源工程，对比所有初始位置、面、全部权重、层级、材质和 GLB 168 个差异字节的位置，只写 bearing/source_check.json。第二项只将先前 echoraster 的候选输入从 5f8bc2be 改为 30107a1d，保留 1.1 作对照，严格校验两份 SHA，输出 bearing/wrist_views。旧 echoraster 未投稿，无需运行。
