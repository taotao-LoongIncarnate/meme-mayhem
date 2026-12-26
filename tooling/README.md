# Windows x86_64 导出验证

2026-12-27 在本机 Windows x64（构建 26300.10251）使用 Godot 标准版 `4.8.stable.official.6b1d9928d` 和 GDScript 实测。已另行核对 Blender 为 `4.5.18 LTS`，本测试无需 Blender。

在项目根目录执行以下命令。

```powershell
powershell.exe -NoProfile -NonInteractive -File .\tooling\Test-WindowsExport.ps1
```

默认编辑器位于 `%LOCALAPPDATA%\Programs\Godot\4.8-stable\Godot_v4.8-stable_win64.exe`。可在命令末尾加 `-Editor "完整路径"` 指向同一版本的标准版主程序。

脚本在 `%TEMP%\GodotWinProbe-<随机标识>\` 创建独立工程，导入后使用 Windows Desktop 预设导出 EXE 和独立 PCK，再用 `--headless` 启动。目录路径会显示在首行。每次约占 194 MiB，核查后可删除该次临时目录。脚本检查退出码、错误日志、非空产物和主场景写回的 `*.result`。

| 构建 | EXE 字节 | PCK 字节 | 导出 / 启动退出码 | 主场景实测 |
| --- | ---: | ---: | --- | --- |
| Debug | 98,569,728 | 2,632 | 0 / 0 | `READY Windows headless x86_64 debug 4.8.stable.official.6b1d9928d` |
| Release | 104,544,768 | 2,632 | 0 / 0 | `READY Windows headless x86_64 release 4.8.stable.official.6b1d9928d` |

两种 EXE 的 PE 架构均为 `0x8664`，关闭资源修改时各自的 SHA-256 与安装模板一致。测试前后编辑器设置文件的 SHA-256 未变。只验证最小工程的无头启动，未测试窗口渲染、输入或正式游戏内容。

## 模板来源与恢复

从 [Godot 4.8 官方归档](https://godotengine.org/download/archive/4.8-stable/) 选用标准版 [Godot_v4.8-stable_export_templates.tpz](https://github.com/godotengine/godot-builds/releases/download/4.8-stable/Godot_v4.8-stable_export_templates.tpz)。完整包共 1,351,038,273 字节，已对照 [发布元数据](https://api.github.com/repos/godotengine/godot-builds/releases/tags/4.8-stable) 与 [官方 SHA-512 清单](https://github.com/godotengine/godot-builds/releases/download/4.8-stable/SHA512-SUMS.txt) 校验。

```text
SHA-256  b8469c093e25fab3b78c8e3e12474cd962550116ba363eac7bb83adc9c730c78
SHA-512  1a9f118018565249d83751c9278940b08c1c00bf5c02951a55741a122cefed497fe7178832ec3818b3887f7adab03b0e4f07b0526080325292d2a08679f7e307
```

恢复时按 ZIP 打开已校验的 TPZ，从包内 `templates/` 仅取以下五个文件，直接放入 `%APPDATA%\Godot\export_templates\4.8.stable\`。已有文件先核对，避免覆盖自定义版本。

- `version.txt`（内容为 `4.8.stable`）
- `windows_debug_x86_64.exe`、`windows_debug_x86_64_console.exe`
- `windows_release_x86_64.exe`、`windows_release_x86_64_console.exe`
