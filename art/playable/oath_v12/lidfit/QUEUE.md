> 本轮已完成一次导出。下列为历史命令记录，未授权重复排队。仅在独立副本使用，主项目和 Blender 路径改由环境变量提供。

# 仅一次 Oath 上眼睑修正导出

目录 art/playable/oath_v12/lidfit
脚本 build_lids.py SHA256 2b95976c74451f92dfd245a27206d30a61ef25c1a114bedf427467efebbb601c
清单 BUILD-INPUTS.sha256 SHA256 77fb898319f4a0c6bb00beb500e0c341132b99a72ba48b1cb2d35bc09564bca3
基准 91b0634c 配套工程。仅读取旧文件，单次改动两眼上睑共 126 个位置和 42 组权重，另存 oath.blend 和 oath.glb。上次类似作业实测约 294 MiB，余量由工具组核定。原作者单次排队。无渲染。

```powershell
$B=$env:BLENDER_45
$q=Join-Path $env:FIGHTER_PROJECT_ROOT '.runs/next_fighters/tools/run_serial.py'
python -B "$q" --plan -- "$B" -b -t 3 --factory-startup --offline-mode --disable-autoexec --python-exit-code 1 -P build_lids.py
# 精确核准后将 --plan 换为 --require-review，仅提交一张票
```
