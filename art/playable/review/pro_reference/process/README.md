# 形体对读 · 从原工程复做

入口为 [离线页](../index.html)。页面只引用同级证据图，不需要本地服务。大工程、抽取的临时网格和控制器均不在页面目录中。本地出处见 [工具组核验](../../../../../.runs/next_fighters/pro_reference/README.md)。

## 工程范围

从项目根目录执行下述 PowerShell。先备份自己的图版或在独立副本复做。脚本不会覆盖外部原件。每次抽取会新建临时目录，已有同名目录时主动停止。既有抽取若清单的 SHA-256 匹配可从第二步开始。下面的环境变量只作用于当前进程。不要对任意未知 .blend 使用这套加载器。

1. 使用项目内已核验的 Blender 5.3.1，编译标识 6dba84d904e6。Python 3.12 的 collect.py 校验本地源文件摘要、工具组通过的检查记录及 Blender 可执行文件，创建隔离的临时工作目录，只在副本中打开。Snow 同时复制逐份核对的 33 张 PNG。collect.py 自带串行队列，勿重复套锁。extract.py 只取可见角色网格，检查衣服裤鞋，保留遮罩，不切换造型，不读取动画时间序列。禁用自动脚本和网络后依赖表达式可能不完整，静态图不能代表完整绑定或最终电影渲染。后台与禁自动执行不能防御任意损坏文件。

```powershell
$p='art/playable/review/pro_reference'
$q='.runs/next_fighters/tools/run_serial.py'
$exe='.runs/next_fighters/tools/blender-5.3.1-windows-x64/blender.exe'
$env:OMP_NUM_THREADS='1'
$env:OPENBLAS_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:PYTHONDONTWRITEBYTECODE='1'
python -I -B -X utf8 "$p/process/collect.py" rain snow ellie
```

2. 每次只读取一个角色的静态数组或项目既有 GLB。外模在 .runs/next_fighters/skill-forward-art/pro-reference 下使用 rain、snow-tiled、ellie 的 assembly.npz、meta.json 与 receipt.json。不可在外部分享此缓存。GLB 路径固定在 geometry.py 顶部，只支持本次无额外节点变换、已烘焙位置法线的三角形输入，未做通用蒙皮或动画采样。保留原姿，Echo 的低透明度镜片不参与不透明深度测试。正交计算使用 CPU NumPy，逐块计算重心坐标和深度，按顶点法线插值，二倍边长采样后缩小。输出的 mesh 是可见边叠层，外模仅在身体网格上查原始求值边，三角化对角线不画。画幅、轴向等基于这些特定源数据，换版须重新试镜。

```powershell
python -B $q --plan -- python.exe -B art/playable/review/pro_reference/process/plates.py probe
python -B $q --require-review -- python.exe -B art/playable/review/pro_reference/process/plates.py probe
foreach ($mode in @('hand','body')) {
    python -B $q --plan -- python.exe -B -X utf8 art/playable/review/pro_reference/process/geometry.py -- $mode
    python -B $q --require-review -- python.exe -B -X utf8 art/playable/review/pro_reference/process/geometry.py -- $mode
    if ($LASTEXITCODE -ne 0) { throw '审查未完成' }
}
```

3. 用 Python + Pillow 和本机微软雅黑将已有 PNG 加上外侧标签。单格图不做修图。publish.py 校验 98 个视图、取景清单、输入对应关系和输出尺寸，再由 template.html、notes.html 生成本机页面。总图在拼版时等比缩小，原始单格可点开。按需在第二步将模式替换为 drafthand 或 draftbody 做尺寸较小的试镜，再传给 sheet.py 对应的 drafthand、draftbody、draftface，草稿仅写入临时目录。

```powershell
python -B -X utf8 "$p/process/sheet.py" hand body face
python -B -X utf8 "$p/process/echo_sections.py"
python -B -X utf8 "$p/process/publish.py"
```

echo_sections.py 只读取 echo.Skin 的 13,121 个 POSITION 条目及 75,978 个索引。文件散列必须与本次 Echo 图版的记录一致。echo-sections.json 的两个大键为每米取整单位数。分件 0 是掌腕，1 至 5 按模型最低 Y 依次为小指、无名指、中指、食指、拇指。每个分件对的列表依次为严格交叉三角面对数、沿腕到指根方向的最小和最大投影毫米数、相邻指交点的掌体内外抽样。仅有 0 表示没有找到严格穿越，不排除相切或包含。交线端点按八位小数去重。奇偶测试不代替流形或动态验证。

所有数据仅供本地静态美术拆解。观察到的轮廓、体块、接缝先由多角度复核，再进三维软件检查同一处的连通关系、重叠与法线。握持不自然、闭拳关系、关节体积和动画质量不能凭灰模截图定性。
