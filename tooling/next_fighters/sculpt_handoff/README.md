# 雕塑检查与静态精修交接 · 04 / 14 / 61

本批有 3 件精修，仍归入 [原 18 件静态审查](../../../art/maquette_refinements/face_audit/index.html)。未增加角色人数，未替换原件、游戏、旧看板或发行包。审查页中 04、61 的原件与候选并列，14 的诊断对象是 V3。以下按最新交件列出。公众人物仅限独立静态展示。

| 交接责任与版本 | 优先看图 | 正式文件与回读 | 网格 / 材质 / 三角面 |
| --- | --- | --- | --- |
| 04 博尔特 · 静态复核组 · ready | [棚拍](../../../art/maquette_refinements/face_audit/04/ready/Studio_pair.png) · [指缝](../../../art/maquette_refinements/face_audit/04/ready/seam.png) · [握拳三视](../../../art/maquette_refinements/face_audit/04/ready/grip.png) | [工程](../../../art/maquette_refinements/face_audit/04/ready/Bolt.blend) · [GLB](../../../art/maquette_refinements/face_audit/04/ready/Bolt.glb) · [验证](../../../art/maquette_refinements/face_audit/04/ready/validation.json) | 35 / 29 / 1,544,946 |
| 14 罗纳尔多 · 原静态雕塑作者 · V4B | [主图](../../../art/maquette_refinements/14/v4/Ronaldo_Studio.png) · [面部](../../../art/maquette_refinements/14/v4/HeadClay.png) · [全身](../../../art/maquette_refinements/14/v4/Passes.png) · [手](../../../art/maquette_refinements/14/v4/Hands.png) | [工程](../../../art/maquette_refinements/14/v4/Ronaldo.blend) · [GLB](../../../art/maquette_refinements/14/v4/Ronaldo.glb) · [验证](../../../art/maquette_refinements/14/v4/validation.json) | 39 / 32 / 594,510 |
| 61 爱因斯坦 · 静态复核组 · revised | [棚拍](../../../art/maquette_refinements/face_audit/61/revised/Studio_pair.png) · [舌面](../../../art/maquette_refinements/face_audit/61/study/before_after.png) | [工程](../../../art/maquette_refinements/face_audit/61/revised/Einstein.blend) · [GLB](../../../art/maquette_refinements/face_audit/61/revised/Einstein.glb) · [验证](../../../art/maquette_refinements/face_audit/61/revised/validation.json) | 61 / 38 / 585,798 |

- **04** 经肩髋、膝腿、眼口和服装端点处理，删除 102 个零面积三角面，握拳处 193 面改成 173 面。四条取样射线均恢复指面交点，指缝端仍有小暗点。只取 ready，final 与 revised 在此编号下都是中间阶段。
- **14** [原作者说明](../../../art/maquette_refinements/14/v4/README.md)记录 V3 到 V4 的六条颧下截线。中点由内陷 7.92–13.76 毫米改为外凸 0.42–3.99 毫米。第二轮从 [V4A](../../../art/maquette_refinements/14/v4/first/Ronaldo_Studio.png) 调整肩袖、手掌、膝袜、踝与小腿，头面保持不变。侧后方袖片接线及超近景甲片边缘仍可能可见。
- **61** 只翻转闭合舌体的 1,538 个原生面，对应 3,164 个三角面。有向体积由负转正，顶点位置及舌沟分件保留。[审查记录](../../../art/maquette_refinements/face_audit/README.md)列有测量方法。
- 责任按交付岗位记录，原件未给出个人署名时不补写。三份工程的静态性取自原生回读报告和文件摘要，另独立解析 GLB 核对几何统计、动画、外链、骨骼和形态目标。未重新运行 Blender、渲染或检查全身所有分件自交，也未验证打印适用性。

## 原创双人和检查方法

[选定原图](../../../art/playable/concepts/reference.png)只取上半幅。誓约是橙衣、左手红色弹簧拳的快递员，由誓约建模人（8e98）唯一交件。回响是薄荷绿双丸子头、圆眼镜、紫夹克的成年技师，右手出掌、左手持平板，由回响建模人（6a40）唯一交件。动作、程序、审查只复用相同模型。此处仅以 65610c87 和 d887dacd 作为已知对照，**未收 v11、后续屋顶成片或新程序包**。

1. [职业参考与本地证据](../../../art/playable/review/index.html) · [方法来源](../../skills/fighter-sculpt-review/references/sources.md) · [量测定义](../../skills/fighter-sculpt-review/references/measure.md)。先看剪影、体块和转面，再用同机位灰模区分轮廓、法线和姿态。36 项媒体按原清单核摘要，外网资料仅保留原引用，未联网复核。
2. [项目技能](../../skills/fighter-sculpt-review/SKILL.md) · [2.0 现场试验](../../../.runs/next_fighters/skill-forward-art/v2/index.html) · [验收数据](../../../.runs/next_fighters/skill-forward-art/v2/acceptance.json) · [便携技能包](fighter-sculpt-review.zip) · [包摘要](fighter-sculpt-review.zip.sha256)。项目内已使用，未全局安装。6 个成员匹配项目技能，另核 112 条证据摘要。14 项反例、6 组运行来自交付记录。旧帧 recall_05 的宽选区按严格门槛得 180 对，含边界 181 对，差 1 对见[敏感性记录](../../../.runs/next_fighters/skill-forward-art/v2/sensitivity.json)。不据此断言全身无相交。
3. [局部修形试用](../form_lab/index.html) · [固定版本及许可说明](../form_lab/README.md) · [旧模型试用](../../../.runs/next_fighters/skill-trial/REPORT.md) · [旧姿态验证](../../../.runs/next_fighters/skill-forward-art/index.html)。膝部实验实际用了外部方法中的关节取样与形态键写入，并对比单独重算法线。试件仅供对照，未并入生产模型，旧问题不作为 v11 的判断。便携版 Blender 5.3.1 的 [本机部署记录](../../../.runs/next_fighters/tools/blender-check-5.3.1/README.md)仅供查验。安装包和 EXE 均已对照记录核 SHA-256，均未启动、未收包。
4. [动作组说明](../../../.runs/next_fighters/motion/contact_fix/README.md) · [正式姿势层](../../../.runs/next_fighters/motion/contact_fix/fighter_motion.gd) · [动作矩阵](../../../.runs/next_fighters/motion/contact_fix/live_motion.json) · [门槛记录](../../../.runs/next_fighters/motion/contact_fix/gate.txt)。接力只认 38e88d29。回响脚滑和手腿净空、誓约前后誓出画与跳肘按本版复核。动作组记录 88 姿势、22 次完整投影、136 对鞋底，门槛违规为 0。这里核文件与报告，未重跑引擎。判定仍对照 aeb06175，eab22801 实装动作仍为 2feab2cf。无新版入包、实机帧率或核显稳定性结论。

## 复验与恢复

从项目根目录运行，需 Python 3.10 或更新版本。第一行查完整工作区，第二行只查本批交付，第三行流式查包。最后一行仅在需要还原时执行，目标须不存在，绝不合并回原目录。

~~~powershell
python -B -X utf8 tooling/next_fighters/sculpt_handoff/verify.py
python -B -X utf8 tooling/next_fighters/sculpt_handoff/verify.py --payload
python -B -X utf8 tooling/next_fighters/sculpt_handoff/verify.py --archive
python -B -X utf8 tooling/next_fighters/sculpt_handoff/verify.py --archive --restore .runs/sculpt-041461-recovered
~~~

[相对路径与逐件摘要](manifest.json) · [本机恢复说明](../../../dist/.runs/restore-sculpt-041461/README.md) · [恢复包](../../../dist/.runs/restore-sculpt-041461/sculpt-041461.zip) · [摘要](../../../dist/.runs/restore-sculpt-041461/SHA256SUMS)。包内包含本页、校验器、清单、三套交付与 V4A 回退、18 件审查图、项目技能、2.0 报告、历史样例图文、动作组 22 项资料。保留原相对目录，包括指定的 .runs 证据。还原后从新目录同名页面读取。原生工程可能含本机元数据，仅限本机私有恢复，禁止外传。

**增量边界**　payload 为包内逐件摘要，manifest.json 自身在外层 SHA256SUMS 中核验。references 的 57 项只记摘要，不重复打包。36 项为 18 件旧 GLB 和原棚拍链接，另有 2 份修改前工程、1 张 14 号设定、6 个中间模型、3 个旧实验 GLB、2 个英雄模型、4 个旧游戏对照以及 3 个工具与部署文件。纯增量还原中，对应外部链接和复建所需的旧工程仍须查原项目。旧试验原始日志、渲染过程和安装环境不随包恢复。18 件既有档案按 [初始恢复说明](../../../dist/.runs/restore-cb085b8-local/README.md)、[第一组美术补充](../../../dist/.runs/restore-art-oath-echo-01/README.md) 与各自 Git 基线取回，eab22801 仍查 [原版恢复件](../../../dist/.runs/restore-retake02-eab22801/)。旧中间试件和工具未承诺从 Git 还原。

下一轮由各唯一建模人交新版本及验证报告，先核双格式、姿势指纹与用途，再另立清单并引用本批 ZIP 摘要。保留本批快照和旧指针，不在本页上改写已验数据。
