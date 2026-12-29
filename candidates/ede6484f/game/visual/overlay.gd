extends Control
const UiFonts = preload("res://fonts/ui_fonts.gd")
const Faces = preload("res://ui/portraits.gd")
const INK = Color("101027")
const PAPER = Color("fff6de")
const GOLD = Color("ffca47")
const RED = Color("ff7839")
const CYAN = Color("54f7e3")
const MUTED = Color("b6c3dd")
# Baselines with full CJK ascent and descent, shared with the layout regression.
const RESULT_WIN := 418
const RESULT_REASON := 479
const RESULT_TIP := 521
const RESULT_ACTIONS := 539
var host
var bold: Font = UiFonts.BOLD
var display: Font = UiFonts.DISPLAY
var normal: Font = UiFonts.BODY
var tick := 0.0

func _ready():
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	mouse_filter = Control.MOUSE_FILTER_IGNORE

func _process(dt):
	tick += dt

func box(x,y,w,h,c,slant=0):
	# Showcase progress and meter fills can start at exactly zero.
	if not is_finite(w) or not is_finite(h) or w < 0.05 or h < 0.05: return
	if slant==0: draw_rect(Rect2(x,y,w,h),c)
	else: draw_colored_polygon(PackedVector2Array([Vector2(x+slant,y),Vector2(x+w+slant,y),Vector2(x+w,y+h),Vector2(x,y+h)]),c)

func txt(s,x,y,sz,c=PAPER,align=0,font=bold,outline=0):
	var width := font.get_string_size(s,HORIZONTAL_ALIGNMENT_LEFT,-1,sz).x
	var at := Vector2(x-width*align,y)
	if outline: draw_string_outline(font,at,s,HORIZONTAL_ALIGNMENT_LEFT,-1,sz,outline,INK)
	draw_string(font,at,s,HORIZONTAL_ALIGNMENT_LEFT,-1,sz,c)

func option(index,caption,value,x,y,w):
	var on: bool = host.cursor == index
	box(x,y,w,63,GOLD if on else Color("292842"),12)
	if on: box(x-15,y,8,63,PAPER,12)
	txt(caption,x+29,y+43,31,INK if on else PAPER)
	txt(value,x+w-24,y+43,28,INK if on else MUTED,1)

func _pads() -> bool:
	return not host.controls.devices.is_empty()

func _seats(y: int):
	var text := "键盘双人可用   ·   接入手柄自动分配"
	if _pads():
		var p2: String = host._seat_text(1)
		if host.cpu or host.training:
			p2 = "CPU" if not host.training else "练习靶"
			if host.controls.seats[1] >= 0: p2 += "（%s 待用）" % host._seat_text(1)
		var can_swap: bool = host.controls.devices.size()>1 or not (host.cpu or host.training)
		var shortcut := "F6 / LS 换席" if can_swap else "双人可换席"
		text = "1P  %s     2P  %s     键盘常开     %s" % [host._seat_text(0),p2,shortcut]
	box(770 if y==147 else 413,y-37,773,48,Color(INK,0.96),8)
	txt(text,1160 if y==147 else 800,y,22,CYAN,0.5)

func warning_label(f) -> String:
	if host.mode!="fight" or host.training or host.showing or f.stun or f.move!="": return ""
	if not (host.auto or (f.index==1 and host.cpu)): return ""
	var brain = host.brains[f.index]
	if not brain.planned or brain.tell<=0: return ""
	# A forward heavy only becomes a throw if the target stays close enough.
	return "前＋重" if f.warning=="近投" else f.warning

func training_prompt() -> String:
	var dummy: String = host.DUMMIES[host.dummy]
	var text := "T "+dummy+"   R 复位   Tab 换人   F1 招表"
	if host.controls.seats[0]>=0: text = "RB "+dummy+"   LB 复位   RS 换人   Back 招表"
	if host.feedback: text += "   "+host.feedback.lesson_hint()
	return text

func card_hint(side: int, oath: bool) -> String:
	if side==1 and host.cpu:
		return "立誓蓄力  ·  重击反悔" if oath else "轻击命中  ·  留招再放"
	if host.controls.seats[side] >= 0:
		return "Y 立誓  等3秒  X 推掌" if oath else "A 命中  Y 留招  Y 放出"
	if side==1:
		return "3 立誓  等3秒  2 推掌" if oath else "1 命中  3 留招  3 放出"
	return "L 立誓  等3秒  K 推掌" if oath else "J 命中  L 留招  L 放出"

func _theme(f) -> Color:
	var other = host.duel.fighters[1-f.index]
	var lane := Faces.palette(f.id,other.id,f.index)
	return Faces.PALETTES[lane][1]

func _card(f):
	# Both cards stay below the 3D preview, independent of the idle pose.
	var right: bool = f.index == 1
	var accent := _theme(f)
	var x := 1157 if right else 710
	var center := 1288 if right else 952
	var tag := ("CPU" if host.cpu else "2P") if right else "1P"
	box(x,736,380,119,Color(INK,0.96),18)
	box(x+17,736,380,5,accent,1)
	box(x,852,380,3,Color(accent,0.7),1)
	Faces.paint(self,Rect2(1420 if right else 698,740,137,105),f.id,accent,right)
	box(center-109,753,57,36,accent,7)
	txt(tag,center-77,780,25,INK,0.5,display)
	txt(f.label(),center-37,784,36,PAPER)
	var alternate: bool = right and f.id == host.duel.fighters[0].id
	txt("异色" if alternate else Faces.job(f.id),center+113,780,21,accent,1)
	var hint := card_hint(f.index,f.id=="oath")
	txt(hint,center,828,21,PAPER,0.5,normal)

func _draw():
	match host.mode:
		"menu": menu()
		"guide": guide()
		"pause": panel(true)
		"result": victory()
		_:
			if not host.hud: bars()
			for f in host.duel.fighters:
				var warning := warning_label(f)
				if not warning.is_empty():
					var p: Vector2 = host.camera.unproject_position(Vector3(f.x,f.y+2.25,0))
					var x0 := clampf(p.x,100,1500)
					var y0 := maxf(225,p.y)
					box(x0-75,y0-37,150,45,GOLD,7)
					txt("！"+warning,x0,y0-4,26,INK,0.5)
				if f.combo >= 2:
					var x := 114 if f.index==0 else 1486
					txt(str(f.combo),x,316,102,GOLD,0.5,display,13)
					txt("连 击",x,356,28,PAPER,0.5,bold,9)
			if host.showing:
				demonstration()
			elif host.training:
				box(496,808,598,49,Color(INK,0.95),8)
				txt(training_prompt(),800,841,20,GOLD,0.5)
			elif host.mode == "fight" and host.clock < 300:
				box(452,817,686,43,Color(INK,0.87),10)
				var hint := "A 轻   X 重   Y 技   B 防     Back 招表   Start 暂停" if _pads() else "命中再接重    /    前＋重 近投    /    F1 招表    /    Esc 暂停"
				if host.cpu and host.level==2 and host.clock>=150:
					hint = "挑战电脑会应对连扫，诱它跳起后站防或对空"
				txt(hint,800,847,22,PAPER,0.5)
	if host.mode in ["menu","pause"]:
		_seats(147 if host.mode=="menu" else 717)
		if host.settings_panel:
			var sx := 573 if host.mode=="menu" else 144
			box(sx,38,171,54,INK,8)
			txt("F4 / RB 设置" if _pads() else "F4 设置",sx+89,74,23,PAPER,0.5)
	if host.input_timer > 0 and not host.showing:
		var y := 201 if host.mode=="menu" else 118
		box(895 if host.mode=="menu" else 535,y-34,530,46,INK,8)
		txt(host.input_notice,1160 if host.mode=="menu" else 800,y,23,GOLD,0.5)
	if host.mode in ["menu","pause"] or host.switch_timer>0:
		var x := 770 if host.mode=="menu" else 1233
		var y := 38 if host.mode in ["menu","pause"] else 161
		box(x,y,291,54,Color(INK,0.95),12)
		box(x,y,71,54,CYAN if host.fast else GOLD,12)
		txt("F2",x+42,y+39,32,INK,0.5,display)
		txt("画质   "+("流畅优先" if host.fast else "高画质"),x+184,y+36,24,PAPER,0.5)
	if host.muted:
		txt("静音  M",1572,885,20,PAPER,1,bold,3)

func menu():
	box(-220,0,848,900,Color("101027"),148)
	for i in 31:
		var y := 13+i*29
		box(-122,y,790-y*0.15,1,Color("21213b"),3)
	for i in 3: box(453+i*42,0,28,344,Color("22213d"),68)
	box(-100,280,612,20,Color("cc2944"),86)
	box(-100,308,530,5,RED,38)
	box(615,0,5,900,RED,148)
	box(629,0,2,900,Color(GOLD,0.72),148)
	box(90,77,88,11,RED,3)
	txt("NIGHT MARKET   /   01",195,94,24,GOLD,0,display)
	draw_set_transform_matrix(Transform2D(Vector2(1,0),Vector2(-0.17,1),Vector2(108,220)))
	txt("全明星",4,7,104,Color("593451"))
	txt("全明星",0,0,104)
	txt("大乱斗",7,120,116,RED)
	txt("大乱斗",0,112,116,GOLD)
	box(365,31,116,52,RED,5)
	txt("夜市篇",424,68,29,PAPER,0.5)
	draw_set_transform_matrix(Transform2D.IDENTITY)
	var first = host.duel.fighters[0]
	var second = host.duel.fighters[1]
	option(0,"开始对战","‹   单人 vs CPU   ›" if host.cpu else "‹   本地双人   ›",86,375,493)
	option(1,"选择角色","‹   1P  "+first.label()+"   ›",86,449,493)
	option(2,"电脑难度","‹   "+["新手","标准","挑战"][host.level]+"   ›" if host.cpu else "双人模式",86,523,493)
	option(3,"操作与招式","F1 / X" if _pads() else "F1",86,597,493)
	option(4,"自由练习","跟练 · 满气试招" if host.feedback else "满气试招",86,671,493)
	option(5,"退出游戏","",86,745,493)
	txt("↑ ↓ 选择   ← → 切换   A 确认   X 招表" if _pads() else "↑ ↓ 选择     ← → 切换     Enter 确认",86,861,24,MUTED)
	box(1088,38,218,54,Color(INK,0.95),12)
	txt("F3 / Y   演示" if _pads() else "F3   招式演示",1202,74,25,GOLD,0.5)
	box(1331,38,215,54,Color(INK,0.95),12)
	txt("Tab / LB 换人" if _pads() else "Tab   换人",1444,74,25,PAPER,0.5)
	_card(first)
	_card(second)
	txt("VS",1120,808,43,GOLD,0.5,display,6)

func demo_reserve() -> Array:
	var d = host.duel
	if d.fighters[0].stock!=9:
		return ["K + L","满气发动，打完八击先留一手"]
	for f in d.fighters:
		if d.freeze or d.barrage or f.move!="" or f.stun or f.locked:
			return ["8 / 9","第九击已留，等收招和硬直结束"]
	return ["8 / 9","双方都能行动。等对手抢攻再揭盖"]

func demo_block() -> Array:
	var key := "Y" if host.controls.seats[0]>=0 else "L"
	var guard := "B" if host.controls.seats[1]>=0 else "5"
	var prompt := "2P 按 "+guard+" 防御第九击"
	if host.demo_blocked: prompt = "2P 按 "+guard+" 挡住第九击，只掉 2 点血"
	return ["1P  "+key,prompt]

func demonstration():
	var frame: int = host.page_clock
	var echo: bool = host.swap
	var title := "回响   /   留住第九击" if echo else "誓约   /   首次反悔"
	var prompt := ""
	var input := ""
	if not echo:
		if frame<108:
			input = "L"
			prompt = "松开方向，只按技能立下重击誓言"
		elif frame<218:
			input = "等 3 秒"
			prompt = "看左上角，忍得越久，反悔越狠"
		else:
			input = "K"
			prompt = "推掌增伤并击飞。对手可提前按防"
	else:
		var example := demo_reserve() if frame<214 else demo_block()
		input = example[0]
		prompt = example[1]
	box(440,661,720,144,Color(INK,0.97),18)
	box(453,661,720,5,CYAN if echo else RED,2)
	txt(title,482,708,27,CYAN if echo else RED)
	box(480,728,161,54,GOLD,9)
	if host.controls.seats[0]>=0 and not (echo and frame>=214):
		input = input.replace("L","Y").replace("K","X")
	txt(input,564,765,27,INK,0.5)
	txt(prompt,660,765,24)
	box(441,802,718*frame/330.0,4,GOLD,1)
	box(487,828,626,50,INK,10)
	txt("← → 换演示     A 亲自试招     B 返回" if _pads() else "← → 换演示      Enter 亲自试招      Esc 返回",800,862,24,PAPER,0.5)

func victory():
	var f = host.duel.fighters[host.last_winner]
	var c := _theme(f)
	var who := "CPU" if f.cpu else str(f.index+1)+"P"
	box(-190,0,875,900,Color(INK,0.97),148)
	box(679,0,16,900,c,148)
	for i in 3: box(101+i*47,109,31,46,c,15)
	txt("MATCH   /   WINNER",278,149,36,GOLD,0,display)
	txt(who+"   "+f.label(),97,265,80,PAPER)
	txt("获 胜",95,RESULT_WIN,100,c)
	txt("%d  -  %d"%host.wins,468,409,85,GOLD,0,display)
	var note: Array = host.recap.advice(host.last_winner, host.cpu, host.controls.seats)
	if not note.is_empty():
		box(97,RESULT_REASON-21,5,70,GOLD)
		txt(note[0],117,RESULT_REASON,21,GOLD)
		txt(note[1],117,RESULT_TIP,24,PAPER)
	for i in 3: option(i,["立刻重赛","交换角色再战","返回选人"][i],"",97,RESULT_ACTIONS+81*i,488)
	txt("↑ ↓ 选择     A 确认     B 返回" if _pads() else "↑ ↓ 选择      Enter 确认      Esc 返回",94,830,25,MUTED)

func panel(_pause: bool):
	box(0,0,1600,900,Color(INK,0.79))
	var title := "暂停对战"
	var items := ["继续练习" if host.training else "继续对战","操作与招式","复位满气" if host.training else "重新开局","返回选人"]
	txt(title,800,228,70,PAPER,0.5)
	txt("暂停已清空输入，继续后请重新按住方向与防御",800,835,21,CYAN,0.5)
	if host.cpu and host.level==2 and not host.training: txt("连续轻击可能被扫腿，停手蹲防或跳开。连续扫腿可能被跳攻，试试站防或对空。",800,874,20,GOLD,0.5)
	if host.training: txt("自由练习",800,320,42,GOLD,0.5)
	else: txt("%d    /    %d" % host.wins,800,322,72,GOLD,0.5,display)
	for i in items.size(): option(i,items[i],"",551,382+77*i,490)
	txt("↑ ↓ 选择     A 确认     B 返回     X 招表     Start 继续" if _pads() else "↑ ↓ 选择      Enter 确认      Esc 返回      M 静音",800,785,25,MUTED,0.5)

func guide():
	box(0,0,1600,900,Color(INK,0.988))
	var page: int = host.guide_page
	var names := ["操作入门","誓约   /   快递员的弹簧拳","回响   /   技师的延迟追击"]
	var color := [GOLD,RED,CYAN][page] as Color
	if page:
		Faces.paint(self,Rect2(98,21,128,98),"oath" if page==1 else "echo",color)
	txt(names[page],250 if page else 94,100,50,color)
	txt("←  →  翻页       %d / 3      Esc / B 返回"%(page+1),1506,94,27,PAPER,1)
	box(92,140,1416,2,Color("424961"))
	var rows := []
	match page:
		0:
			rows = [
				["1P    WASD","J  轻击        K  重击        L  技能        I  防御"],
				["2P    方向键","1  轻击        2  重击        3  技能        5  防御     （主键盘或小键盘）"],
				["移动与防守","上跳下蹲，前指面朝方向。下＋重扫腿。下＋防御挡扫腿，站防挡跳攻。"],
				["近投与拆投","贴身前＋重抓投，同时前＋重拆投，也可提前跳开。"],
				["连段","轻击命中再按下一招，被防就停。普通连段第三击起伤害递减，五击后保护脱身。"],
				["反击","退半步骗重招打空，前移接重击。挡住大招后趁对方收招出手。"],
				["组合与用气","＋ 表示同时按。技＋防强化耗一格，重＋技耗三格。按住首键，两帧内可补齐。"],
				["自由练习","T / RB 换靶，R / LB 复位，Tab / RS 换人。" + ("F5 / LS 换课、隐藏、显示。" if host.feedback else "")]]
		1:
			rows = [
				["摆手与推掌","轻击最多连摆两下，重击把人打远。立誓后最多蓄力 3 秒，换誓重新蓄力。"],
				["只按技 / 前＋技","松开方向只按技，立誓不出重，再按重反悔。前＋技立誓不前进，松开再点前突进。"],
				["后＋技 / 下＋技","后＋技立誓不后退，再点后闪反。下＋技立誓不防，再点防可在前 8 帧截击。"],
				["一格强化","技＋防直接推掌，同时按前、后、下分别突进、闪反、防反。对手可骗空反击。"],
				["绝不放大招","重＋技后 5 秒内再按重＋技突进，越晚越痛。忍到底返两格。可挡或跳开。"],
				["连段  01","近身  轻 → 轻 → 重    /    默认接重击。先立重击誓言，末击改为推掌。"],
				["连段  02","近身  轻 → 重 → 前＋技＋防    /    一格突进追击。对方格挡时停手。"],
				["轻 → 重 → 只按技","重击命中后松开方向，只按技立重击誓言。第三步不计入连击。"]]
		2:
			rows = [
				["快击与上挑","轻击最多三下，重击上挑。松开方向只按技，命中存快击。也可在轻或重命中后存招。"],
				["只按技  ·  揭盖","平板只留一招。松开方向再按技，出掌放出留招。被挡或打空都会消耗。"],
				["前＋技  ·  滑盘","沿地面出盘，盘在外时按后＋技收回再打一次。去回都能跳开或格挡。"],
				["下＋技  ·  蒸汽","对空拦截跳入，可被地面格挡。下＋技＋防消耗一格气强化。"],
				["八转留一","重＋技打满八击，收招后 5 秒内只按技放第九击。可跳，防削 2。重开大招旧第九击作废。"],
				["连段  01","近身  轻 → 轻 → 轻 → 重    /    按三次轻再上挑，格挡时停手。"],
				["连段  02","近身  轻 → 重 → 下＋技    /    上挑后立刻用蒸汽接住浮空。"],
				["轻 → 重 → 只按技","上挑命中后松开方向，只按技存上挑。等对手出招再放，存招本身不追加伤害。"]]
	for i in rows.size():
		var y := 204+i*78
		if i%2==0: box(90,y-42,1420,65,Color("1c1c38"))
		txt(rows[i][0],107,y,28,color)
		txt(rows[i][1],367,y,25,PAPER,0,normal)
	box(92,800,1416,2,Color("424961"))
	if page == 0:
		txt("十字键 / 左摇杆移动     A（下）轻击    X（左）重击    Y（上）技能    B（右）防御     Start 暂停    Back 招表    LS 菜单换席",800,858,22,CYAN,0.5)
	else:
		txt("每回合 75 秒，先赢两回合    ·    越顶当拍不转身，收招后才能转向    ·    只按技时松开方向    ·    ＋ 同时按    → 依次按",800,858,23,MUTED,0.5)

func bars():
	for i in 2:
		var f = host.duel.fighters[i]
		var x := 62 if not i else 912
		var col := _theme(f)
		box(x,61,625,47,INK,9)
		var w: float = 609*f.hp/100.0
		if w>0: box(x+8+(609-w if i else 0),68,w,32,col,8)
		var at := 67 if i==0 else 1536
		txt(("CPU" if f.cpu else "%dP"%(i+1))+"    "+f.label(),at,51,31,PAPER,i,bold,7)
		txt(f.info(),at,148,24,PAPER,i,bold,7)
		for j in 2:
			box(619-j*40 if i==0 else 946+j*40,28,30,17,GOLD if host.wins[i]>j else INK,6)
		for j in 3:
			var m := 62+j*117 if i==0 else 1426-j*117
			box(m,823,114,30,INK,9)
			var fill := clampf(f.meter-j,0,1)*103
			if fill>0: box(m+5+(103-fill if i else 0),829,fill,18,GOLD if f.meter==3 else col,5)
		txt("气   %d"%int(f.meter),at,808,24,PAPER,i,bold,6)
	box(720,0,153,126,INK,10)
	txt(str(ceili(host.duel.remaining/60.0)),800,84,76,PAPER,0.5,display)
	txt("R  %d"%host.round_id,800,115,23,GOLD,0.5)
	if host.banner != "": txt(host.banner,800,401,104,GOLD,0.5,bold,20)
