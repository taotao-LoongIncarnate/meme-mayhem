# 游戏内中文字体交接 · Godot 4.8

## 程序组接入

只将 `fonts/` 整体复制至候选工程根目录下的 `fonts/`，应用 `portable-font.patch`。保留 fonts 下的 .gitattributes、OFL.txt、NOTICE.txt 和 coverage.txt。不要复制 work、checks 或 evidence 到发行工程。无需安装系统字体、Python 或在线下载。补丁以 next_fighters/game 的本轮快照为基线，路径相对于 game 根目录。

在候选仓库根执行下列命令。$bundle 指此交接目录，$gameRelative 是工程相对仓库的路径，如 game 或 next_fighters/game。请先确认目标没有同名 fonts 目录，避免覆盖其他资源。

```powershell
git apply --check --directory=$gameRelative "$bundle/portable-font.patch"
if ($LASTEXITCODE) { throw "请按 INTERFACE.md 核对新版接口，不要覆盖来源文件" }
Copy-Item -LiteralPath "$bundle/fonts" -Destination $gameRelative -Recurse -Force
git apply --directory=$gameRelative "$bundle/portable-font.patch"
```

非 Git 的独立工程可在工程根使用 `git apply --check` 和 `git apply`，省去 --directory。子目录位于其他 Git 仓库时应从仓库根指定正确相对路径。若来源稍有变化，核对 INTERFACE.md，按补丁逐项合并。导出预设如果已有 include_filter，追加 fonts/*.txt，不要删去已有条目。回退时反向应用本补丁，去掉新增 fonts 目录的引用。旧版依赖系统字库的行为也会随之恢复。

## 资源和版面

- 主题默认正文 500，HUD、按键、F5 和菜单粗体 750，计时与数字强调 900。沿用原有字号和 HUD 宽度限制。main 的资源错误页、overlay 的菜单、暂停、F1、F3、结算与战斗提示，settings、training 和 HUD 已接线。战斗特效沿用 overlay.bold。
- 三个字体为独立静态 TrueType 子集，嵌入 Godot FontFile 文本资源。这样首次启动读取全局主题时无需先有 .fontdata 缓存。三份内嵌字体数据合计 423,548 字节。Godot 把 Bold 样式归类为 700，实际实例和字体 OS/2 表均为 750，验证器直接检查内嵌字节。主题和显式绘制不查找系统字体。三者的 allow_system_fallback 都是 false，备用列表为空。
- 扫描本轮 56 份脚本、场景、资源和项目设置文件，包括测试、动态字符串片段和代码中的 Unicode 转义，补可打印 ASCII、标点、箭头、符号及常用提示字。每种字重 633 个码位，含 456 个汉字。逐字符清单在 fonts/coverage.txt。当前程序按手柄编号而非硬件型号显示。今后若显示玩家自定义名字、设备型号、新翻译或新增文案，需要重新扫描并扩充字集。未包含的字不会自动借用本机字体。
- 字形基线不同，顶栏名字、机制和 HP 上移 2 个设计像素，计时上移 4 个。没有移动框、头像、星标或血条。原 HUD 的横向适配仍有效，100 HP 的测量宽度 57 缩至 51，CPU 为 51 缩至 46，最长抽测机制提示 311 缩至 306，未截断。两位计时宽 83，槽宽 98。结算建议最大抽测宽度 406，预算 465。F1 正文最大 996，预算 1130。
- 顶栏姓名与计时的设计空间下边距约为 2.06 和 4.05 像素，计时已含描边及阴影。checks/ink.py 读取静态轮廓，按 0.8、1 和 1.2 的画布缩放检查 12 处位置。覆盖 1280×720、1600×900、1920×1080 的几何边界，不包含逐像素取整、字体微调和实机观感。

## 来源与授权

只使用 [Google Fonts 官方固定版本](https://github.com/google/fonts/tree/a85815a42757630ce188fdad368c2dfc444d4773/ofl/notosanssc) 的 Noto Sans SC 可变字体，版本 2.004。已核对上游 METADATA.pb、字体内 name 表和[原始 OFL 授权](https://raw.githubusercontent.com/google/fonts/a85815a42757630ce188fdad368c2dfc444d4773/ofl/notosanssc/OFL.txt)。授权人为 Adobe，保留名称 Source。三种修改后的静态子集改名 Quay Arena SC，随附原始版权、完整 SIL OFL 1.1 和修改说明。仅以 OFL 1.1 分发字体，不单卖字体。字体授权不替代游戏代码许可。发行时除包内保留两份文本，建议在发行说明旁放一份可直接阅读的 OFL.txt 和 NOTICE.txt。未使用 Windows 商业字库、QEMU 的 Debian 字库或设备缓存。

原始 NotoSansSC[wght].ttf 的 SHA-256 为 `a3041811a78c361b1de50f953c805e0244951c21c5bd412f7232ef0d899af0da`。OFL.txt 的 SHA-256 为 `1c05c68c34f9708415aada51f17e1b0092d2cea709bf4a94cd38114f9e73d7d9`。三份上游文件摘要均在 checks/build.py 锁定。字体无需运行时读取源文件。

## 离线复建与复验

本树已留 work/source 下的原始字体、元数据和授权，work/lib 下是隔离的 FontTools 4.59.2。程序运行无需这些文件。若工具组另行移植，使用 Python 3.12 和 FontTools 4.59.2。已有上游三件时不需联网。仅当缺失时，可用 `python -B checks/fetch.py work/source` 按固定版本恢复，脚本拒绝覆盖不同内容。不要把原始全量字体和 Python 环境放进游戏。

从交接目录执行，$game 是要检查的工程目录。重新生成时使用新的输出目录，核对并仅更新字体子集、coverage.txt、OFL.txt。ui_fonts.gd 和 game_theme.tres 等固定接线资源保留。检查脚本以单字覆盖为准，新增系统不支持的字符将报错。

```powershell
$env:PYTHONPATH = "$PWD/work/lib"
python -B checks/build.py $game work/source fonts --check
python -B checks/build.py $game work/source work/rebuilt
python -B checks/ink.py fonts
```

Godot 复核只对独立副本执行。先按前述方式接入，再把 checks/verify_font.gd 临时复制到副本根。使用专用的 APPDATA、LOCALAPPDATA、HOME、USERPROFILE 和临时目录，按项目调度器串行，每次确认没有相同请求。$copy 表示副本，$q、$godot、$logs 分别是共享串行脚本、Godot 4.8 控制台程序和日志目录。

```powershell
python -B $q -- $godot --headless --audio-driver Dummy --max-fps 60 --single-threaded-scene --path $copy --log-file "$logs/import.log" --import
python -B $q -- $godot --headless --audio-driver Dummy --max-fps 60 --single-threaded-scene --path $copy --log-file "$logs/verify.log" --script res://verify_font.gd --quit-after 40
```

验证器直接读取源工程 F1 的 24 条正文，还会调用实际训练行、角色机制和结算建议函数。若文案格式或课表结构变化，应一起更新相应断言。不要把测试脚本导出到成品。

## 验证结果与边界

- 在新复制的程序集成树上 git apply --check、实际应用、逐字节复建和空缓存首次导入均通过。evidence/rebuild-final.txt、final-import.log、final-verify.log 为准。16,931 项断言通过，包含 1,899 项字符检查与 1,083 个排版样本，验证了主题、三种字重、缺字不调用系统回退、两角色、双方向、键盘和手柄。evidence/ink.txt 为 36 组轮廓检查。早期 fresh-import.log 和 first-check.log 保留了旧导入方案和测试口径问题，不作最终结果。
- 仅字体测试工程复用了实际 project.godot、main.tscn、export_presets.cfg 和 fonts，使用 checks/pack_probe.gd 作为临时 main.gd。通过同样的串行无头参数执行 `--export-pack Win64 <临时文件.pck>`，在无工程源文件的目录用 `--main-pack <临时文件.pck> --quit-after 20` 加载。evidence/pack-export.log、mounted.log 证明包内主题、三种字重、OFL 原文摘要、NOTICE 和 1,899 项字符检查均通过。
- 未重打或替换游戏 EXE。未在无中文 Windows 真机运行、未卸载本机字体、未启动图形或使用核显。禁用系统回退和空目录包测试验证的是字体独立性。中文清晰度、最终 EXE 的实机显示和帧率仍需发行组后续验收。
