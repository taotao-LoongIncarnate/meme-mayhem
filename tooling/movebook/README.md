# 出招与反制 · f0d3fa29 核验入口

玩家直接使用[离线手册](../../docs/demo/出招与反制.html)。[制表数据](data/moves.json)保留 3cf6bdc1 来源。以下命令从仓库根目录运行，验证对象是旁路候选。两份子目录说明中的旧版或通用路径仅为示例。请保持 data 原始字节，不要重排 JSON。

## 无头复验

使用 Python 3.11+、Node.js 18+ 和官方 Godot 4.8 stable Windows x64。先将当前终端的 `GODOT4` 指向标准版程序，配套 console 程序放在同目录。无需打开浏览器或游戏窗口。

```powershell
$g = "./candidates/f0d3fa29/game"
$fp = "f0d3fa29ca93f572fe39089c9a449bd8fd3cb5986517225e4a942af617828b30"
$ref = "./docs/demo/出招与反制.html"
python -B -X utf8 ./tooling/movebook/qa/run.py --game $g --check-only
if ($LASTEXITCODE) { throw "fingerprint" }
python -B -X utf8 ./tooling/movebook/ui/verify.py --game $g --expected-fingerprint $fp --reference $ref
if ($LASTEXITCODE) { throw "movebook UI" }
python -B -X utf8 ./tooling/movebook/qa/run.py --game $g --godot $env:GODOT4
if ($LASTEXITCODE) { throw "movebook QA" }
```

[页面校验](ui/README.md)会在临时目录重建并与原 HTML 字节比对。需要单独输出时运行 `python -B -X utf8 ./tooling/movebook/ui/build.py --output "$env:TEMP/movebook-$([guid]::NewGuid()).html"`。当前 HTML 的 SHA-256 为 `4ca0b6c6841f66bebe2d62d8a42d2e9e5bf842531595d84403f274c281a5eb45`。

[玩法复验说明](qa/README.md)列出 750 条输入、114 个条件、85 项独立检查与 11 课的覆盖方式。旧版独立探针同一步关闭招表并尝试进入演示，85 项中有 69 项连锁失败，后续六组未执行。修正只在 10 处跨页操作后增加主场景步进，未删减断言。模拟输入与 DOM 检查不能代替真实设备体验。
