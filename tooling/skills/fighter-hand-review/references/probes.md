# 在新人物上取证

脚本只读本地几何，输出到新目录。依赖 Python 3.10 或更新版本的标准库。命令在技能目录执行。把输出路径换成自己的审查目录，勿覆盖上一版。源项目的 CPU 队列、内存限制与只读范围仍按项目约定执行。

## 先跑一组无需原件的样例

~~~powershell
python -B scripts/check_examples.py ./trial
python -B scripts/hand_review.py inventory ./trial/test.glb
python -B scripts/hand_review.py run ./trial/normal.json ./first-view
~~~

第一条用折槽和平面生成小型测试 GLB、可编辑的计划和结果。比较 trial/normal、trial/bridge 下的 sections.svg 与 evidence.json。两者第一层都是连在一起的根，第二层才分出是否存在跨缝实形。打开 trial/occluded、trial/cross、trial/negative 和 trial/off_axis 看遮挡、横穿、符号反转和无投影覆盖的差别。最后一项缺少可测共同区域，间隙返回 null。

## 把样例换成自己的选区

先对新 GLB 执行 inventory。它列出 SHA-256、节点名、材质、mesh、primitive、顶点数、索引数和文件内原始包围盒。结合导出分组、局部视图或能保留 glTF 索引的检查器认定手侧和选区。建模软件里的顶点编号可能因 UV、法线和材质拆分而重排。若只有整个人物的无语义合并网格，先用已确认的局部面集，或让制作端提供独立只读审查副本并记录它与交付文件的对应关系。

复制 trial/normal.json，改为本次模型路径、完整散列、手侧、姿态、单位、坐标、选区和测量项。下面是一个可直接运行的等价样例，存放在 trial 下，文件路径相对于计划所在目录。

~~~json
{
  "model": "test.glb",
  "sha256": "18177f33ca052e1d1059177b6224175b05ed21b1c0b2cb41f81b0b035c7b040e",
  "side": "synthetic",
  "pose": "static test",
  "units": "unit",
  "frame": {
    "origin": [3,4,0],
    "axes": [[1,0,0],[0,1,0],[0,0,1]],
    "scale": 1
  },
  "parts": {
    "skin": {"mesh": 0, "primitive": 0, "vertices": [[0,16]], "faces": [[0,28]]}
  },
  "check": {"mode": "slices", "planes": [-1.5,0.5,1.75], "probes": [0]}
}
~~~

- **选区**　每组必须给出 mesh 和 primitive。可用 vertices 或 faces 限定多个半开区间，例如 [[8,12],[19,23]] 取 8–11 和 19–22。顶点和三角面都从 0 起算，faces 以三角形为单位。省略的范围取整个 primitive。两种范围同给时取交集，顶点范围要求三点都入选。看 boundary_triangles_omitted，跨界三角被剔除时扩大选区或改用面集。切断指根的裁片不能证明指根断开。
- **坐标**　先加入节点及祖先的平移，再乘 scale，再减 origin，最后分别投到自动归一的 A、B、D 三条正交轴。若文件按米建模，scale 取 1000 时 origin 和测量数字用毫米。单位需自己核准。换手时用该侧实际方向重建局部轴，同一镜头不能凭左右翻转沿用法线正负。
- **输出**　evidence.json 记录原计划、计划指纹、模型指纹、入选面数、跳过的面和测量结果。slices 另写真实交线 sections.svg。输出目录须尚未存在。若错版本、选区为空或输入不受支持，命令退出码为 2。没有命中、未跨越或跳过退化面都需要解释。成功不会生成美术通过结论。

## 三种测量

每个计划测一个问题。以下片段只替换上面计划中的 parts 与 check，程序也会在小样目录写出完整计划。

### 指缝横切和纵切

以四枚甲中心的趋势确定 B，A 从指端向关节推进，D 垂直二者。顺序不合当前动作时自行反转，记录方向。planes 为沿 A 的递增切面，probes 为固定 B 的测线。沿 D 的交点留在 probe_intersections 中。换为纵切时互换 A、B，并重新选 planes 和 probes。可把甲面与皮肤分成两个标签，以不同颜色看材质接缝。小样 rotated.json 示范了换轴。

一层内的 bounds 为每个连通分量的 B 最小、B 最大、D 最小、D 最大。段端点取小数点后五位拼接。unpaired 统计相邻边数不为 2 的端点，非零时不能按独立闭环计数。可加 d_max_above 限定最大 D 高过某值的分量计数，用于隔开弯曲指端与下方掌体，阈值依据该姿态横切确定。没有手指身份的自动识别。依据掌根到末节的相邻切面、交点和纵切图判读，遇切面正好落在三角边或顶点时轻移复看。不同标签的交点不要直接配对计算厚度。

### 腕带遮挡

~~~json
{
  "parts": {"skin":{"mesh":0,"primitive":4},"cover":{"mesh":0,"primitive":2}},
  "check": {"mode":"depth","box":[-2,3,-2,3],"sample":[1,0]}
}
~~~

正 D 指向观察者。box 是 A 左界、A 右界、B 下界、B 上界，右界和上界不含。每隔一个局部单位比较最大 D。可选 metal 组遮挡扣件。candidate_front_count 只数同时命中皮肤和覆盖物，且皮肤排在覆盖物和扣件前面的射线。sample 给同点复测值，peak 给皮肤减覆盖物的最大差，后者未扣除金属遮挡。joint_rays 很少时检查坐标和取样范围。

弯腕时另一侧前臂进入前景也会产生正差。追踪 sample 中的实际三角编号，裁出疑点皮肤和腕带外表面，使用 contact 查跨零交线，再令 A 穿过同一点做 slices，侧向复看腕口内外。occluded.json 中有 25 条前景射线，而 hover.json 用相同平面测得间距 2 且没有交线。intersecting.json 则对应 cross.json 的横穿。

### 指腹与工具接触

~~~json
{
  "parts": {"lower":{"mesh":0,"primitive":2},"upper":{"mesh":0,"primitive":3}},
  "check": {"mode":"contact","band":0.1}
}
~~~

选相互面对的局部表面。D 从 lower 表面朝向 upper 的预期外侧。量平板正面时可让 lower 是屏幕表层，upper 是一根指腹。背面重新取法线，边框改为垂直侧壁的 D。拇指对拳面时同理。分别测所有承担支撑的指腹、反面、侧壁和可能碰到的扣件。不要把工具正背两面或多层内衬混在同一选区推断实际接触面积。

- directional_gap 和 maximum_gap 表示有面积重合的投影三角对上，沿 D 的 upper 减 lower 极值。sample 给出最小值处的 A、B、下表面 D、上表面 D，triangles 对应两边的原始三角编号。正差只说明沿当前轴有间隙。负差也可能是顺序反了，或夹入了另一层表面。
- crossing_pairs 表示同一对三角在投影交叠区内出现小于 −0.000001 和大于 0.000001 的差。crossing_example 给一个面号对。它是局部横穿证据。整片为负、相切、共面、包住另一件或正好沿共边接触不一定产生该计数。
- near_projected_pair_area 是间隙从 0 到 band 的投影面积按面片对求和。negative_projected_pair_area 为差值落入负侧的投影面积之和。相互覆盖的多层会重复计入。二者都不是物理压力、穿入体积或实际曲面面积。band 由镜头分辨率、模型尺度和目标手势决定。旧案例使用的数值只作复查定位。
- 两片面没有共同投影面积时，结果标记 no_projected_area。遇薄侧壁或 skipped_projection 较多，改成侧向复查和真实截面。脚本不提供任意曲面的三维最短距离。

## 数据限制

使用索引三角形、连续未压缩数组、小端机器、单一内嵌 BIN 和单实例节点。位置为 float32，索引为无符号整数。只计算原始静态或绑定位置和节点平移。未运行蒙皮、姿态求值、变形键、材质或着色器。带权重分组会在输出中标出 skin_attributes，手填 pose 名称不改变几何。若需实战形态，提供已求值并烘焙到同一坐标系的只读静态副本，保留角色版本、动作、步号和机位。遇未烘焙旋转、缩放、实例、压缩或其他不支持布局时停止，不猜坐标。

为便于小内存复查，每个访问器最多 8 MiB，每个计划最多 6 个命名选区，128 层、128 条测线或 262144 个深度采样点。contact 会逐对检查投影重合，优先选小范围表面。三角投影行列式绝对值小于 0.00000001 的面会跳过。局部尺度过小时改用合适单位。母项目的完整蒙皮与专用板壳测量脚本另存，便携版只抽取通用局部测量部分。
