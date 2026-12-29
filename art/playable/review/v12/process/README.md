# 同尺度形体对读 · V12

[入口](../index.html) · [04 左前手直接截面](../cuts.png) · [三角编号与切点](../tips.json) · [母版机位](../../pro_reference/manifest.json) · [职业拳型](../../fist_reference/index.html)

## 正式增量与复用

[首版页面](../index-initial.html)与[首版清单](../evidence.json)保持原样。[增量清单](../supplement.json)列明 17 张新增灰模、引用的作者原图与每项版本。当前入口通过 upgrade.py 从已归档首版选择器和增量组装。只有生成灰模需要 CPU 队列。静态页面和 JS 模拟测试均不加载模型。

- 14 从 V4B 27ca69d0 到 V5 fa527020。对两个 GLB 的 39 个网格按图元核对位置、法线、三角索引及节点名，只有 20、21、23、24 有差异。手、前后侧全身、肩胸、髋膝共十个含手视角使用新文件。四个脸部视角沿用 V4B。[差分与相机](../tiles/ronaldo/delta.json)。
- 04 从特写版 774728c7 到 b51f875f。对应 33 个网格仅 14 号右臂有差异。掌面、手背、斜视共三张使用作者的原机位图，作者复算旧图与母版存在微小浮点取整差。另七个含手视角使用新 GLB。脸部与左前手不重算。[差分与相机](../tiles/knuckle/delta.json)。
- 誓约正式件为 1.2D 406a4aac，原件保存在 art/playable/oath_v12/lidfit。沿用其 open、closed、gaze、impact 近景及独立 6×6 采样，无重算。本页标准机位保留 1.2C 的真实历史图，未将旧灰模和旧眼口切面归给 1.2D。回响正式件在 art/playable/echo_v12/bearing，仍为 30107a1d。

delta.py 使用 GLB 图元流式读取和原观察基。每批 4800 面、12000 光栅候选及 32 行接触明暗。脚本仅在输出不存在且原始输入与核准版本一致时使用。两项已完成，切勿在当前目录重投。命令与工作集 / 提交峰值如下。

~~~powershell
$q='.runs/next_fighters/tools/run_serial.py'
$p='art/playable/review/v12/process'
# delta14 371145c92bb3d06d382bb811 · 84 / 109 MiB
python -B $q --require-review -- python.exe -I -B -X utf8 "$p/delta.py" ronaldo
# boltdelta 1b27fef30b87263c965bbad9 · 83 / 108 MiB
python -B $q --require-review -- python.exe -I -B -X utf8 "$p/delta.py" knuckle
~~~

已有图版只需在项目根目录运行 `python -B art/playable/review/v12/process/upgrade.py` 和 `node art/playable/review/v12/process/check.js`。JS 测试包括同图折叠、三栏换位、作者图与眼睑原图路径。原页面生成模板存放在 initial 以供查阅。

## 首版固定原件与版本（以下为历史记录）

项目目录路径均相对于主项目。以 .codex 起头的工作树位于当前 Windows 用户主目录。实际取数路径和 GLB 完整 SHA-256 固定在 render.py。此页不包含源工程，不分发任何外模。保留上轮 pro_reference、fist_reference 与本目录的相对关系，不需要浏览器联网。04 与 14 只作独立着装静态手办展示。

- 04 旧件 face_audit/04/ready/Bolt.glb 为 3a026064。指缝修正中间件 2d342dd7 的 [独立复核](../../../../../tooling/next_fighters/anatomy_review/第二轮复审.md) 只作历史依据，主对照的最新 GLB 为 04_hands/wrist/closeup/Bolt.glb，774728c7。[特写交接](../../../../maquette_refinements/04_hands/wrist/closeup/index.html) 的 f91dc5e7 可编辑工程对应最新 GLB。
- 誓约 1.0 为 65610c87。新件 oath_v12/fitted/micro/oath.glb 为 91b0634c，编辑工程 fb0cce13。局部图 mount.png 取自该目录 review，左侧 c467f9ad 是 1.2B。扣件是右腕手套上的扣片和两颗铆钉。额外腰部观察窗 belt 只用于看服装轮廓，不用于证明腕部修正。
- 回响 1.0 为 d887dacd。新件 echo_v12/bearing/echo.glb 为 30107a1d，编辑工程 05d7ba72。作者的 grip.png 取自该目录，左侧为 1.1 的 103a78bb。5f8bc2be 是调整左掌垫 27 点权重前的联调件，静态几何图无法签发变形通过。
- 14 的历史例取 art/maquette_refinements/14/v4/Ronaldo.glb，27ca69d0，标记为 V4B。只有独立新件、证据与视图齐全后，才在 process/extensions.json 注册新选项。扩展的记录值依次是旧角色键、显示名、手势、原件路径和完整摘要。不能以空图或原图代替新件。
- 原组 Rain、Snow、Ellie 的作者、许可和源文件见[本地索引](../../../../../.runs/next_fighters/pro_reference/README.md)。三件均为原姿，前三者的主体网格按原组方法求值后投影。Snow 左拳另用已有预设图，绝不镜像为右手。

## 取景和证据

每次取一个指定角色。14 个标准观察方向从原版摄像机记录中逐个取得中心、横向边长、正交基和局部深度窗口。GLB 顶点原单位为米，+Y 向上，+Z 为正面，基矩阵每列为右、上、视向。三角面按深度缓冲、重心坐标和插值法线着色，使用同一左上主光、右侧边光与轻度屏幕接触明暗，2 倍线性采样后缩小。左手道具和 04 左手附加视角按同一局部固定镜头对新旧各算一次。W、F、H 沿用旧基线，手势不同不能直接比较手指间距或判定关节受力。透明镜片不挡灰模。局部景深窗可能裁掉邻近物件。密度或暗线不能单独作为质量结论。

各角色目录的 evidence.json 保留新旧原件散列、相机与各图摘要。旧版标准视图直接引用原组文件，额外机位用 old- 前缀。主清单把逐字节一样和有差异的格子分开，图像字节差异不等于观感改善。未改的部位可能完全相同，重算相同部位是为了验证新原件及遮挡关系。

左前手松握按 [fighter-hand-review](../../../../../tooling/skills/fighter-hand-review/SKILL.md) 划分选区。旧版取 mesh 16 图元 0 皮肤、17 图元 0 指甲。新件取 mesh 15 图元 0 皮肤、图元 1 指甲。按 GLB 编号，0 起算。坐标乘 1000 后，沿各自甲列定义 A、B 与深度 D，原点与基见 tips.json。固定 A = 5.5、16.5，对跨越该层的三角形求出两个边交点。按局部 B、D 坐标保留五位小数合点，再按连通分量检查闭合。取最高 D > −10 的指端轮廓只适用于新件本选区，旧甲面为单独几何，不可计作额外指头。图纸窗口 B 在 −40 至 92，D 在 −37 至 13，定位手指而非全掌。数据 segments 顺序为材质、网格、图元、局部三角编号、两个 BD 交点。

## 复现

在主项目根目录，用已有 NumPy、Pillow 与微软雅黑。重计算必须由项目调度器先核对指纹和余量。对已存在的输出只读使用，禁止重复提交或覆盖。仅空白候选目录按下面命令逐角色执行，每份成功退出再开始下一份。脚本拒绝已有目录和非指定输入。不要伪造锁，也不要启动本机 GPU。

```powershell
$q='.runs/next_fighters/tools/run_serial.py'
$d='art/playable/review/v12'
foreach ($role in @('echo','oath','bolt')) {
    python -B $q --plan -- python.exe -B -X utf8 "$d/process/render.py" $role
    python -B $q --require-review -- python.exe -B -X utf8 "$d/process/render.py" $role
    if ($LASTEXITCODE -ne 0) {throw '审查未完成'}
}
python -B "$d/process/tips.py"
python -B "$d/process/feature.py"
python -B "$d/process/publish.py"
node "$d/process/check.js"
```

check.js 只用本地 DOM 替身核对可选项、换栏和图像路径，没有启动图形界面。不据此推断真实浏览器排版、游戏画质、动作帧接触或显卡表现。

## 本批实测

|调度档|实例|新增 PNG|直接进程峰值，工作集 / 提交 MiB|
|---|---|---:|---:|
|echoplate12|f6d8e01a8985883419c6de66|18|308 / 333|
|oathplate12|7d49a0be34f6eca133eac062|20|284 / 313|
|boltplate12|a2bc18442e8275663e31fc7c|24|359 / 383|

三个实例均由独占调度器放行，退出码为 0。含 42 张标准视角新图和 10 组额外镜头的新旧配对。誓约的腰部另存 [1.0](../tiles/oath/old-belt.png) 与 [1.2C](../tiles/oath/belt.png)，未把腰扣当腕扣。其余标准镜头沿用旧组 98 张图。页面可直接双击，不依赖本机 HTTP 服务。复现实测数据可见 [清单](../evidence.json)、[04 摄像机](../tiles/bolt/evidence.json)、[回响摄像机](../tiles/echo/evidence.json) 与 [誓约摄像机](../tiles/oath/evidence.json)。
