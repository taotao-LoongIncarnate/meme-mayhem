extends Node3D
# Temporary main.gd in a fonts-only project. This does not instantiate the fighter game.
const F = preload("res://fonts/ui_fonts.gd")
func _ready():
	var bad := 0
	var count := 0
	var chars := FileAccess.get_file_as_string("res://fonts/coverage.txt").trim_suffix("\n")
	var label := Label.new()
	add_child(label)
	if label.get_theme_font("font")!=F.BODY: bad+=1
	if FileAccess.get_sha256("res://fonts/OFL.txt")!="1c05c68c34f9708415aada51f17e1b0092d2cea709bf4a94cd38114f9e73d7d9": bad+=1
	if not FileAccess.file_exists("res://fonts/NOTICE.txt"): bad+=1
	for f in [F.BODY,F.BOLD,F.DISPLAY]:
		if not f is FontFile or f.allow_system_fallback or not f.fallbacks.is_empty(): bad+=1
		for ch in chars:
			if not f.has_char(ch.unicode_at(0)): bad+=1
			count+=1
		print(f.get_font_name()," bytes=",f.data.size()," glyphs=",chars.length())
	if chars.length()<600: bad+=1
	print("PACK glyph checks=",count," errors=",bad)
	get_tree().quit(int(bad!=0))
