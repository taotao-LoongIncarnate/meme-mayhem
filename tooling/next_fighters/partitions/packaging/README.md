# Windows 预检与签收

冻结版 retake02 请看 [双人基线签收](Heroes.md)。下文仅描述 retake01 的早期独立试包。

只在本目录的 runs/时间戳 下生成内部试包和证据。每次新建目录，不覆盖旧发行包，不更新用户入口。Windows Python 3.11+ 标准库，使用已验收且按 SHA-256 核对的本机 Godot 4.8 编辑器及 Win64 标准发布模板。

```powershell
$p = '.runs/next_fighters/packaging'
$g = 'next_fighters/.runs/retake01/game'
python -I -B -X utf8 "$p/preflight.py" --game "$g" --expect 72dd65c5dbfb33acd79fa0b540405de5e6f02b6cce7210e66e99a2788b214954
```

冻结版另指定准确的源码目录及相应指纹。指纹为相对路径到各文件 SHA-256 的 JSON 字典，经排序、紧凑输出和 ASCII 转义后再取 SHA-256，不计 .godot。仅探索未知快照时可省略 --expect 并先核对输出。保留终端直至所有阶段退出，勿并行补跑。

1. 入口先比对原件与 snapshot，复制到 work 做干净导入。导入及 Win64 发布导出均经 tools/run_serial.py 单实例队列，serial_metrics.py 只在自己的 Python 进程增加 Windows GetProcessTimes 观测，不改变调度。保留 60 帧上限、原同步配置、无头与 Dummy 音频。每阶段独立的 APPDATA、LOCALAPPDATA、临时目录、空工作目录和日志。
2. 单文件 试包/Meme-Mayhem.exe 须无相邻 PCK、项目或 DLL。boot、match 分别在全新数据目录直接运行该 EXE。自动赛使用游戏内 --auto 和 60 Hz 固定逻辑步，最多 11000 步。check.json 记录退出码、异常、CPU 秒、工作集与提交峰值。排队耗时独立于子进程耗时。
3. audit.py 检查 PE x86_64、嵌入式 PCK v4 成员校验、资源映射、测试排除、项目配置及 GLB 内嵌图。另用同版本 Godot --main-pack 挂载交付 EXE，通过外部 packed.gd 检查场景实际加载、骨骼和材质、演示、双人对局及重赛。正式 EXE 不内置测试脚本。修改验证脚本后可用下列命令只读复查本次导出，自动新建 audit-时间戳。
   
```powershell
python -I -B -X utf8 "$p/audit.py" "$p/runs/20261227-164627-034554"
```

检查 package.json、各阶段 godot.log / console.log / check.json 以及 audit-*/manifest.json、pck.json、remaps.json 和 receipt.json。仅有 EXE 不算通过。最后需退出 0、HEADLESS_OK、同一 EXE 哈希及有效回执。签收指本地验证，不含 Authenticode 签名或正式发布。仅无头 CPU，无法证明实际显卡兼容性、着色效果、显示帧率、真实垂直同步、声卡、物理设备或异机字体覆盖。retake01 使用系统字体，没有随包字体文件。
