# Godot 4 独立 GLB 检测

在本目录运行以下命令。依赖 Python 3.9+ 标准库和 Godot 4 编辑器。本机已安装 Windows x64 标准版，脚本自动查找用户目录下的 `AppData/Local/Programs/Godot/4.8-stable/Godot_v4.8-stable_win64_console.exe`。其他机器可用 `--godot` 指定完整路径，或设置 `GODOT4` 环境变量。

```powershell
python check_glb.py
python check_glb.py probe.glb --require-animation Lift
```

第一条执行内置自检。原创三棱柱应有 8 个三角面，尺寸为 1 × 1 × 0.5。脚本在 0、0.25、0.5 秒采样 Lift，检查 Y 坐标依次为 0、0.25、0。可通过 `python make_probe.py` 重新生成相同的测试物。

第二条展示通用检测。把 `probe.glb` 换为待检文件路径，可按需要追加 `--require-rig` 或 `--require-animation 动画名`。前者要求至少一个含权重的网格关联非空骨架和皮肤绑定，后者要求指定动画有轨道且时长大于零。刚性零件直接挂骨骼的模型可以省略蒙皮检查。

每次运行都将自包含的 GLB 复制到 `.runs/` 下独立的临时项目，调用 Godot 无界面编辑器导入，再实例化导入场景并读取数据。结束后自动清理临时项目。Godot 需要能写入当前用户的编辑器配置目录。仅检查可信的自包含文件，外置纹理和外部缓冲区不随文件复制。

这个项目设置场景动画导入为 60 FPS，并关闭根节点下 AnimationPlayer 的关键帧优化。可用 `--require-animation 片段名 --sample-bones 骨名1 骨名2` 采样只有一副骨架的文件。报告 `poses_60hz` 按 60 Hz 从零开始，依次给出世界位置 xyz 和四元数 xyzw。其他工程或其他节点路径需单独检查导入设置。

成功退出码为 0，报告输出到标准输出。导入报错、场景加载失败或断言不符会返回非零退出码。报告中的尺寸为场景初始状态的轴对齐包围盒尺寸，单位为 Godot 场景单位。结构检查不覆盖蒙皮变形质量、画面表现、出拳判定或对战逻辑。

本机安装包来自 [Godot 官方 4.8 稳定版发布页](https://github.com/godotengine/godot-builds/releases/tag/4.8-stable)，文件名为 `Godot_v4.8-stable_win64.exe.zip`，SHA-256 为 `a7e86c1dcbf8a1846f5f26c3d35a2bdd222459b5fc74c52f13f4422941e38001`。导入参数见 [Godot 命令行文档](https://docs.godotengine.org/en/stable/tutorials/editor/command_line_tutorial.html)。
