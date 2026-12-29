> 作者当时的制作记录。仅在独立副本按交接入口复建。变量 FIGHTER_PROJECT_ROOT 指向项目根，BLENDER_45 指向原版 4.5.18 可执行文件。历史试验、调度脚本和 1.1 原件不随本批分发。

# 1.2 C 局部扣片改位

目录 `art/playable/oath_v12/fitted/micro`。

[构建输入](BUILD-INPUTS.sha256) 的 SHA-256 为 `2ce62985f1eec236503ec9aa54566a1eca8093c4c698affa6d7bea6fb4ccc4d3`。脚本只读取上级已通过回读的 Blender 4.5 分件源和同版 game.py 的导出段。对 18 号网格的三个独立岛（120 个源顶点）作刚性旋转。未改权重、主手型、UV 或判定。CPU 三线程，不调用渲染，不重建网格或重烘纹理。只写本目录的 oath.glb 与 oath.blend。

~~~powershell
$R=(Join-Path $env:FIGHTER_PROJECT_ROOT ".runs/next_fighters")
$B=$env:BLENDER_45
python -B "$R/tools/run_serial.py" --plan -- "$B" -b -t 3 --factory-startup --offline-mode --disable-autoexec --python-exit-code 1 -P buckle.py
~~~

仅作者提交一票。读回沿用上级原样的 read_blend.py 复制件，`1879f57165e37c9d57430165fb61d6a8d5c050f6dfcfd5bd230fdeac3901b1e5`。
