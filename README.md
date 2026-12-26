# 全明星大乱斗

## 山城夜市 Plus · 渲染修正版

[成果总览](成果总览.html) · [启动与键位指南](docs/demo/README.md) · [离线人物库](design/人物检索.html) · [角色交接看板](design/角色交接看板.md) · [本地保留清单](docs/本地保留清单.md)

本机在 Windows 64 位系统双击 `dist/Meme-Mayhem/Meme-Mayhem.exe`。当前版本 SHA-256 前缀为 `420b97faa539`。按 **Enter** 开始对战，**F3** 看演示，**F2** 切换画质。对战中按 **Esc** 暂停，选“返回选人”后可退出游戏。

**从 Git 恢复**　仓库保留可独立构建的 [Godot 4.8 工程](game/project.godot)。程序及回退包仅在本机保存。安装 Godot 4.8 标准版和同版导出模板后，可按[无头验证与构建步骤](game/TESTING.md)在新目录生成 Windows 单文件。可用 [发行清单](docs/demo/Plus-渲染核验清单.json)核对交付时的文件，换行及导出缓存可能影响重新构建的字节摘要。

**可玩范围**　山城夜市有誓约与回响两台机械测试人形。100 份文字提案中，4 件独立静态样稿通过统筹内部验收，未获用户确认，未接入可玩角色。人物原型授权待洽。

**性能边界**　默认流畅优先，启用垂直同步，渲染上限 60 FPS，物理逻辑每秒 60 步。源工程和发行包均通过无头对战。Intel UHD 在早期不限帧压力测试中出现过 3 次图形驱动超时。限帧后的实机稳定性、实际帧率、画面、声音和键盘手感仍待确认。详见[诊断摘要](docs/demo/核显超时诊断.md)。

## 人物与制作流程样例

这里存放人物设定、概念美术和角色制作流程样例。当前用 Relay 练习人串联 Blender 4.5 LTS、Python 3 和 Godot 4.8。`pipeline_demo/engine/` 用于独立检查 GLB 导入。可玩主场景在 `game/main.tscn`。

| 目录 | 分工与交接 |
| --- | --- |
| [design](design/) | 人物设定与索引，统一角色命名 |
| [art/concepts](art/concepts/) | 概念图、对应说明和来源 |
| [pipeline_demo/model](pipeline_demo/model/) | 模型源文件、关节定义、GLB 和预览 |
| [pipeline_demo/rig](pipeline_demo/rig/) | 从模型副本建立骨架和权重，交付绑定版及验证报告 |
| [pipeline_demo/motion](pipeline_demo/motion/) | 从绑定版副本制作动作，记录片段名与时长 |
| [pipeline_demo/engine](pipeline_demo/engine/) | 检查 GLB、蒙皮和动画导入 |
| [tooling](tooling/) | 环境检查、导出测试与工具说明 |

## 验证交接

在仓库根目录运行以下命令。需要 Python 3.9+ 和 Godot 4.8，必要时将环境变量 `GODOT4` 指向编辑器控制台程序。

```powershell
python pipeline_demo/engine/check_glb.py
python pipeline_demo/engine/check_glb.py pipeline_demo/rig/Relay_Rig.glb --require-rig
```

第一条检查内置样例，第二条检查绑定版。动作交接时换成动作 GLB，并追加 `--require-animation` 和实际片段名。重建前先读各目录说明，构建脚本可能覆盖同名交付物。

## 提交范围

- **保留**源文件、脚本、`.uid`、必要的导入设置、无凭据的导出预设。经过选定的演示 GLB、配套贴图、预览图和验证 JSON 随对应版本一起审查，即使能重新生成也可交付。
- **本机保留** Godot 的 `.godot/`、Blender 备份、Python 虚拟环境与缓存。运行副本放 `.runs/`，临时导出包放 `.exports/` 或系统临时目录，本机工具放仓库根目录的 `.local/`。凭据、私钥和安装包不要提交。
- **注意局部规则** [引擎目录的忽略文件](pipeline_demo/engine/.gitignore) 另行忽略 `*.glb.import`。如果要持久化正式资产的自定义导入设置，由引擎负责人先缩小该规则并验证。

多人同时工作时按[协作说明](CONTRIBUTING.md)划分目录、检查暂存区和使用独立工作树。
