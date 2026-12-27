# Windows 串行队列与手模分步试验

[操作说明](手模队列.md) · [本机实测记录](手模复核-1228.md)

本目录保留 12 月 28 日的队列源码。较早的 [归档版本](../tools/run_serial.py.source) 和对应验收清单继续保留。所有工作树仍应共用主项目下唯一的 `.runs/next_fighters/tools/run_serial.py`，避免在不同目录创建互不相识的锁。

## 在全新的主目录中恢复

从主项目根目录运行以下 PowerShell。已有启动器或配套文件时会停止，不会替换正在使用的队列。

```powershell
$ErrorActionPreference = 'Stop'
$src = (Resolve-Path 'tooling/next_fighters/queue-1228').Path
$dst = Join-Path (Get-Location) '.runs/next_fighters/tools'
$files = 'run_serial.py.source','prepare_trial.py','glb_readback.py','review_versions.json','test_policy.py','test_stages.py','test_serial.py'
foreach ($name in $files) {
    $target = Join-Path $dst ($name -replace '\.source$','')
    if (Test-Path -LiteralPath $target) { throw "保留已有文件 $target" }
}
New-Item -ItemType Directory -Force -Path $dst | Out-Null
foreach ($name in $files) {
    [IO.File]::Copy((Join-Path $src $name), (Join-Path $dst ($name -replace '\.source$','')), $false)
}
python -I -B "$dst/run_serial.py" --status
```

## 适用范围

常规队列可独立启动。手模专项会核对原工作树、程序、素材和脚本摘要，缺少这些本地输入时会拒绝核准，`test_stages.py` 也需要对应输入。归档不含运行票据、历史缓存、第三方模型、程序安装包或未验收工作树。峰值数字对应当时的机器及输入。
