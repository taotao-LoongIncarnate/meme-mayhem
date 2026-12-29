# retake03 独立验收入口

已完成 ready-3e938444 相对 ready-517fed6b 的增量验收。请优先看 [最终结论和复跑命令](../evidence/retake03/README.md)。动作连续性有六次真实超限，完整复跑应返回非零。以下保留父版独立验收及原始交接方式，父版通过项不能代替增量验收。

## 父版封存包

主入口为 `--ready .runs/nextqa/ready-517fed6b`，仅允许本工作树内的私有副本。保留 identity.json、source/、imported/、import-evidence/ 原结构。原始工作目录与编辑器不再是依赖。该模式不接受 --job、--source 或 --done-sha 覆盖。

私有副本静态核对通过，纯源 141 个文件，导入后 193 个文件，含 7 张抽出贴图、7 份导入参数及 38 个 .godot 文件。15 对导入产物与 MD5、两份源表、隔离启动单、退出状态、导入完成标记及两份日志均通过。原始导入清单为逐行的 SHA-256、两个空格、相对路径和换行。其文件摘要 `31f7d518d94e5b9da3e274b15e1e424c8af8441abbfae129b5238290cda2ff0f` 已强制校验，与同 193 项的紧凑 JSON 树摘要 `8e75f1691ee4ecfc2e43b41c392bec5210a980d2f4913a72a22c22a26ae62338` 分开记录。

第 1086–1090 步增加 `cover.jsonl` 与 `cover.tsv`，从誓约左手刚性拳套、眼眉眼睑、下颌及头部蒙皮顶点计算 1280×720 凸包和镜头深度区间。正间距表示该投影方向分离，负间距只表示凸包重叠，头部包含附属结构，不能据此断言穿模或遮挡。仅动作替换时另列 e550 对照值与差值。第 1088、1089 步须单独复核。

## 程序组交接

备用原始导入入口为 `--full D`，D 为程序组的 `lidfit-bearing/full`。保留 D 下的 `full_import.py` 和 `jobs/v3-517fed6bc0b0/`，后者可改用 `--job J` 指定任意完整封存副本。需要 J 下的下列文件。

- 完整 `game/`。包括隐藏的 `.godot/`、141 项源、随两份 GLB 自动抽出的 7 张 PNG 及各自的 .import。不得单拷 .godot 或以硬链接代替文件。
- `manifest.json`、`game.sha256`、`import.ready.json`、空的 `import.started`、内容为 0 的 `import.exit`、内容为 64 位源码指纹的 `import.complete`。
- `import.engine.log`、`import.queue.log` 全文。无须传递 8 份隔离用户目录。入口只比对原始 ready 字节，绝不执行其中的命令。

| 校验对象 | 预期 SHA-256 |
|---|---|
| 141 项源码及 manifest.json | `517fed6bc0b063c9fbc529c7c18cf3dc2562b7f2208d7c74378e415cbf059734` |
| full_import.py | `083b5857bc0d702b82e5b396cf927bc38122d79965ab31b678f628e092c74910` |
| import.ready.json | `8af15914c435eee0fa3c4e5051aabea33858c661c05475f4d301e27afc503fdc` |
| 动作原件 | `e5504d6692904756589d7f1236eba8c139b08fded95af0c3454e97327f0ea6b7` |

`import.complete` 只证明导入脚本走到末尾。独立入口重算文件对应关系，核对 6 张场景图、2 个 GLB 与 7 张内嵌图对应的 15 个 .scn/.ctex 及 15 份源/目标 MD5、贴图嵌入字节、UID 索引和日志。若程序组提供封存整树指纹，用 `--tree-sha <64位值>` 强制比对，可另给 `--source <纯净原游戏目录>`。没有外部整树指纹时，明确以接收时实算清单为起点，不能证明接收之前全部编辑器元数据未变。

两类指纹均对相对 game 的 POSIX 路径到文件 SHA-256 小写十六进制映射做 `sha256(json.dumps(mapping,sort_keys=True,separators=(',',':')).encode())`。源码只取 141 项。整树取全部普通文件，含 .godot 和抽出图。后者写入新输出 `sealed.json`，源表写入 `manifest.json`，交接摘要写入 `receipts.json`。原九步方案仍可显式传 `--split`、`--done-sha`，两种协议互斥，没有自动回退。

## 签收后复跑

从本独立工作树根目录启动。默认只读检查，未完成或不符即中止。以下命令留待正式交接后使用。

```powershell
$Ready = '.runs/nextqa/ready-517fed6b'
$P = '.'
$G = "$env:LOCALAPPDATA/Programs/Godot/4.8-stable/Godot_v4.8-stable_win64.exe"
$entry = './next_fighters_qa/retake03/launch.py'
python -B -X utf8 $entry --ready $Ready
```

正式全量只需一条，已含只读核对和重点复验。无需先跑一遍 focus。必须使用全新输出路径。运行阶段只在本独立树的隔离副本用统一 run_serial.py 队列逐个调 Godot 4.8，headless、Dummy、单线程场景、60 帧上限、保留垂直同步配置。

```powershell
python -B -X utf8 $entry --ready $Ready --suite all --repo $P --godot $G --out .runs/nextqa/retake03-01
```

若另给仅动作变化的工程，在命令末尾同时附加 `--revision <新纯源码game目录> --revision-pin <新141项指纹> --motion-sha <新动作文件指纹>`。原作业仍须完好。只准 `visual/fighter_motion.gd` 一项发生变化，保持 RefCounted、无新增全局类或工具脚本。先在原缓存私有副本跑 e550 防反，再只在私有副本替换脚本并重核整树，两个结果分开留存。原缓存里的编辑器索引不代表新脚本已经重新导入。任何额外资源、UID 或工程设置变化需重新交接。未经另行签收的脚本不得加入。

## 验收与回查

- `focus` 先跑原双向各 1200 步键盘轨迹及 508 个断言。在每步真实物理、角色与特效更新后记录两人双肘和腕。查看 `counter.tsv` 及 `counter-window.tsv` 中第 1086–1112 步，分别列世界位移、扣除根移动的位移和腕位移。第 1089→1090 步誓约双侧最大世界肘位移须复现 e550 的 390.74 mm，按 0.01 mm 核对，整窗仍守 400 mm。若有新动作，原件证据在 e550/，新件独立受相同 400 mm 限制并报告相对差异。
- 第 157 步破誓拳碰盾和第 236 步上挑用原 hero_frames 输入、相机和时间记录重放。在 `hero.json` 查看 1280×720 投影边界、脸盾间距、平板、弹簧与接触点。分别核对源顶点 86238/72560、运行时顶点 87333/74916、三角形 104474/122000，并与全量 upper 采样交叉核数。无像素读回。
- 旧 gate.py 原样核 88 个立誓姿态、22 次全投影、210 次蒸汽接触与 4 次空挥、136 组脚底同顶点采样。跳肘超过 0.4 m、投影越界或负余量即失败。脚底按 1 mm 内连续着地的同顶点报告两人前后行走极值和方向，保留 REVIEW 项，不用均值掩盖滑动。
- `all` 同时复跑旧护盾 328 与独立脸部 336 检查，轨迹 3276、接触 53 对、回放 2400 步，190 段输入与 270 次命中或格挡、21470 个镜像与 3616 个停帧角色样本对旧版指纹。保留 26/27/28/35 步上挑复验，59 招、750/114/85、11 课、训练、键位、近投、换边、留击寿命、组合键和 385+26 项独立回归。后者沿用 retake02 的分步输入和真人骨架、抗锯齿接口适配，未宣称旧机器人的原始断言无需迁移。
- 参考 `failures.json`、`summary.json`、`review.tsv` 和单项日志。只有进程成功、对应 PASS、清单复核均完备才能签发。无头数据无法证明实际渲染观感、实机帧率或 141 已解决。

`selfcheck.py` 只针对虚构缓存字节、错版和旧模板插桩。它不签发游戏通过结论，也没有模拟新全量作业通过。
