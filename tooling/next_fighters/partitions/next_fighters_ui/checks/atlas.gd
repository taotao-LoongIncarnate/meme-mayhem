extends SceneTree
# Exact source texels only. No scaling, repainting, labels or backdrop synthesis.
func _initialize():
	var args := OS.get_cmdline_user_args()
	if args.size()!=2:
		quit(2)
		return
	var sheet := Image.create(672,258,false,Image.FORMAT_RGBA8)
	var sources := []
	for i in 2:
		var name := ["oath.png","echo.png"][i] as String
		var raw := Image.load_from_file(args[0].path_join(name))
		if not raw or raw.get_size()!=[Vector2i(1791,878),Vector2i(1774,887)][i]:
			printerr("Check sheet dimensions: ",name," ",raw.get_size() if raw else "missing")
			quit(1)
			return
		raw.convert(Image.FORMAT_RGBA8)
		var rect := Rect2i([Vector2i(1428,40),Vector2i(1350,48)][i],Vector2i(336,258))
		sources.append(raw.get_region(rect).get_data())
		sheet.blit_rect(raw,rect,Vector2i(i*336,0))
		print(name," ",rect," ",FileAccess.get_sha256(args[0].path_join(name)))
	if sheet.save_png(args[1])!=OK:
		quit(1)
		return
	var test := Image.load_from_file(args[1])
	test.convert(Image.FORMAT_RGBA8)
	for i in 2:
		if sources[i]!=test.get_region(Rect2i(i*336,0,336,258)).get_data():
			quit(1)
			return
	print("PASS lossless atlas ",FileAccess.get_sha256(args[1]))
	quit()
