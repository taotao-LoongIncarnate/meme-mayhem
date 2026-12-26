extends Control
const INK = Color("101027")
const PAPER = Color("fff6de")
const GOLD = Color("ffca47")
const RED = Color("ff604b")
const CYAN = Color("49ecff")
const MUTED = Color("b6c3dd")
var host
var bold := SystemFont.new()
var display := SystemFont.new()
var normal := SystemFont.new()
var tick := 0.0

func _ready():
	bold.font_names = PackedStringArray(["Microsoft YaHei","Noto Sans SC","DengXian"])
	bold.font_weight = 900
	display.font_names = PackedStringArray(["Impact","Arial Black","Microsoft YaHei"])
	display.font_weight = 900
	normal.font_names = bold.font_names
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

func _draw():
	match host.mode:
		"menu": menu()
		"guide": guide()
		"pause": panel(true)
		"result": victory()
		_:
			if not host.hud: bars()
			for f in host.duel.fighters:
				if f.warning != "" and host.mode=="fight" and not f.stun:
					var p: Vector2 = host.camera.unproject_position(Vector3(f.x,f.y+2.25,0))
					var x0 := clampf(p.x,100,1500)
					var y0 := maxf(225,p.y)
					box(x0-75,y0-37,150,45,GOLD,7)
					txt("！"+f.warning,x0,y0-4,26,INK,0.5)
				if f.combo >= 2:
					var x := 114 if f.index==0 else 1486
					txt(str(f.combo),x,316,102,GOLD,0.5,display,13)
					txt("连 击",x,356,28,PAPER,0.5,bold,9)
			if host.showing:
				demonstration()
			elif host.training:
				box(477,817,646,54,Color(INK,0.95),10)
				txt("练习  T "+host.DUMMIES[host.dummy]+"    R 满气复位    Tab 换人    F1 招表",800,854,23,GOLD,0.5)
			elif host.mode == "fight" and host.clock < 300:
				box(455,826,690,48,Color(INK,0.83),10)
				txt("命中再接重    /    前＋重 近投    /    F1 招表    /    Esc 暂停",800,859,23,PAPER,0.5)
	if host.mode in ["menu","pause"] or host.switch_timer>0:
		var x := 770 if host.mode=="menu" else 1233
		var y := 38 if host.mode in ["menu","pause"] else 161
		box(x,y,291,54,Color(INK,0.95),12)
		box(x,y,71,54,CYAN if host.fast else GOLD,12)
		txt("F2",x+42,y+39,32,INK,0.5,display)
		txt("画质   "+("流畅优先" if host.fast else "高画质"),x+184,y+36,24,PAPER,0.5)
	if host.muted: txt("静音  M",1572,877,22,PAPER,1,bold,6)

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
	txt("试验场",424,68,29,PAPER,0.5)
	draw_set_transform_matrix(Transform2D.IDENTITY)
	var first = host.duel.fighters[0]
	var second = host.duel.fighters[1]
	option(0,"开始对战","‹   单人 vs CPU   ›" if host.cpu else "‹   本地双人   ›",86,375,493)
	option(1,"选择角色","‹   1P  "+first.label()+"   ›",86,449,493)
	option(2,"电脑难度","‹   "+["新手","标准","挑战"][host.level]+"   ›" if host.cpu else "双人模式",86,523,493)
	option(3,"操作与招式","F1",86,597,493)
	option(4,"自由练习","满气试招",86,671,493)
	option(5,"退出游戏","",86,745,493)
	txt("↑ ↓ 选择     ← → 切换     Enter 确认",86,861,24,MUTED)
	box(1088,38,218,54,Color(INK,0.95),12)
	txt("F3   招式演示",1202,74,25,GOLD,0.5)
	box(1331,38,215,54,Color(INK,0.95),12)
	txt("Tab   换人",1444,74,25,PAPER,0.5)
	for f in [first,second]:
		var p: Vector2 = host.camera.unproject_position(Vector3(f.x,0,0))
		var oath: bool = f.id == "oath"
		var c := RED if oath else CYAN
		var tag := "1P" if f.index == 0 else ("CPU" if host.cpu else "2P")
		var cx := clampf(p.x,879,1386)
		box(cx-185,734,370,127,Color(INK,0.96),19)
		box(cx-167,731,370,6,c,2)
		box(cx-176,739,85,58,c,10)
		txt(tag,cx-128,781,34,INK,0.5,display)
		txt(f.label(),cx-73,782,36,PAPER)
		txt("蓄力反打" if oath else "延迟追击",cx+163,778,23,c,1)
		txt("L 立誓    等 3 秒    K 推掌" if oath else "J 命中    L 存招    L 释放",cx+3,837,23,PAPER,0.5)
		var beat: int = (host.pose_tick+(150 if not oath else 0))%300
		if beat<120:
			for i in (4 if oath else 9):
				var x := cx-147+i*(74 if oath else 33)
				box(x,851,66 if oath else 26,4,c if beat>i*(20 if oath else 9) else Color("373953"),1)
	txt("VS",1120,473,66,GOLD,0.5,display,12)

func demonstration():
	var frame: int = host.page_clock
	var echo: bool = host.swap
	var title := "回响   /   留住第九击" if echo else "誓约   /   首次反悔"
	var prompt := ""
	var input := ""
	if not echo:
		if frame<108:
			input = "L"
			prompt = "单按技能，公开承诺不用重击"
		elif frame<218:
			input = "等 3 秒"
			prompt = "看左上角，忍得越久，反悔越狠"
		else:
			input = "K"
			prompt = "推掌增伤并击飞。对手可提前按防"
	else:
		if frame<84:
			input = "K + L"
			prompt = "满气发动，打完八击先留一手"
		elif frame<214:
			input = "8 / 9"
			prompt = "双方都能行动。等对手抢攻再揭盖"
		else:
			input = "L  对  I"
			prompt = "第九击被挡住了！对手只掉 2 点血"
	box(440,661,720,144,Color(INK,0.97),18)
	box(453,661,720,5,CYAN if echo else RED,2)
	txt(title,482,708,27,CYAN if echo else RED)
	box(480,728,161,54,GOLD,9)
	txt(input,564,765,27,INK,0.5)
	txt(prompt,660,765,24)
	box(441,802,718*frame/330.0,4,GOLD,1)
	box(487,828,626,50,INK,10)
	txt("← → 换演示      Enter 亲自试招      Esc 返回",800,862,24,PAPER,0.5)

func victory():
	var f = host.duel.fighters[host.last_winner]
	var c := RED if f.id=="oath" else CYAN
	var who := "CPU" if f.cpu else str(f.index+1)+"P"
	box(-190,0,875,900,Color(INK,0.97),148)
	box(679,0,16,900,c,148)
	for i in 3: box(101+i*47,109,31,46,c,15)
	txt("MATCH   /   WINNER",278,149,36,GOLD,0,display)
	txt(who+"   "+f.label(),97,278,80,PAPER)
	txt("获 胜",95,401,100,c)
	txt("%d  -  %d"%host.wins,468,392,85,GOLD,0,display)
	for i in 3: option(i,["立刻重赛","交换角色再战","返回选人"][i],"",97,497+81*i,488)
	txt("↑ ↓ 选择      Enter 确认      Esc 返回",94,830,25,MUTED)

func panel(_pause: bool):
	box(0,0,1600,900,Color(INK,0.79))
	var title := "暂停对战"
	var items := ["继续练习" if host.training else "继续对战","操作与招式","复位满气" if host.training else "重新开局","返回选人"]
	txt(title,800,228,70,PAPER,0.5)
	if host.training: txt("自由练习",800,320,42,GOLD,0.5)
	else: txt("%d    /    %d" % host.wins,800,322,72,GOLD,0.5,display)
	for i in items.size(): option(i,items[i],"",551,382+77*i,490)
	txt("↑ ↓ 选择      Enter 确认      Esc 返回      M 静音",800,785,25,MUTED,0.5)

func guide():
	box(0,0,1600,900,Color(INK,0.988))
	var page: int = host.guide_page
	var names := ["操作入门","誓约   /   说到做不到","回响   /   最后一击先欠着"]
	var color := [GOLD,RED,CYAN][page] as Color
	txt(names[page],94,103,55,color)
	txt("←  →  翻页       %d / 3      Esc 返回"%(page+1),1506,94,27,PAPER,1)
	box(92,140,1416,2,Color("424961"))
	var rows := []
	match page:
		0:
			rows = [
				["1P    WASD","J  轻击        K  重击        L  技能        I  防御"],
				["2P    方向键","1  轻击        2  重击        3  技能        5  防御     （主键盘或小键盘）"],
				["移动与防守","上跳、下蹲。前后以对手方向为准。按住防御，蹲防下重扫腿，站防跳攻。"],
				["近投与拆投","贴身前＋重可破防。对方也按前＋重能拆投，或提前跳开。"],
				["连段","轻击命中再按下一招，被防就停。第三击起伤害递减，五击后保护脱身。"],
				["反击","退半步骗重招打空，前移接重击。挡住大招后趁对方收招出手。"],
				["用气","技＋防强化耗一格，重＋技大招耗三格。方向对应招式见后两页。"],
				["自由练习","T 切换站立、格挡、反击或重击靶，R 满气复位，Tab 换人。"]]
		1:
			rows = [
				["摆手与推掌","轻击最多连摆两下，重击推远。技能选一条誓言，换誓清零，最多等 3 秒。"],
				["单技  ·  不出重","按重反悔，增伤并击飞。前＋技立誓不前进，再点前突进，等得久冲得远。"],
				["后技  ·  不后退","再点后闪避反打。下＋技立誓不防御，再点防可在前 8 帧截击，空防有破绽。"],
				["一格强化","方向＋技＋防可直接使出对应反悔招。对手可假装靠近，骗出闪反或防反。"],
				["绝不放大招","重＋技后 5 秒内再按重＋技突进，越晚越痛。忍到底返两格。可挡或跳开。"],
				["连段  01","近身  轻 → 轻 → 重    /    每次闪光后再按。先立单技誓，最后推掌更重。"],
				["连段  02","近身  轻 → 重 → 前＋技＋防    /    一格突进追击。对方格挡时停手。"],
				["轻 → 重 → 单技","推开对方后立下重击誓言。第三步是为下次推掌蓄力，不计入连击。"]]
		2:
			rows = [
				["快击与上挑","轻击最多连敲三下，重击向上挑飞。单技命中存末击，或命中快击、上挑后按技留招。"],
				["单技  ·  揭盖","只存一招，再按单技释放。看见揭盖就防或跳，被挡或落空都会消耗。"],
				["前技  ·  滑盘","沿地面出盘，后＋技撤回再打一次。无盘不能撤，去回都能跳开或格挡。"],
				["下技  ·  蒸汽","对空拦截跳入，可被地面格挡。技能同时按防耗一格，强化伤害与起手。"],
				["八转留一","重＋技打八击。看 8/9 倒计时，5 秒内单技放第九击。可跳开，防住削血 2 点。"],
				["连段  01","近身  轻 → 轻 → 轻 → 重    /    按三次轻再上挑，格挡时停手。"],
				["连段  02","近身  轻 → 重 → 下＋技    /    上挑后立刻用蒸汽接住浮空。"],
				["轻 → 重 → 单技","上挑命中后存下末击，等对方抢攻再放。留手这一步不追加伤害。"]]
	for i in rows.size():
		var y := 204+i*78
		if i%2==0: box(90,y-42,1420,65,Color("1c1c38"))
		txt(rows[i][0],107,y,28,color)
		txt(rows[i][1],367,y,25,PAPER,0,normal)
	box(92,800,1416,2,Color("424961"))
	txt("每局 75 秒   ·   先赢两局获胜   ·   F1 招表   ·   Esc 暂停   ·   M 静音",800,858,24,MUTED,0.5)

func bars():
	for i in 2:
		var f = host.duel.fighters[i]
		var x := 62 if not i else 912
		var col := RED if f.id == "oath" else CYAN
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
