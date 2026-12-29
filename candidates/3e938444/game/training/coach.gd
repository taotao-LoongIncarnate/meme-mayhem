extends RefCounted
## Pure observer. Retains scalar snapshots only, never writes to Duel.
const D = preload("res://combat/duel.gd")
enum Goal { MECHANIC, CONFIRM, FIRST, SECOND, COUNTER, NINTH, OFF }
const KEYS = ["A","D","W","S","J","K","L","I"]
const PAD = ["←","→","↑","↓","A","X","Y","B"]

var role := ""
var goal := Goal.MECHANIC
var history: Array[int] = []
var last_damage := -1
var total := 0
var hits := 0
var chip := false
var grouped := false
var done := false
var feedback := ""
var failed := false
var progress := 0
var _hp := 100
var _keys := 0
var _face := 1
var _old_move := ""
var _old_frame := 0
var _old_buffer := 0
var _old_stock := 0
var _old_vow := -1
var _old_oath := 0
var _old_timer := 0
var _old_stun := 0
var _old_locked := false
var _old_plate_hit := false
var _old_plate := 0
var _clock := 0
var _light_at := -1
var _heavy_at := -1
var _heavy_start_edge := -1
var _guard_wait := false
var _guarded_move := ""
# Tracks a real resource spend until contact, even while another lesson is shown.
var _committed := ""
var _late := false
var _distance_miss := false
var _start_seen := false
var _combo_hits := 0

func _snapshot(p, t):
	_hp = t.hp
	_keys = p.held
	_face = p.face
	_old_move = p.move
	_old_frame = p.frame
	_old_buffer = p.buffer
	_old_stock = p.stock
	_old_vow = p.vow
	_old_oath = p.oath
	_old_timer = p.timer
	_old_stun = p.stun
	_old_locked = t.locked
	_old_plate_hit = p.plate_hit
	_old_plate = p.plate

func reset(duel):
	var p = duel.fighters[0]
	if role != p.id and goal != Goal.OFF:
		goal = Goal.MECHANIC
	role = p.id
	history.clear()
	last_damage = -1
	total = 0
	hits = 0
	chip = false
	grouped = false
	_clock = 0
	_combo_hits = 0
	_committed = ""
	_snapshot(p, duel.fighters[1])
	_new_attempt()

func _new_attempt():
	done = false
	failed = false
	feedback = ""
	progress = 0
	_light_at = -1
	_heavy_at = -1
	_heavy_start_edge = -1
	_guard_wait = false
	_guarded_move = ""
	_late = false
	_start_seen = false

func toggle():
	goal = (int(goal) + 1) % (Goal.OFF + 1)
	if goal == Goal.NINTH and role == "oath":
		goal = Goal.OFF
	_new_attempt()
	# Only the next contact may score. Never inherit a combo or a guard.
	if goal == Goal.NINTH:
		if _committed == "ninth": _say("第九击已放，等命中或格挡")
		elif _old_stock == 9 and _old_timer > 0: _say("已留第九击，倒计时内只按技")
	elif goal == Goal.MECHANIC and role == "echo":
		if _committed == "release": _say("留击已放，等命中或格挡")
		elif _old_stock in [1,2]: _say("已留击，收招后松方向只按技")
		elif _old_stock == 9: _say("已留第九击，切到第九击课再放")
	elif goal == Goal.MECHANIC and role == "oath":
		if _committed == "break": _say("推掌已出，等命中或格挡")
		elif _old_vow >= 0 and _old_oath == 0:
			_say("蓄力已满，按重推掌" if _old_vow == 180 else "重誓生效，等收招后按重")

func sync_buttons(p):
	# The host clears held input on pause and device loss, outside Duel.tick.
	_keys = p.held
	_old_buffer = p.buffer

func _say(message: String, bad := false):
	if not done:
		feedback = message
		failed = bad

func _pass(message: String):
	_say(message)
	done = true

func _route() -> Array:
	if goal == Goal.CONFIRM:
		return ["light", "heavy" if role == "oath" else "upper"]
	if goal == Goal.FIRST:
		return ["light","light","heavy"] if role == "oath" else ["light","light","light","upper"]
	if goal == Goal.SECOND:
		return ["light","heavy","rush"] if role == "oath" else ["light","upper","rise"]
	return []

func title() -> String:
	match goal:
		Goal.MECHANIC: return "立誓反悔" if role == "oath" else "留击再放"
		Goal.CONFIRM: return "命中确认"
		Goal.FIRST: return "连段 01"
		Goal.SECOND: return "连段 02"
		Goal.COUNTER: return "挡后反打"
		Goal.NINTH: return "第九击"
	return ""

func command(pad := false) -> String:
	var j := "A" if pad else "J"
	var k := "X" if pad else "K"
	var l := "Y" if pad else "L"
	var fwd := ("→" if _face > 0 else "←") if pad else ("D" if _face > 0 else "A")
	match goal:
		Goal.MECHANIC:
			return l + "  →  " + k if role == "oath" else j + "  →  " + l + "  →  " + l
		Goal.CONFIRM: return j + " 命中  →  " + k
		Goal.FIRST: return (j + "  →  ").repeat(2 if role == "oath" else 3) + k
		Goal.SECOND:
			var end := fwd + "+" + l + ("+B" if pad else "+I") if role == "oath" else ("↓+Y" if pad else "S+L")
			return j + "  →  " + k + "  →  " + end
		Goal.NINTH: return k + "+" + l + "  →  八击后  " + l
		Goal.COUNTER: return "按住 B  →  挡住后  A" if pad else "按住 I  →  挡住后  J"
	return ""

func tip() -> String:
	if feedback != "": return feedback
	match goal:
		Goal.MECHANIC:
			return "松开方向只按技，等满 3 秒再按重" if role == "oath" else "轻击命中松方向，只按技留招"
		Goal.CONFIRM: return "轻击命中才接重，被挡就停手"
		Goal.SECOND: return "重击命中接前＋技＋防，消耗一格气" if role == "oath" else "上挑命中，立刻下＋技追击"
		Goal.NINTH: return "满气重＋技，留招后松方向只按技"
		Goal.COUNTER: return "切到连续重击靶，挡住后按轻击"
		Goal.FIRST: return "近身轻击，每次命中后松开再按"
	return ""

func inputs(pad := false) -> String:
	var tokens := PackedStringArray()
	var names := PAD if pad else KEYS
	for mask in history:
		var part := PackedStringArray()
		for bit in 8:
			if mask & (1 << bit): part.append(names[bit])
		tokens.append("+".join(part))
	while tokens.size() > 1 and "   ".join(tokens).length() > 22:
		tokens.remove_at(0)
	return "   ".join(tokens) if tokens.size() else "等待输入"

func _strike(p, amount: int, event_count: int):
	# Several impacts on one tick expose one HP delta. Never invent a split.
	chip = false
	grouped = event_count > 1
	last_damage = amount
	if p.combo == 1 or p.combo != _combo_hits + event_count:
		total = 0
	total += amount
	_combo_hits = p.combo
	hits = p.combo

func _route_hit(p, move: String):
	var route := _route()
	if route.is_empty(): return
	if p.combo == 1:
		if progress and move == route[progress] and _late:
			_say("按晚了，靶子已恢复。看到命中就接", true)
			progress = 0
			return
		progress = 0
		_late = false
	if p.combo != progress + 1 or move != route[progress]:
		progress = 0
		_say("招式顺序不同，近身从轻击重新开始", true)
		return
	if move == "rush" and not p.enhanced:
		progress = 0
		_say("普通突进。前＋技＋防要一起按", true)
		return
	if goal == Goal.CONFIRM and progress == 1 and _heavy_start_edge <= _light_at:
		progress = 0
		_say("重击按早了。先看到轻击命中，再按重", true)
		return
	progress += 1
	if progress == route.size():
		_pass("确认成功，命中后接重" if goal == Goal.CONFIRM else "%d 连击成功，合计 %d 伤害" % [hits,total])
		return
	if move == "light": _light_at = _clock
	var next := str(route[progress])
	_say("命中！接" + str({"light":"轻击","heavy":"重击","upper":"上挑","rush":"前＋技＋防","rise":"下＋技"}[next]))

func _hit(p, move: String):
	if goal == Goal.MECHANIC:
		if role == "oath":
			if move == "break" and _committed == move and p.power >= 3:
				_pass("反悔推掌命中，蓄力加成 +%d" % p.power)
			else: _say("先松方向只按技，再用重击反悔", true)
		elif move == "release" and _committed == move:
			_pass("留击释放命中")
		elif move == "light" or move == "upper":
			_say("命中！松开方向只按技留招")
		elif move == "seal" and p.stock == 1:
			_say("快击已留，收招后松方向只按技")
		else: _say("轻击命中只按技留招，再按技释放", true)
	elif goal == Goal.NINTH:
		if move == "ninth" and _committed == move:
			_pass("第九击命中")
		elif move == "super":
			_say("已留第九击，收招后 5 秒内只按技" if p.stock == 9 else "八击连打中，先松开重和技")
		else: _say("满气时同时按重＋技", true)
	else:
		_route_hit(p,move)

func _observe_mechanic(p, started: bool):
	if goal == Goal.MECHANIC and role == "oath":
		if p.vow >= 0 and _old_vow < 0:
			_say("重誓生效，等收招后按重" if p.oath == 0 else "誓言不同，松开方向只按技", p.oath != 0)
		if not failed and p.vow >= 0 and p.oath == 0 and _old_move == "vow" and p.move == "":
			_say("按重反悔，也可等满 3 秒再按")
		if p.vow == 180 and _old_vow < 180 and p.oath == 0: _say("蓄力已满，按重推掌")

	if role == "echo" and goal in [Goal.MECHANIC,Goal.NINTH]:
		if p.stock != _old_stock:
			if goal == Goal.NINTH and p.stock == 9: _say("已留第九击，收招后 5 秒内只按技")
			elif goal == Goal.MECHANIC and p.stock in [1,2]: _say("已留击，收招后松方向只按技")
		if goal == Goal.NINTH and started and p.move == "ninth":
			_say("第九击已放，等命中或格挡")
		if started and p.move == "super" and (_old_stock == 9 or _old_move == "ninth"):
			_say("重开大招，旧第九击作废。打完八击再留")
		elif _old_stock == 9 and p.stock == 0 and _old_timer == 1 and p.move != "ninth":
			_say("第九击已过期。收招后 5 秒内只按技",true)
	if goal == Goal.SECOND and progress == 2 and p.move == "vow" and p.frame == D.CHORD_FRAMES + 1:
		progress = 0
		_say("这次出了立誓。前＋技＋防要一起按",true)
	if goal == Goal.SECOND and progress == 2 and p.move == "bank" and p.stock:
		progress = 0
		_say("这次留了上挑。按下＋技才能接蒸汽",true)

func step(duel):
	var p = duel.fighters[0]
	var t = duel.fighters[1]
	var edge: int = p.held & ~_keys
	_clock += 1
	if edge:
		# Include held directions/modifiers on attack inputs, like Duel.command.
		history.append(p.held if edge & (D.ATTACK | D.GUARD) else edge)
		if history.size() > 5: history.pop_front()
		if edge & D.HEAVY: _heavy_at = _clock
	var dealt := 0
	var blocked := false
	var interrupted := false
	var defended := false
	var punish := false
	var cue := ""
	for e in duel.events:
		if e.i == 1:
			if e.kind == "hit":
				dealt += 1
				punish = e.text == "惩罚"
			if e.kind == "guard": blocked = true
		elif e.kind == "hit": interrupted = true
		elif e.kind == "guard" and e.text == "格挡": defended = true
		elif e.kind == "cue" and e.has("reason"):
			cue = D.ACTION_HINT.get(e.reason,"")
	var amount: int = maxi(0,_hp - t.hp)
	if dealt:
		_strike(p,amount,dealt + int(blocked))
	elif blocked:
		last_damage = amount
		chip = true
		grouped = false
		_combo_hits = 0
		hits = 0
		total = 0
	var started: bool = p.move != "" and p.frame == 0 and (p.move != _old_move or _old_frame != 0)
	# A late EX upgrade can restart frame zero of the same move after spending stock.
	if started and p.move != _old_move:
		_committed = ""
		if p.move == "ninth" and _old_stock == 9 and _old_timer > 0 and not p.stock:
			_committed = p.move
		elif p.move == "release" and _old_stock in [1,2] and not p.stock:
			_committed = p.move
		elif p.move == "break" and _old_vow >= 0 and _old_oath == 0 and p.power >= 3:
			_committed = p.move
	if goal != Goal.OFF and not done:
		if started:
			_start_seen = true
			_distance_miss = true
			if p.move in ["upper","heavy"]: _heavy_start_edge = _heavy_at
		if progress > 0 and edge & D.ATTACK:
			_late = not _old_locked
		_observe_mechanic(p,started)
		var plate: bool = p.plate_hit and (not _old_plate_hit or p.plate * _old_plate < 0)
		var move: String = p.move
		if duel.winner >= 0 and move == "": move = _old_move
		if blocked:
			_guard_wait = goal == Goal.CONFIRM and move == "light" and p.touched and not plate and not dealt
			progress = 0
			_say("轻击被挡，先停手" if _guard_wait else "被挡了，换站立靶再试",true)
			if _guard_wait and p.buffer > 0 and p.command & D.ATTACK:
				_guard_wait = false
				_say("被挡时已输入下一招。看清再接",true)
		elif dealt:
			_guard_wait = false
			if dealt > 1 or plate or interrupted:
				progress = 0
				_say("飞盘命中，不计入本课连段" if plate and dealt==1 and not interrupted else "同帧交锋，复位再试",true)
			elif goal == Goal.COUNTER:
				if move == "light" and punish and _guarded_move != "":
					_pass("反打成功，轻击抓到重击收招")
				elif _guarded_move != "" and move == "light":
					_say("轻击命中，但没有抓到收招",true)
				else: _say("先挡住重击，再用轻击反打",true)
				_guarded_move = ""
			else: _hit(p,move)
		elif interrupted:
			progress = 0
			_guard_wait = false
			_guarded_move = ""
			_say("挨打了。先按住防御，挡住再反击" if goal == Goal.COUNTER else "被击中，等对手收招再试",true)
		elif goal == Goal.COUNTER and defended and t.move in ["heavy","upper"]:
			_guarded_move = t.move
			_say("挡住了！防御硬直快结束时按轻")
		elif goal == Goal.COUNTER and _guarded_move != "" and t.move != _guarded_move:
			_guarded_move = ""
			_say("对手已收招，下次挡住后早点按轻",true)
		elif _guard_wait:
			if edge & D.ATTACK or p.buffer > 0 and p.command & D.ATTACK:
				_guard_wait = false
				_say("被挡后又按了攻击，先停手",true)
			elif p.move == "":
				_guard_wait = false
				_say("停手正确。换站立靶练命中接重")
		elif (_old_buffer == 1 and p.buffer == 0 and not started and not edge
				and (_old_stun > 0 or p.move != "" and not p.touched)
				and p.command & D.ATTACK and not (_old_timer == 1 and p.timer == 0)):
			_say("按早了，输入缓存耗尽。等硬直结束" if _old_stun > 0 else "按早了，输入缓存耗尽。松开再按",true)
		elif progress and _old_locked and not t.locked and duel.winner < 0:
			_say("连段已断，轻击命中后尽快接招",true)
		if p.move != "" and p.move not in D.PASSIVE and p.move not in ["slide","recall"] and not p.touched and _start_seen:
			var m: Array = D.MOVES[p.move]
			if p.frame >= m[0] and p.frame < m[0]+m[1]:
				_distance_miss = _distance_miss and (t.x-p.x)*p.face > m[3]+(.25 if p.enhanced else 0.0)
			if p.frame == m[0]+m[1] and _old_frame != p.frame and not blocked and not dealt:
				progress = 0
				_say("未命中，距离太远。靠近再试" if _distance_miss else "未命中，复位后看准再出招",true)
		# A plate can hit or turn on the same tick as an invalid second command.
		# Show the precise input correction after updating the actual HP delta.
		if role == "echo" and goal == Goal.MECHANIC:
			if p.plate > 0 and (_old_plate <= 0 or plate):
				_say("盘在外，按后＋技收回")
			elif p.plate < 0 and (_old_plate >= 0 or plate):
				_say("餐盘回程中，等收回再出盘")
			elif not p.plate and _old_plate != 0:
				_say("餐盘已收回，前＋技可再次出盘")
		if not cue.is_empty(): _say(cue,true)
	if p.move != _committed or p.touched: _committed = ""
	_snapshot(p,t)
