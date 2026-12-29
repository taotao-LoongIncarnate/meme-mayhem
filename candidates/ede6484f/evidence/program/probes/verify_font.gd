extends SceneTree
const F = preload("res://fonts/ui_fonts.gd")
const O = preload("res://visual/overlay.gd")
const H = preload("res://ui/hud.gd")
const S = preload("res://settings/panel.gd")
const T = preload("res://training/feedback.gd")
const R = preload("res://after_round/recap.gd")
const D = preload("res://combat/duel.gd")
var n := 0
var failed := 0
var min_ratio := {}
var chars := ""
var checked := 0

func test(ok:bool, detail:String):
	n+=1
	if not ok:
		failed+=1
		push_error(detail)

func _initialize():
	if DisplayServer.get_name() != "headless":
		quit(2)
		return
	run.call_deferred()

func width(f:Font,s:String,px:int) -> float:
	return f.get_string_size(s,HORIZONTAL_ALIGNMENT_LEFT,-1,px).x

func fit(area:String,f:Font,s:String,px:int,budget:float,allowed:=1.0):
	var w := width(f,s,px)
	var ratio := minf(1.0,budget/maxf(w,1.0))
	test(w>0 and ratio+0.0001>=allowed,"%s %s width=%s budget=%s ratio=%.3f"%[area,s,w,budget,ratio])
	for ch in s: test(chars.contains(ch),"unlisted character "+ch)
	if not min_ratio.has(area) or w/budget>min_ratio[area][0]:
		min_ratio[area]=[w/budget,s,w,budget]
	checked+=1

# Read the actual static weight from the sfnt table. Godot names Bold as 700.
func weight(file:FontFile) -> int:
	var buffer:=StreamPeerBuffer.new()
	buffer.data_array=file.data
	buffer.big_endian=true
	buffer.seek(4)
	var count:=buffer.get_u16()
	for index in count:
		buffer.seek(12+16*index)
		if buffer.get_u32() != 0x4f532f32: continue
		buffer.seek(20+16*index)
		var offset:=buffer.get_u32()
		buffer.seek(offset+4)
		return buffer.get_u16()
	return -1

func run():
	chars=FileAccess.get_file_as_string("res://fonts/coverage.txt").trim_suffix("\n")
	test(chars.length()>=600,"incomplete coverage")
	var label:=Label.new()
	root.add_child(label)
	test(label.get_theme_font("font")==F.BODY,"project theme")
	label.free()
	for f in [F.BODY,F.BOLD,F.DISPLAY]:
		print("FACE ",f.resource_path," bytes=",f.data.size()," font=",f.get_font_name()," weight=",f.get_font_weight()," asc/des at 22=",f.get_ascent(22),"/",f.get_descent(22))
		test(f is FontFile and f.data.size()>90000 and not f.allow_system_fallback and f.fallbacks.is_empty(),"embedded only")
		test(not f.has_char(0x9f98),"out of set should be unavailable")
		for ch in chars:
			test(f.has_char(ch.unicode_at(0)),"no glyph "+ch)
		test(f.get_rids().size()==1,"unexpected fallback RID")
	test(weight(F.BODY)==500 and weight(F.BOLD)==750 and weight(F.DISPLAY)==900,"weights")
	var overlay=O.new()
	var hud=H.new()
	var settings=S.new()
	var training=T.new()
	test(overlay.bold==F.BOLD and overlay.normal==F.BODY and overlay.display==F.DISPLAY,"menu/recap wiring")
	test(hud._bold==F.BOLD and hud._display==F.DISPLAY,"HUD wiring")
	test(settings._font==F.BOLD and settings._digits==F.DISPLAY and training.font==F.BOLD,"settings/coach wiring")
	test(load("res://main.gd").can_instantiate(),"main")
	for i in 100:
		fit("clock",F.DISPLAY,"%02d"%i,68,98)
		fit("hp",F.DISPLAY,str(i+1),31,51,.88)
	for i in [1,2,3]:
		fit("round",F.BOLD,"第 %d 回合"%i,20,101)
		fit("meter",F.DISPLAY,str(i),42,39)
	for tag in ["1P","2P","CPU"]:
		fit("tag",F.DISPLAY,tag,24,46,.82)
		fit("menu badge",F.DISPLAY,tag,25,57)
	for role in ["oath","echo"]:
		var fighter:=D.Fighter.new(role,0)
		var room:=570.0-178.0-width(F.BOLD,fighter.label(),32)-22.0
		fit("name",F.BOLD,fighter.label(),32,113)
		for stock in [0,1,2,9]:
			for timer in [0,300]:
				for vow in [-1,180]:
					for plate in [-1,0,1]:
						fighter.stock=stock
						fighter.timer=timer
						fighter.vow=vow
						fighter.plate=plate
						var s:=fighter.info()
						test(hud._fit(s,22,room*1.24)==s,"truncated mechanic")
						fit("mechanic",F.BOLD,s,22,room,1.0/1.24)
	for s in ["开始对战","选择角色","操作与招式","退出游戏","立刻重赛","交换角色再战"]:
		fit("menu",F.BOLD,s,31,210)
	for s in ["‹   单人 vs CPU   ›","跟练 · 满气试招","‹   1P  誓约   ›"]:
		fit("menu value",F.BOLD,s,28,260)
	fit("seats",F.BOLD,"1P  手柄 16     2P  练习靶（手柄 15 待用）     键盘常开     F6 / LS 换席",22,752)
	fit("bottom",F.BOLD,"命中再接重    /    前＋重 近投    /    F1 招表    /    Esc 暂停",22,668)
	fit("options",F.DISPLAY,"100%",35,106)
	for s in S.LABELS: fit("options",F.BOLD,s,31,180)
	for lines in S.NOTES:
		for s in lines: fit("notes",F.BOLD,s,25,422)
	for slot in 2:
		for pad in [false,true]:
			for move in R.NAMES:
				var recap:=R.new()
				for i in 3: recap.observe({"kind":"hit","attack":move,"i":slot})
				var info:=recap.advice(1-slot,false,[0,1] if pad else [-1,-1])
				test(info.size()==2,"recap sample")
				fit("fact",F.BOLD,info[0],21,465)
				fit("advice",F.BOLD,info[1],24,465)
	training.host={"training":true,"mode":"fight","showing":false,"controls":{"seats":[-1,-1]},"dummy":0}
	training._has_controls=true
	training._has_dummy=true
	for role in ["oath","echo"]:
		training.coach.role=role
		for goal in (5 if role=="oath" else 6):
			training.coach.goal=goal
			for pad in [false,true]:
				training._pad=pad
				training.host.controls.seats[0]=0 if pad else -1
				for face in [-1,1]:
					training.coach._face=face
					training.coach.history.assign([16,32,2+64+128])
					for compact in [0,20]:
						training._compact_ticks=compact
						var rows:Array=training.rows()
						test(rows.size()==(5 if compact else 7),"lesson rows")
						for item in rows: fit("coach",F.BOLD,item[2],item[4],item[6],.78)
	for pad in [false,true]:
		for dummy in ["站立","反击","格挡","连续重击"]:
			var info=("RB "+dummy+"   LB 复位   RS 换人   Back 招表   LS 换课" if pad else "T "+dummy+"   R 复位   Tab 换人   F1 招表   F5 换课")
			fit("training strip",F.BOLD,info,20,580)
	for i in 2:
		for role in ["oath","echo"]:
			for pad in [false,true]:
				overlay.host={"cpu":false,"controls":{"seats":[0,1] if pad else [-1,-1]}}
				fit("selection",F.BODY,overlay.card_hint(i,role=="oath"),21,244)
	for s in ["2P 按 B 挡住第九击，只掉 2 点血","双方都能行动。等对手抢攻再揭盖"]:
		fit("F3",F.BOLD,s,24,492)
	for s in ["暂停已清空输入，继续后请重新按住方向与防御","↑ ↓ 选择     A 确认     B 返回     X 招表     Start 继续"]:
		fit("pause",F.BOLD,s,25,1350)
	var guide:=FileAccess.get_file_as_string("res://visual/overlay.gd").get_slice("func guide():",1).get_slice("func bars():",0)
	var rx:=RegEx.new()
	rx.compile("\\[\"([^\"]+)\",\"([^\"]+)\"")
	var rows=rx.search_all(guide.get_slice("match page:",1))
	test(rows.size()==24,"guide data source")
	for row in rows:
		fit("guide left",F.BOLD,row.get_string(1),28,252)
		var text:String=row.get_string(2)
		if text.begins_with("T / RB"): text+="F5 / LS 换课、隐藏、显示。"
		fit("guide right",F.BODY,text,25,1130)
	for title in ["操作入门","誓约   /   快递员的弹簧拳","回响   /   技师的延迟追击"]:
		fit("guide title",F.BOLD,title,50,650)
	for row in guide.split("\n"):
		if row.contains("txt(\"") and row.contains("800,858"):
			fit("guide footer",F.BOLD,row.get_slice("\"",1),22 if row.contains(",22,") else 23,1420)
	for area in min_ratio: print("LAYOUT ",area," ",min_ratio[area])
	overlay.free()
	hud.free()
	settings.free()
	training.free()
	print("RESULT glyphs=",chars.length()*3," layout=",checked," tests=",n," failures=",failed)
	quit(int(failed!=0))
