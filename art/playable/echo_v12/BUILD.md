> 作者当时的制作记录。仅在独立副本按交接入口复建。变量 FIGHTER_PROJECT_ROOT 指向项目根，BLENDER_45 指向原版 4.5.18 可执行文件。历史试验、调度脚本和 1.1 原件不随本批分发。

# 回响 1.2 的制作与复核

本版本的工作目录为 `art/playable/echo_v12`。相邻 `echo_v11` 和 `echo` 只读。所有建模和渲染都走主项目 run_serial.py，后台 CPU、隔离、单票。已发行文件勿就地重建。以下为重建到干净副本的普通档命令。受审阶段另见主项目 tools/手模队列.md，只有 --plan 返回对应 approved_stage 时才可把 --plan 改成 --require-review。每次先检查旧票、子作业和已有输出。

~~~powershell
$n=(Join-Path $env:FIGHTER_PROJECT_ROOT ".runs/next_fighters")
$q="$n/tools/run_serial.py"
$b=$env:BLENDER_45
$opts=@('-b','-t','2','--factory-startup','--offline-mode','--disable-autoexec','--python-exit-code','1','-P')
python -B $q --status
python -B $q -- "$b" @opts echo.py -- asset
pwsh -NoProfile -File inspect.ps1
python -B $q -- "$b" @opts batch.py -- final
python -B $q -- "$b" @opts batch.py -- hold
python -B $q -- "$b" @opts batch.py -- check
pwsh -NoProfile -File cuts.ps1
~~~

- `echo.py` 加载同级 portrait.py、cut.py、hair.py、tailor.py、kit.py、palm.py、stance.py 和 studio.py，单位为毫米，保存时为米。绑定和锚点唯一来源为主项目 rig/fighter_rig.py。姿势无形态键和运行时补丁。头发、夹克、裤片、鞋、身体、板壳和纹理沿用 1.1。仅撤下 kit.py 的旧手掌、独立手指、指甲和表面折痕细管，改由 palm.py 重建。
- `profile_unit.py` 对手写局部截面检查雅可比方向和四边形夹角。它只用建模参数和共享骨架计算，没有模型输入，不能替代成品检测。`hand_stage.py` 在低内存阶段用相同的 palm.py 控制点写两份 OBJ，单线程软件深度缓存生成局部视图。手持侧保留四片板壳，省略电子元件。OBJ 为未绑定的中间实网，不能装入游戏。局部阶段的命令为 `python -B $q -- python.exe -B -X utf8 hand_stage.py`。phase_1/ 保存第一轮 palm.py、手网、预览和中断记录。
- `inspect.ps1` 用 Godot 4.8 --headless 加载 GLB，用户目录重定向到本目录 .lab，使用主项目 motion/contact_fix/fighter_motion.gd 和 ead5 工作树 next_fighters/game/combat/duel.gd。采样 26 组姿势，含表情压力和换边。另由动作组的 94 个矩阵键检查滑盘及召回，含普通、强化和两个别名。282 和 894 来自之前的留存姿势。不同来源存在重复，不合并宣称为独立动画样本。
- `verify.py` 重新打开 .blend，检查骨位、骨名、层级、权重、网格及打包纹理。audit.py 从各自 GLB 解码蒙皮和逆绑定矩阵。`hand_audit.py` 针对 Skin 的全部三顶点均在静置 |X| > 0.50 m 部分提取双手。分别统计未焊接的导出索引连通数、开边、三面共边和非相邻三角相交。相邻定义为共享至少一个索引。故意交叠的旧版独立皮肤件同样计入。BVH 检测无法判定所有近共面接触。
- 左手先按每一帧蒙皮，再乘平板挂点的反变换，回到静置握板坐标。U、A、N 分别沿手骨局部 X、Y、Z。按装饰、外壳、背屏分别做实体三角形相交。中间平面区 U 从 −90 到 5.5，A 从 37 到 156，拇指额外取 U < −42，单位毫米。Z 方向按平板中心 N ± 11 求净间距。表内面积为净间距不超过 0.25 mm 的三角形在 U-A 平面的裁切投影之和，浮点数值区间没有物理压力含义。cuts.ps1 直接按真实三角平面交线绘图。图头的最小值、近接面积是整指数据，不限定单一切面。
- `branches.py` 在独立指节处逐条做闭合截面。每个切边的两端顶点索引构成节点，切过同一片三角面则连边。投影间距是沿指定单轴的间隔。另按材质分别检查更换手及指甲之外的属性与面索引。`contacts.py` 复用动作组 geometry.py 双向相交测试，`knees.py` 用 form_lab 主片提取口径重新获取当前索引，`fiber.py` 检查发束的朝向与投影面积。
- 每一组取证分别用 `python -B $q -- "$b" @opts batch.py -- 组名`。可选组 anatomy、palm、opposition、extreme、hands、scale、contact、shape，最后运行 `pwsh -NoProfile -File plates.ps1`。单张用 `python -B $q -- "$b" @opts review.py -- palm C palmar`。对照中的 A 为 1.1，C 为 1.2。手部相机跟随各自手骨或平板挂点。灰模用统一解析漫反射，无贴图和 AO。材质图从 GLB 重新导入，使用相同的 CPU Cycles 光照。stage 重用留存舞台摄像机和角色变换，输出 1280×720 内的原像素区域，没有对手和游戏后处理。该图不作为引擎实机截图。

