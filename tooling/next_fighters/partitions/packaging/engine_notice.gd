extends SceneTree

func _initialize():
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy":
		quit(3)
		return
	var file=FileAccess.open(OS.get_cmdline_user_args()[0],FileAccess.WRITE)
	if not file:
		quit(4)
		return
	file.store_line("Godot Engine 4.8 — https://godotengine.org/license/")
	file.store_line(Engine.get_license_text())
	var licenses=Engine.get_license_info()
	var copyright_entries=Engine.get_copyright_info()
	for item in copyright_entries:
		file.store_line("\n"+item.name)
		for segment in item.parts:
			file.store_line("  "+segment.license)
			for line in segment.copyright:
				file.store_line("  "+line)
	for key in licenses:
		file.store_line("\n"+key+"\n"+licenses[key])
	file.close()
	print("ENGINE_NOTICES ",copyright_entries.size()," components ",licenses.size()," texts")
	quit(0)
