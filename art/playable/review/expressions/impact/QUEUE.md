# 受击补形试验 · 准入

独立目录为 `art/playable/review/expressions/impact/`。从项目根目录核对计划。实际工作保留全局独占锁，命中核准档后把 `--plan` 换为 `--require-review`，仅投一次。已有结果不再运行。

```powershell
python -B .runs/next_fighters/tools/run_serial.py --plan -- python.exe -I -B -X utf8 art/playable/review/expressions/impact/trial.py
```

- 脚本 trial.py 的 SHA-256 为 `2db0908643c82a6776de3cc4052a730ff8de0b4cfb330280c8b0cd8c5459f3fb`。
- [上级清单](../inputs.json) 的 SHA-256 为 `a286a96f0d8238f2b03fbe8a156094b112d6d3dc9631ff75e1ce9b98a95e4508`，沿用 echo、oath、hit、wall、half、rest、block、rise 的输入及指纹。另读本地微软雅黑常规和粗体。
- 只在本目录独占新建 `key.json`、`compare.png`、`trial.json`。无引擎，无子进程，数值库单线程，最大深度栅格 648 × 568，图版 1456 × 1240。建议上限 384 MiB，物理与提交准入 1664 / 1408 MiB。
- Blender 工作副本的形态键适配工具与本次投递分开。这里的脚本不启动 Blender，不写入正式资产。
