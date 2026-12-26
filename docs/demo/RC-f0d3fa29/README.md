# 全明星大乱斗 · f0d3fa29 本地候选

**仅通过无头验收。真实图形验收暂停，尚未签发。** 2026-12-27 北京时间 05:14:56 是 Windows 收到 141 报告的时间。实际触发时间及原因未确定。没有用这台核显重试，不能认定问题已修复或稳定 60 FPS。

## 玩家入口与回退

- 本机程序为 `dist/Meme-Mayhem-RC-f0d3fa29/Meme-Mayhem.exe`。在获准恢复硬件图形验证后，才可从该目录以普通方式启动。无需附加参数，勿与旧版文件混放。新配置默认流畅，已有偏好可能影响画质。保留每秒 60 逻辑步、60 帧上限和垂直同步模式 1。
- 仅有原创机械测试机誓约与回响。主菜单 Enter 开始单人，首行左右切换双人，Tab 换机体。F3 看演示，Enter 接管练习，F5 切课。Esc 暂停，菜单切换后等下一步再确认。结算可原阵容再战、交换机体或返回选人。[键位与玩法](../../../candidates/f0d3fa29/game/CONTROLS.md) · [出招与反制](../出招与反制.html)
- 正式入口始终为 `dist/Meme-Mayhem/Meme-Mayhem.exe`（420b97fa）。回退只需停止使用本候选，旧候选 9a0c9e3d 和两个回退包各自独立保留。程序文件只在本机。从 Git 恢复请取[完整源码](../../../candidates/f0d3fa29/README.md)，按下文复验，再在全新目录导出。不要用重新导出覆盖原件，不保证两次 EXE 摘要相同。

## 构建与验证边界

[机器记录](verification.json) · [包成员与 SHA-256](package.json) · [源码清单](../../../candidates/f0d3fa29/rc-pause.sha256) · [本版校验清单](SHA256SUMS)

- 工程指纹为 `f0d3fa29ca93f572fe39089c9a449bd8fd3cb5986517225e4a942af617828b30`。单文件程序 116,258,080 字节，SHA-256 为 `51635092d7c64be0228e7251449eac016ca330abc2d4507e8566f7411344ac9a`。Godot 4.8 stable 官方版 6b1d9928d，Win64 x86_64 release 模板，嵌入 PCK，未签名。模板摘要见机器记录。
- 仅使用无头和 Dummy 音频。23,255 项工程检查通过。四份自测新增 51 次物理步进，无断言删减。另验 162 局节奏、10 项震屏、5,841 帧镜头及离线音频复采。镜头、音频和自动赛七份记录与 9a0c9e3d 逐字节一致。普通输入回放 1,023 步含 558 步实战、16 次命中。内部截图调度以 CPU 探针检查 36 组调度和 4,828 步对局，未做图像读回。
- 直接运行隔离 EXE 冷启动、自动赛均退出 0。两局残血 14/0、65/0，2 比 0 完赛。发布模板未执行外部测试脚本，改用同版引擎挂载同一个 EXE 验证 26 项与菜单流程。选人后打完两局，原阵容再战再打完两局，回选人、换机体再开局。两次第二局领先时同批输入 Esc、W、J，均保留原对局、比分和时钟。测试事件只发至无头场景。无桌面操作，无实体输入或听感验收。
- 逐项比对导出日志和嵌入包 59 个成员。16 份运行脚本、25 个 UID，30 个资源可加载，19 份测试脚本和旧性能探针均排除。固定步模拟不能测定实机帧率。

## 为什么分步结果不同

[暂停专项](../../../candidates/f0d3fa29/checks/verify_pause.py)对同批输入不插帧。旧 cf7056f9 的 minimal、race、cross_page 观察到 2、4、15 次失败，有重复路径。新候选三组均为零，另有 21 项长按检查、50 项边界检查及 24 个课程样本通过。独立控制组以自然物理回调确认，第二局领先 1 比 0 时同一步 Esc、W、J 停在暂停页，仍余 4,485 步。防误触只覆盖同一步，下一步重新按 W、J 仍可按正常菜单逻辑退出。

仓库旧 QA 在两次物理处理之间连续发出暂停、导航与确认。独立复核显示首组实际执行 271 条、失败 14 条，后续组未运行。进入练习失败时一条断言后返回，正常路径走两条，故分步后基础项为 272。[时序适配](../../../candidates/f0d3fa29/qa-timing.patch)仅用于全新副本，增加 50 次步进。连续恢复时先额外断言时钟已减两步，再重新记时检查末两步。分步实测 272＋43＋70＝385，追加 26 项通过。挂载包的 26 项复核不重复计数。

[手册验收](../../../tooling/movebook/README.md)保留制表指纹 3cf6bdc1，针对 f0d3fa29 复验。旧独立探针 85 条中有 69 个连锁失败，仅在 10 处跨页操作后各补一步，保留原断言。分步后输入 750、反制 114、独立检查 85 和 F5 两角色 11 课均通过。原 HTML 重建字节一致，600 次搜索含 464 次组合或多步，128 次单键及 6 组对照通过。

## 在本地仓库根目录复验

需 Git、Python 3.11+、NumPy、PowerShell 7 和官方 Godot 4.8 Windows x64。`GODOT4` 指向非 console 标准版，同目录保留配套 console 程序。前三项只读或用临时副本。包检查仅接受本次 SHA-256，使用全新临时目录及隔离用户配置。程序必须已在本机单独保留。

```powershell
$rc = "./candidates/f0d3fa29"
$d = "./docs/demo/RC-f0d3fa29"
$exe = "./dist/Meme-Mayhem-RC-f0d3fa29/Meme-Mayhem.exe"
python -B -X utf8 "$d/verify_source.py"
if ($LASTEXITCODE) { throw "source" }
python -B -X utf8 "$rc/checks/source_audit.py" "$rc/game"
if ($LASTEXITCODE) { throw "audit" }
python -B -X utf8 "$d/verify_manifest.py"
if ($LASTEXITCODE) { throw "manifest" }
$out = Join-Path $env:TEMP ("probe-" + [guid]::NewGuid())
python -B -X utf8 "$d/verify_rc.py" --editor $env:GODOT4 --exe $exe --sha256 51635092d7c64be0228e7251449eac016ca330abc2d4507e8566f7411344ac9a --out $out
if ($LASTEXITCODE) { throw "packed" }
```

[工程、分步 QA、误退专项与导出复验](复验.ps1)从仓库根目录用 `./docs/demo/RC-f0d3fa29/复验.ps1 -Editor $env:GODOT4` 运行。仅使用新目录和进程内环境变量。默认不导出。另加 `-Export` 时需要匹配的官方 4.8.stable Windows 模板，产物写到新的临时目录。命令不会替换本地任何已验版本。
