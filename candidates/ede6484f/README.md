# ede6484f · First Playable 里程碑候选

**程序回归通过，Windows 已封装。独立 QA 与本版实拍待补。** 新增距离条件仍有右肘超限及穿掌。[程序验收](evidence/program/README.md) · [首发记录](evidence/package/handoff-ede6484f/README.md) · [本机留存及局限](evidence/README.md) · [接收原文](README.intake.md)

 本次封存程序组 retake04 的 ready-ede6484f。保留 [2b866e6d 原版及回退记录](../2b866e6d/README.md)。未替换根工程或发布包。

[工程](game/project.godot) · [141 项原始清单](manifest.json) · [逐项字节及摘要](files.tsv) · [身份与来源](intake.json) · [证据与已知问题](evidence/README.md) · [恢复工具](verify_source.py)

清单 SHA-256 为 `ede6484fc3301610a9daf5b3d89e01bf9a31ba2faded44d8c11f1cdb40443124`。共 20,405,290 字节，保留 51 个 UID、8 份导入配置及字体与许可。配置保留 60 FPS 上限、垂直同步和每秒 60 个物理步。未实测硬件帧率。

## 版本与来源

| 项目 | 工程文件 | 取件依据 |
| --- | --- | --- |
| 誓约 1.2D · 8e98 | [406a4aac](game/fighters/oath.glb) | [源工程 6c9ec7cd](../../art/playable/oath_v12/lidfit/oath.blend) · [作者说明](../../art/playable/oath_v12/lidfit/README.md) |
| 回响掌垫版 · 6a40 | [30107a1d](game/fighters/echo.glb) | [源工程 05d7ba72](../../art/playable/echo_v12/bearing/echo.blend) · [作者说明](../../art/playable/echo_v12/HANDOFF.md) |
| 动作组 | [61156fb1](game/visual/fighter_motion.gd) | 与作者 return_lab/tenth.gd 同摘要，[六项输入](evidence/motion/tenth_hashes.json)匹配 |
| 美术 V4.1 | [角色着色器 3ff736bc](game/visual/fighter_surface.gdshader) | [材质脚本](game/visual/fighter_material.gd)沿用 2b 版 |
| 美术 V4 | [舞台 a34e3ea5](game/stage/market.gd) · [蒸汽与特效 04032ca4](game/visual/sparks.gd) | [四项 UID 对照](evidence/source/uids.tsv) |
| 玩法 | [战斗判定](game/combat/duel.gd) · [主程序](game/main.gd) · [角色](game/visual/body.gd) | 与 2b 版相同 |

编辑档仅引用原交接摘要和大小。[屈膝补形试件](../../art/playable/review/corrective/oath/index.html)限 Blender 离线研究。未引入试验工程、外部职业原件、静态展品或历史截图。

[相对 2b 的四项变化](evidence/source/from-2b866e6d.tsv)与[相对原生 517 的四项变化](evidence/source/from-517fed6b.tsv)范围一致，其他 137 项逐项相同。相对过渡版 fc96a5d0 [仅改动作](evidence/source/from-fc96a5d0.tsv)，详见[差异](evidence/source/from-fc96a5d0.diff)。过渡版只保留对照清单，不携带其工程或测试结论。

## 导入与恢复

[身份](evidence/source/identity.json) · [上游交接索引](evidence/source/handoff.sha256) · [原生导入摘要](evidence/source/parent-517fed6b/import-summary.json) · [193 项全量索引](evidence/source/imported.sha256) · [15 条资源映射](evidence/source/resources.tsv) · [双人和贴图](evidence/source/textures.tsv)

原生导入来自 517fed6b 的 Godot 4.8 无头任务，退出 0。本版未重新导入。193 项清单中的 141 项与纯源逐项对应，[52 项派生文件](evidence/source/unchanged-generated.sha256)相对三份母版一致，含 38 项 .godot 文件、7 张提取贴图及 7 份配置。以上是清单比对，未核缓存实体。上游交接索引保留原路径层次以追溯交付，不是本地文件清单。原始日志、工具和缓存未复制。若需完全相同的带缓存测试条件，须在程序组保留的 ready-ede6484f/imported/game 独立副本上工作。

保留整个候选目录。Python 3.11+ 在项目根依次可做轻量盘点、全量校验或恢复到不存在的新目录。恢复时保留原始字节和相对路径。请勿在归档目录直接导入或运行。

~~~powershell
python -B -X utf8 candidates/ede6484f/verify_source.py --light
python -B -X utf8 candidates/ede6484f/verify_source.py
python -B -X utf8 candidates/ede6484f/verify_source.py --restore .runs/restore-ede6484f
~~~

[源码摘要](game.sha256)覆盖 game 内文件。[接收凭据](receipt.intake.sha256)绑定初始说明、身份、清单和证据。[现版凭据](receipt.sha256)包含新增归档。恢复只生成纯源工程，不能单靠摘要恢复丢失内容，也不含用户数据、缓存、外部编辑档或 EXE。
