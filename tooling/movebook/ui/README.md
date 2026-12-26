# 出招与反制 · 离线页面工具

将本目录放在 `tooling/movebook/ui/`，与策划的 `data/` 及 `qa/` 并列。已有上版时只需更新 `verify.py`、`build.py` 和本文。保留 `data/.gitattributes` 以保护原始换行。玩家使用的 `docs/demo/出招与反制.html` 无需替换。生成用 Python 3.10 以上，复验另用 Node.js 18 以上，均只用标准库。

## 指定候选工程复核

在仓库根目录运行。以下示例使用已知的历史候选，**终版须同时替换前两行**，从独立确认的发行记录复制完整工程指纹。不要从待检目录现场计算预期值，也不要使用网页、逐文件清单或单个文件的摘要。

```powershell
$game = "./candidates/9a0c9e3d/game"
$expected = "9a0c9e3d9592ae08407a31cd12d6f6b1aef10f70ca4bc7b1895292b2ba0ebf78"
python -B -X utf8 ./tooling/movebook/ui/verify.py --game $game --expected-fingerprint $expected --reference "./docs/demo/出招与反制.html"
if ($LASTEXITCODE -ne 0) { throw "招表复核失败" }
```

`--game` 与 `--expected-fingerprint` 必须成对提供，指纹为完整 64 位十六进制，大小写均可。两项都省略时仅验网页，输出 `SKIP game verification`。仅指定 `--game` 的旧命令会报错。仓库验收请保留 `--reference`，确认输出包含 `PASS game fingerprint` 和 `Reference HTML byte-identical.`，并且整个命令退出码为 0。

逐文件按原始字节计算 SHA-256，排除 `.godot` 缓存目录。以正斜线相对路径为键、小写摘要为值，按 Python JSON 默认 ASCII 转义、键排序、紧凑分隔符序列化，取 UTF-8 字节的 SHA-256。完整指纹覆盖文件增删、改名和内容变化，不固定文件数量。另核对 `input/local_controls.gd` 中 MAP、ALT_P2、BUTTONS 的静态声明。若键位或声明结构改变，须复核手册和校验规则。

本命令不启动 Godot，不验证对局判定、失焦处理、训练提示或帧率。工程指纹匹配仅确认内容与指定版本一致。玩法变化应另由对应版本的游戏测试和策划复核。

## 单独复建网页

```powershell
$out = Join-Path ([IO.Path]::GetTempPath()) ("movebook-" + [guid]::NewGuid() + ".html")
python -B -X utf8 build.py --output $out
python -B -X utf8 verify.py --reference $out
```

以上命令从本目录执行。默认相对脚本位置读取 `../data/moves.json` 与 `../data/controls.json`。若数据放在别处，给两条命令另加 `--data` 或 `--input-dir` 和对应目录。工具不读写 qa/。生成必须指定 `--output`，同名文件会被替换。生成器检查制表来源、字段及内嵌键位与独立按键表是否一致。验证器另核对两份 JSON 的原始字节摘要，换行变化也会报错。若策划正式更新数据，须独立复核后再更新摘要、制表来源及回归预期。仅更换待验工程时无需改数据或脚本。

## 比对依据

- 策划数据版本 1，制表来源固定为 `3cf6bdc1070b41e2a6200aad7afa7197ce8794f55b27563257f2ef5df7e20cef`。不能用候选工程指纹替换该字段。
- 本轮在上例版本和 `cf7056f9ffea2ba5373239de0804ee43a0e7285fc0aaf1349a1f63e7579ffedb` 两份独立副本上复核。各自匹配，交叉指纹、单字节源码误改、增删文件和两份数据的单字节变化均被拒绝。两版均为历史候选。
- moves.json SHA256 为 `b74a01f9af15d8e32cc2820875b8e38d1b69705a3cd82c22ee39dd44eacae3da`，controls.json SHA256 为 `475535c31975d44c021de6ff575055bfa50eb8c1eb31f8e0cf5b2e377f3f0e91`。
- 修正版 HTML 共 54,387 字节，SHA256 为 `4ca0b6c6841f66bebe2d62d8a42d2e9e5bf842531595d84403f274c281a5eb45`。原文档摘要前缀为 `13085c43`。

## 搜索与回归

键盘 1P 朝右时，`J K D`、`JKD`、`D` 和 `D+L` 均不会误选末步为 `D+L+I` 的强化突进。输入 `j k d＋l＋i` 可查到对应连段。空格分步骤，＋连接同按键。连续步骤可匹配长连段中的完整片段。招名、用途、条件与反制仍可按中文片段查找。

保留原 59 条动作与分支。模拟 DOM 检查 16 种视图、112 个分类视图、600 次完整输入查询，其中 464 次含组合或多步。另测 128 次单键查询、6 组误搜对照、方向与席位切换、大小写、全角键、中文和空结果。静态检查涵盖离线资源、无障碍标记和窄屏宽度预算。未启动浏览器或硬件图形，未验证真实字形、浏览器缩放和实体设备。
