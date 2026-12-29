# 中文字体接线约定

候选资源从本目录 fonts/ 整体复制到 res://fonts/。接口已冻结，补丁覆盖 main.gd、ui/hud.gd、visual/overlay.gd、settings/panel.gd、training/feedback.gd。无需修改 Body 或输入。

```gdscript
const UiFonts = preload("res://fonts/ui_fonts.gd")
var normal: Font = UiFonts.BODY
var bold: Font = UiFonts.BOLD
var display: Font = UiFonts.DISPLAY
```

移除这些字段的 SystemFont 创建和 .font_names、.font_weight 设置。计时与数字强调用 DISPLAY，普通说明用 BODY，其他保持粗体 BOLD。项目 [gui] 设 theme/custom="res://fonts/game_theme.tres"。Windows 导出保留 all_resources 并在 include_filter 加 fonts/*.txt。首次复制后由隔离工程执行 Godot 4.8 --headless --import。最终以本目录的补丁、README 和摘要为准。
