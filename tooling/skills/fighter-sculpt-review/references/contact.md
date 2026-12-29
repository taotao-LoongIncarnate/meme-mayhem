# 从投影疑点到三维证据

先按[输入约定](measure.md)核对身份、朝向、单位、时刻、参考图和输出路径。手穿腿、指尖穿屏、袖口嵌道具等问题，先看全身和反侧，再对疑似部件做三维验证。同一文件的零差值无法发现两版共有的缺陷。

## 选区

在原命令追加 `--contact 选区1 选区2`。可重复，每对选区内部用相同规则应用于 A/B，两区三角面编号必须不重叠。若版本间重排了 primitive，先看 `--list`，优先按骨选区或分开自查。参数有星号时请加引号。

- 每区为 `primitive序号:主导骨`。两边各自允许逗号列表或 `*`，先按 primitive 过滤，再按每个顶点的最大权重骨选面。静态件可用 `0:*` 与 `1:*`。不能从同一 primitive、无骨骼的静态件中自动分出手和腿。
- 默认三顶点都在骨组内。例 `0:hand.R,fingers.R,thumb.R` 是三个顶点的主导骨均在右手骨组内的 0 号面。写成 `*:any=hand.R,fingers.R,thumb.R` 时，只需一个顶点命中，允许所有材质。后者会纳入缝边与附件。带有合法但无主导顶点的挂点不增加面。以输出的实际选面数为准。
- `--contact-only` 批量扫过指定采样和静置，不要传 `--skin` 或 `--detail`。它输出原画、HTML 和两个 JSON，略过图版与全身量测。再选阳性、阴性和相邻姿态正常出图。先用 `--preflight` 检查参数。分区过大时在写入前报错，按部位拆批，不跳过超限的部分。

## 项目例子

以下使用项目根目录和未用过的输出目录，仅引用本地资产，不随包分发。运行时遵循项目队列约束。

```powershell
$q='.runs/next_fighters/tools/run_serial.py'
$s='tooling/skills/fighter-sculpt-review/scripts/review.py'
$A='art/playable/echo/echo.glb'
$m='.runs/next_fighters/motion/contact_fix'
$opt=@('-B',$s,'--before',$A,'--after',$A,'--art','art/playable/concepts/echo.png',
 '--poses-before',"$m/old_motion.json",'--poses',"$m/live_motion.json",
 '--samples','recall_04','recall_05','recall_06',
 '--detail','fingers.R','--detail-m','0.56','--extra-views',
 '--contact','0:hand.R,fingers.R,thumb.R','5:thigh.R,shin.R',
 '--contact','*:any=hand.R,fingers.R,thumb.R,palm_socket.R','*:any=thigh.R,shin.R,thigh.L,shin.L,pelvis,foot.L,foot.R,toe.L,toe.R,belt_socket',
 '--out','.runs/next_fighters/skill-trial/echo-contact-example')
python -B $q --status
python -B $q --plan -- (Get-Command python).Source @opt
python -B $q -- (Get-Command python).Source @opt
```

第一对检查右手皮肤和右腿裤布，第二对检查右手和含骨盆、左右腿脚的下身。两者不能合计或互当基线。项目封版 `art/playable/echo/live_motion.json` 里的 `recall` 是单个采样。动作组的两份矩阵用 `recall_00…18` 与 `recall_ex_00…18` 区分普通、强化召回；`recall` 是普通 05 的别名。同理 `slide` 是普通 07。不同来源可能有舍入差，请记录哈希。

## 解释与复查

- `contacts.json` 在模型坐标中先筛包围盒，再对每对面做双向线段与三角形相交。仅计严格内部穿越，行列式绝对值须超过 1e−14，线段参数、其补数与三项重心坐标均大于 1e−5。每对面只计一次。保留全数、按首顶点主骨的分类、前 256 对面号和各自一个交点（毫米）。`margin` 为无量纲内部参数的最小值，不能解释成穿深。超过上限的例子数量见 `omitted_pairs`。
- 正值表明当前离散网格存在穿越。是否可见、是否违背设计需结合原画和其他机位判读。握柄与指腹、分层袖口等可有意互嵌，单独列为设计接触并与基线比较，确认外侧没有穿出再决定。0 不排除贴合、共面、端点接触、完全包含、未选部件或两采样之间的相交，不能证明安全间隙。
- 改姿态时固定模型，改模型时固定动作；重测失败帧、起止、邻帧和留出动作。检查新增疑点并保存旧结果，图版只辅助定位，不自动签收。
