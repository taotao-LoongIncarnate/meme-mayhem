# 双人造型交接 · v12

只取 [权威指针](authority.json) 对应的两件。路径相对项目根。每位建模人负责自己角色的唯一模型及工程，程序、动作、复验共用同一 GLB。模型定稿、独立局部复审和主项目收件已完成。游戏导入、动作新版组合、整局 QA、屋顶与打包另验。本批不改已有游戏或资产。

| 作者与版本 | 程序、动作和复验取件 | 可编辑源 | 交接记录 |
| --- | --- | --- | --- |
| 8e98 · 誓约 1.2 C | [oath.glb](../../../art/playable/oath_v12/fitted/micro/oath.glb) · 91b0634c | [oath.blend](../../../art/playable/oath_v12/fitted/micro/oath.blend) · fb0cce13 | [作者说明](../../../art/playable/oath_v12/fitted/micro/README.md) · [独立复审](../anatomy_review/micro_91b0634c.json) |
| 6a40 · 回响 1.2 掌垫版 | [echo.glb](../../../art/playable/echo_v12/bearing/echo.glb) · 30107a1d | [echo.blend](../../../art/playable/echo_v12/bearing/echo.blend) · 05d7ba72 | [作者交接](../../../art/playable/echo_v12/HANDOFF.md) · [独立复审](../anatomy_review/bearing_30107a1d.json) |

程序侧预期沿用 res://fighters/oath.glb 和 res://fighters/echo.glb。两个角色均保留 45 骨、7 表面及原挂点，分别为 104,474 与 122,000 三角面。严禁按同名遍历自动选件。c467f9ad 和 5f8bc2be 是精确复建输入与回退对照。若获批新修订，另存新版本和收件凭据，再更新权威指针，保留本版记录。

## 直接看证据

- **誓约**　[扣片位置](../../../art/playable/oath_v12/fitted/micro/review/mount.png) · [594](../../../art/playable/oath_v12/fitted/micro/review/pose-594.png) · [1099](../../../art/playable/oath_v12/fitted/micro/review/pose-1099.png) · [1100](../../../art/playable/oath_v12/fitted/micro/review/pose-1100.png) · [手指](../../../art/playable/oath_v12/fitted/micro/review/sidewalls.png) · [差分](../../../art/playable/oath_v12/fitted/micro/review/changes.json)。B 到 C 只将右腕皮扣片和两枚铆钉的 120 点刚性转位，未改弹簧拳、骨架、权重、贴图和颜色。作者 28 组腕部采样过关，独立复审三姿势的扣片和铆钉与前臂均无严格横穿。原轨迹为 2feab2cf，594 腕内轮廓仍尖折。B 的回读和引擎记录不能代替 C 的联调。
- **回响**　[掌心掌背](../../../art/playable/echo_v12/bearing/palm.png) · [虎口](../../../art/playable/echo_v12/bearing/web.png) · [握板](../../../art/playable/echo_v12/bearing/grip.png) · [右手](../../../art/playable/echo_v12/bearing/right.png) · [左手](../../../art/playable/echo_v12/bearing/left.png) · [30 张原图](../../../art/playable/echo_v12/bearing/wrist_views/) · [权重](../../../art/playable/echo_v12/bearing/weights.json)。左列 1.1，右列掌垫版。最终增量只改 27 点，GLB 等长、差 168 字节。120 个非静置动作键的手与平板三角交叉由 4 键降到 0，含别名和重复姿势。独立复审 seal、release、ninth、894 分别由 30、24、24、24 对降至 0，支撑保留。作者 [Godot 无头单模型导入](../../../art/playable/echo_v12/bearing/headless.txt) 留下 26 姿势矩阵。原动作 38e88d29，894 另取留存旧帧，腕根过扭仍需动作组独立复验。未证明帧间无穿插或全身无自交。
- **历史造型参考**　对照 [上半幅风格基准](../../../art/playable/concepts/reference.png) 查誓约 [全身](../../../art/playable/oath_v12/comparison/clay-front.png) · [面部](../../../art/playable/oath_v12/comparison/clay-face.png) · [足部](../../../art/playable/oath_v12/comparison/clay-boots-894.png) 与回响 [全身](../../../art/playable/echo_v12/comparison/clayAll_front.png) · [面部](../../../art/playable/echo_v12/comparison/lit_left_rest.png) · [腿部](../../../art/playable/echo_v12/comparison/seam_282.png) · [鞋](../../../art/playable/echo_v12/comparison/detail_shoe.png)。comparison 中为作者 1.0 至 1.1 造型演进图，未重拍 v12 全身或游戏画面。当前手腕以本页上两行的局部证据为准。

## 复建与恢复

[逐项来源](sources.json) 记作者分区内相对路径、大小、SHA-256 和是否命中作者清单。source_sha256 为路径、说明或日志节选调整前的原值，未调整项沿用 sha256。四件定稿及四件直接输入均原字节接收。独立证据、公共骨架与既有矩阵原位复用，见 [共享依赖](dependencies.json)。[本地恢复清单](SHA256SUMS) 含模型、证据、说明和脚本。未创建第二份大包。原生工程可能带本机元数据，仅供本机使用。

1. 从项目根执行 `python -B -X utf8 tooling/next_fighters/v12_handoff/verify.py`。默认核对交接时的字节摘要、现有大小、小文件及差分证据，不重读模型和图像。恢复后可加 `--full` 逐件串行算摘要。恢复原字节时从对应作者分区按 sources.json 取回不变项，按 SHA256SUMS 对照本地接线文件和说明。外部依赖另按 dependencies.json 核对。本清单不含文件内容，不能单独还原丢失的文件。
2. 复建始终用新副本，保留原目录层级。FIGHTER_PROJECT_ROOT 指向主项目根。使用项目 .runs/next_fighters/tools/run_serial.py 规定的独占队列，Blender 4.5.18 LTS 需后台、离线、禁自动执行与 CPU 小线程。只按实际授权的工序运行。不要照历史排队记录重投。生成物按新版本复验，时间与环境可能改变工程摘要。
3. 誓约从 [B 层](../../../art/playable/oath_v12/fitted/README.md) 取原 oath.blend、oath.glb、game.py，保留 micro 下的 [输入清单](../../../art/playable/oath_v12/fitted/micro/BUILD-INPUTS.sha256) 与脚本，副本起始不带 micro 的两件输出。由 [buckle.py](../../../art/playable/oath_v12/fitted/micro/buckle.py) 只读上层原件。verify.py、validate_delta.py、evidence.py 分别用于导出检查、差分与取景，工作目录是 micro。独立工程回读脚本仅留作工具，未用它重新打开本批 C。
4. 回响从 echo_v12 根部原工程、原 GLB 和 [增量输入](../../../art/playable/echo_v12/BEARING_INPUTS.txt) 起步，副本起始不带 bearing 目录，执行入口为 [bearing.py](../../../art/playable/echo_v12/bearing.py)。保留同层脚本、采样、共享骨架和 contact_fix/live_motion.json。单模型检查脚本使用环境变量 GODOT_48、独立用户数据、无头和 Dummy 音频，引用已核同字节的 candidates/eab22801/game/combat/duel.gd。原作者历史记录中的工作树位置不再作为运行依赖。
5. 1.1 到基础件的重建与双列对照重拍需另取原作者保留的 1.1 输入。此次未收旧模型、临时实验、缓存、系统工具或全量队列日志。只做本地收件，未启动重建、渲染、游戏或导出。
