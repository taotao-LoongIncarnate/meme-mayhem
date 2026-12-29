# 表情复核 · 审核与复现

从 P 根目录使用现有共享队列，真实计算采用 --require-review，两步各一次，第二步要求第一步成功。以下仅为计划。

~~~powershell
python -B .runs/next_fighters/tools/run_serial.py --plan -- python.exe -I -B -X utf8 art/playable/review/expressions/audit.py
python -B .runs/next_fighters/tools/run_serial.py --plan -- python.exe -I -B -X utf8 art/playable/review/expressions/plates.py
~~~

| 文件 | SHA-256 |
|---|---|
| audit.py | 4747c2916c8c2dd7049c3c36b7765d06610ca1329fc5e3e08959d07a2e1b44d0 |
| inputs.json | a286a96f0d8238f2b03fbe8a156094b112d6d3dc9631ff75e1ce9b98a95e4508 |
| plates.py | 9b4eb2e9ecbb23d90c11f9ad46682d35f5b091549e1d4eac6b12f82487a3ffbb |

两步均为本机单进程，固定单线程数值库。禁启动引擎、GPU 和自动重试。第一步按 inputs.json 固定名称与摘要，原始 GLB 2 份、历史及现有矩阵 8 份，最多 4096 个三角形 / 18000 个候选像素一批，最大栅格 640 × 464。独占写 layers.npz 和 audit.json，提交估算 200–260 MiB，建议硬上限 384 MiB、准入 1664 / 1408。第二步只读上步两个文件，禁 pickle，另读本地微软雅黑字体，独占写 echo.png、oath.png 和 slices.json。建议硬上限 256 MiB、准入 1536 / 1280。均不得覆盖旧文件。

第一步报告中 script_sha256 须对应本表 audit.py。固定键为 echo_block、echo_rise、echo_hit、echo_wall、echo_half、echo_rest、oath_rise、oath_light、oath_blink、oath_block、oath_probe。最后一个是无实战机位的局部合成极限。已有文件时保留原件，勿覆盖或重投。

## 追加定位

首轮正面深度出现倒序，另经审核增加独立的 expredges，使用相同的 inputs.json，限读取 235、236 和两款 GLB。edges.py 的 SHA-256 为 6b7e7194fdcfddaec277d085f501c358095c1f5ceb1efe4d047746d11cdd966d，Job 上限 288 MiB，准入 1568 / 1312，唯一输出 edges.json。P 下的计划命令为

~~~powershell
python -B .runs/next_fighters/tools/run_serial.py --plan -- python.exe -I -B -X utf8 art/playable/review/expressions/edges.py
~~~
