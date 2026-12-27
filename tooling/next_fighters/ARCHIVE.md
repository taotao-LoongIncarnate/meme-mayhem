# 第一批原创角色与静态精修归档

[质量看板](quality.html) · [双角色图集](index.html) · [逐项 SHA-256](archive-v1.json) · [双工程复验](OATH.md) · [旧版交接看板](../../design/角色交接看板.md)

本批基线为 `cb085b85d1387fe95a26d5aa8fd7354ac0ea1f68`。旧版 18 件展品、旧总览和游戏仍按原锁版检查。两名原创角色的建模、骨架与复现材料单独收件。保留的动作脚本仅用于复现本次美术采样。尚无本批整包、实帧或性能签收。

## 内容边界

- Git 新增 147 项，涵盖 3 张原创角色参考、誓约和回响可移植资产、02 静态精修、14 的 v3、验收表、复验工具与凭据。archive-v1.json 登记其余 146 项，并引用 31 项既有 Git 输入。清单自身由 Git 提交固定。封版源文件的混合行尾、尾空行与两个空白行按原始摘要保留。
- [02](../../art/maquette_refinements/02/README.md) 和 [14 v3](../../art/maquette_refinements/14/v3/README.md) 沿用原静态编号。原技术报告由制作方用 Blender 回读双格式。本批复核文件、报告、静态 GLB、三版量测与配对。02 的旧版缺陷记录仍属于旧模型。14 的[验收表](../../art/maquette_refinements/14/高标准验收表.md)末尾链接是第二轮对照范例，仅在补齐本机资料后可用。第三轮证据见 [Passes](../../art/maquette_refinements/14/v3/Passes.png)、[定妆](../../art/maquette_refinements/14/v3/Ronaldo_Gold.png)与[报告](../../art/maquette_refinements/14/v3/validation.json)。表格留空项仍须实际评审。
- 仅本机增量存于 `dist/.runs/restore-art-oath-echo-01/`，22 项共 123,642,351 字节。含 4 个当前可编辑工程、2 个角色原始工程、1 份誓约渲染记录和 14 第二轮的 15 个回退文件。SHA256SUMS 的 SHA-256 为 `b8e8fa1c34a251320642af4e576889291e978ea5045f5229a84ea5badd4bb1b8`。原件含本机信息，严禁外传或进 Git。请保留新旧两个补充目录。它们和主仓同盘。
- 另需旧包 `dist/.runs/restore-cb085b8-local/cb085b8-local-60.zip` 中的 02、14 原生旧工程，以及 Git 中两张 02 预览按原名恢复。无需重新复制其他旧包文件。26 项本机路径缺失时仍可看本页图集和核对新 GLB，原生模型、完整重建、部分说明和旧版视图须补齐相关原件。完整游戏和旧版总览的全部恢复另见[原说明](../overview/README.md)。

## 复验

在主仓根目录以 Python 3.11 以上运行。默认检查本批全部文件。仅有 Git 副本时加 `--archive`，逐项报告本机缺项，任何已存在但不匹配的文件仍会报错。不得以 -O 运行。

```powershell
python -B -X utf8 tooling/next_fighters/verify_quality.py
python -B -X utf8 tooling/next_fighters/verify_oath.py
python -B -X utf8 art/maquette_refinements/14/v3/measure.py
```

## 从本地提交恢复本批

在保留两份私有补充件的主仓中运行。使用新增清单的首次提交，独立空目录解出本批和关联输入，避免误写主仓。脚本先校验目标副本、两份补充件中的所需文件及全部目标空位，只写缺失的 26 件，不启动游戏或渲染。恢复完成后仍需完整复核。此流程不恢复旧版全部交付。

```powershell
$ErrorActionPreference = 'Stop'
$h = 'tooling/next_fighters'
$rev = git log -1 --diff-filter=A --format=%H -- "$h/archive-v1.json"
if (!$rev) { throw 'checkpoint' }
$lab = (New-Item -ItemType Directory -Path (Join-Path '.runs' ([guid]::NewGuid().ToString()))).FullName
$out = (New-Item -ItemType Directory -Path "$lab/export").FullName
git archive --format=tar --output="$lab/art.tar" $rev -- art/playable art/maquette_refinements tooling/next_fighters art/concepts art/maquettes/yu art/maquettes/ronaldo candidates/f0d3fa29/game/combat/duel.gd design/角色交接记录 design/角色交接看板.md tooling/overview/delivery-18.json 成果总览.html
if ($LASTEXITCODE) { throw 'archive' }
tar -xf "$lab/art.tar" -C "$out"
if ($LASTEXITCODE) { throw 'tar' }
python -B -X utf8 "$out/$h/verify_quality.py" --archive
if ($LASTEXITCODE) { throw 'git inputs' }
python -B -X utf8 "$h/verify_quality.py" --restore "$out"
if ($LASTEXITCODE) { throw 'local inputs' }
python -B -X utf8 "$out/$h/verify_quality.py"
if ($LASTEXITCODE) { throw 'quality' }
python -B -X utf8 "$out/$h/verify_oath.py"
if ($LASTEXITCODE) { throw 'models' }
```

如上游脚本另有新版本，请从对应提交取出本版复验工具再操作。重建时在实验副本工作，所有后台任务共用主仓单锁。当前不开展图形测试。
