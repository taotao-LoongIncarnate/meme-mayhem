extends RefCounted

# Pure tick simulation. Positions in metres, all timing in 60 Hz frames.
const LEFT = 1
const RIGHT = 2
const UP = 4
const DOWN = 8
const LIGHT = 16
const HEAVY = 32
const SKILL = 64
const GUARD = 128
const ATTACK = LIGHT | HEAVY | SKILL
const CHORD_FRAMES = 2
const WALL = 5.5
const TIME = 60 * 75
# wind-up, active, recovery, range, damage, hit stun, push, height, advance
const MOVES = {
	"light":[5,3,10,1.47,5,17,0.13,1.24,0.13],
	"heavy":[11,4,19,1.87,11,20,0.46,1.29,0.28],
	"sweep":[9,4,18,1.91,8,18,0.45,0.36,0.12],
	"throw":[5,2,27,1.12,14,24,1.66,0.96,0.0],
	"slide":[7,1,19,0,7,16,0.52,0.37,0],
	"recall":[5,1,13,0,8,18,0.61,0.37,0],
	"evade":[14,4,21,2.33,9,20,0.84,1.15,-0.61],
	"parry":[1,7,19,0,0,0,0,0,0],
	"counter":[3,4,18,2.63,12,23,1.08,1.07,0.62],
	"pledge":[5,1,8,0,0,0,0,0,0],
	"bank":[3,1,7,0,0,0,0,0,0],
	"upper":[10,5,19,1.7,10,22,0.3,1.06,0.26],
	"rush":[9,5,22,1.56,9,19,0.63,1.05,1.58],
	"rise":[7,6,25,1.58,11,21,0.63,1.49,0.26],
	"vow":[5,1,8,0,0,0,0,0,0],
	"seal":[12,4,16,1.79,7,17,0.38,0.85,0.39],
	"break":[12,5,23,2.33,12,25,1.51,1.2,0.65],
	"release":[16,4,21,4.75,12,22,1.15,1.0,0.0],
	"ninth":[20,4,25,12.5,20,28,1.71,1.05,0.0],
	"super":[11,4,34,2.39,26,34,1.65,1.25,0.88],
	"air":[6,8,13,1.66,8,17,0.31,0.5,0.0],
}
const LABELS = {
	"release":"揭盖 · 末击","evade":"闪反","parry":"精准防御","counter":"防反","break":"推掌","slide":"滑盘","rise":"蒸汽","recall":"撤盘",
	"ninth":"第九击！","super":"决胜技","rush":"突进","throw":"近投"
}

const OATHS = ["重击","前进","后退","防御"]
const BREAKS = ["break","rush","evade","parry"]
const PASSIVE = ["","vow","pledge","bank","parry","slide","recall"]

class Fighter:
	var id: String
	var index: int
	var x: float
	var y := 0.0
	var vy := 0.0
	var push := 0.0
	var face: int
	var hp := 100
	var meter := 1.0
	var state := "idle"
	var move := ""
	var frame := 0
	var stun := 0
	var connected := false
	var touched := false
	var enhanced := false
	var power := 0
	var vow := -1
	var oath := 0
	# Only valid during a new vow's two startup ticks. Never a live oath.
	var previous_vow := -1
	var previous_oath := 0
	var timer := 0
	var stock := 0
	var plate := 0
	var plate_x := 0.0
	var plate_dir := 1
	var plate_hit := false
	var plate_ex := false
	var fresh := 0
	var lights := 0
	var safe := 0
	var combo := 0
	var combo_time := 0
	var invul := 0
	var flash := 0
	var buffer := 0
	var command := 0
	var held := 0
	var last := 0
	var air_spent := false
	var locked := false
	var chain := 0
	var walk_phase := 0.0
	var cpu := false
	var warning := ""

	func _init(kind: String, slot: int):
		id = kind
		index = slot
		face = 1 if slot == 0 else -1
		x = -2.05 * face

	func info() -> String:
		if id == "oath":
			if timer > 0: return "再按重＋技  %.1f 秒" % (ceilf(timer/6.0)/10.0)
			if vow < 0: return "只按技  或  前、后、下＋技 立誓"
			return "绝不%s  %.1f 秒  +%d" % [OATHS[oath],vow / 60.0, 3+int(vow / 30.0)]
		if stock == 9: return "8/9   %.1f 秒   /   只按技追击" % (ceilf(timer/6.0)/10.0)
		if stock: return ("上挑" if stock == 2 else "快击")+"已留   /   只按技放出"
		if plate > 0: return "餐盘在外   /   后＋技撤盘"
		if plate < 0: return "餐盘回程中"
		return "轻或重命中   /   只按技留招"

	func label() -> String:
		return "誓约" if id == "oath" else "回响"

	func duration() -> int:
		if move == "": return 1
		var m = MOVES[move]
		return m[0] + m[1] + m[2]

var fighters: Array[Fighter] = []
var events: Array = []
var freeze := 0
var remaining := TIME
var winner := -1 # -1 live, 0/1 victor, 2 draw
var barrage := 0
var striker := 0

func _init(swapped := false):
	fighters = [Fighter.new("echo" if swapped else "oath",0), Fighter.new("oath" if swapped else "echo",1)]

# Stable training reasons keep the observer independent from presentation copy.
const ACTION_HINT = {
	"need_meter":"大招需要三格气",
	"plate_missing":"无盘可撤 · 先按前＋技",
	"plate_out":"盘在外 · 后＋技收回",
	"plate_returning":"餐盘回程中",
}

func emit(kind: String, f: Fighter, label := "", force := 1.0):
	events.append({"kind":kind,"i":f.index,"text":label,"power":force,"move":f.move,"face":f.face})

func _action_hint(f: Fighter, reason: String):
	emit("cue",f,ACTION_HINT[reason])
	events.back()["reason"] = reason

func tick(a: int, b: int):
	events.clear()
	if winner != -1: return
	for f in fighters:
		var keys := a if f.index == 0 else b
		var pressed := keys & ~f.last
		if freeze>0 or barrage>0:
			if f.vow>=0 and not (keys & ATTACK): f.fresh |= pressed
		else: f.fresh |= pressed
		f.held = keys
		f.last = keys
		if pressed & (ATTACK | UP):
			f.command = keys
			f.buffer = 7
		elif pressed & GUARD and keys & SKILL and f.frame < CHORD_FRAMES and f.move in ["vow","slide","recall","rise","seal","release","ninth"] and not f.enhanced:
			f.command |= GUARD
			f.buffer = 1
	if freeze > 0:
		freeze -= 1
		return
	if barrage > 0:
		_continue_super()
	else:
		remaining -= 1
		# Facing and throw selection share the signed gap before either fighter moves.
		var gap := fighters[1].x-fighters[0].x
		for f in fighters:
			var countdown := f.timer>0 and f.move != "super"
			_step(f,gap if f.index==0 else -gap)
			f.fresh = 0
			if countdown and f.timer>0: _advance_timer(f)
		_separate()
		for f in fighters:
			_plate(f,fighters[1-f.index])
		# Snapshot both attempts before applying hits so simultaneous strikes trade.
		var first = _contact(fighters[0], fighters[1])
		var second = _contact(fighters[1], fighters[0])
		if first and second:
			if first.move == "throw" and second.move == "throw":
				for f in fighters:
					f.move = ""
					f.stun = 13
					f.state = "block"
					f.push = -f.face * 0.12
				emit("guard",fighters[0],"拆投")
				freeze = 5
			elif first.move == "throw": _hit(second)
			elif second.move == "throw": _hit(first)
			else:
				_hit(first,true)
				_hit(second,true)
		elif first: _hit(first)
		elif second: _hit(second)
	if barrage == 0 and (remaining <= 0 or fighters[0].hp <= 0 or fighters[1].hp <= 0):
		winner = 2 if fighters[0].hp == fighters[1].hp else int(fighters[1].hp > fighters[0].hp)
		for f in fighters:
			f.move = ""
			f.state = "win" if f.index == winner else "ko"
			f.frame = 0
		emit("end",fighters[0])

func _advance_timer(f: Fighter):
	# Adjudicate the command before the final tick expires. If locked out,
	# discard its queued version instead of turning it into a different move.
	f.timer -= 1
	if f.timer != 0: return
	if f.buffer and f.command & SKILL:
		f.buffer = 0
		if f.id == "echo": f.command = 0
	if f.id == "oath":
		f.meter = minf(3.0,f.meter + 2)
		emit("vow",f,"说到做到 · 返两格")
	else:
		f.stock = 0
		emit("cue",f,"第九击过期")

func _step(f: Fighter, gap: float):
	if f.vow >= 0: f.vow = mini(180,f.vow + 1)
	f.safe = maxi(0,f.safe-1)
	f.combo_time = maxi(0,f.combo_time-1)
	if not f.combo_time: f.combo = 0
	f.flash = maxi(0,f.flash-1)
	f.invul = maxi(0,f.invul-1)
	f.x += f.push
	f.push *= 0.83
	if f.y > 0 or f.vy > 0:
		f.vy -= 0.0067
		f.y = maxf(0,f.y + f.vy)
		if f.y == 0:
			f.air_spent = false
			f.vy = 0
			emit("land",f)
	if f.stun > 0:
		f.stun -= 1
		f.frame += 1
		f.buffer = maxi(0,f.buffer-1)
		if not f.stun:
			f.invul = 4
		return
	# The tick reducing stun to zero still consumed control. Unlock next tick,
	# exactly when held guard and buffered actions can become effective.
	f.locked = false
	if f.move != "":
		f.frame += 1
		if f.frame > CHORD_FRAMES: f.previous_vow = -1
		if f.frame >= f.duration():
			f.move = ""
			f.chain = 0
			f.lights = 0
	if f.move == "" and gap != 0.0: f.face = 1 if gap > 0.0 else -1
	var direction := int(bool(f.held & RIGHT)) - int(bool(f.held & LEFT))
	var crouch := bool(f.held & DOWN)
	var guarding := bool(f.held & GUARD)
	var dir_keys := [HEAVY,RIGHT if f.face>0 else LEFT,LEFT if f.face>0 else RIGHT,GUARD]
	if f.buffer > 0:
		f.buffer -= 1
		var cmd := f.command
		var forward := bool(cmd & dir_keys[1])
		var back := bool(cmd & dir_keys[2])
		var ex := bool(cmd & GUARD and cmd & SKILL and f.meter >= 1)
		var choice := ""
		var oath_id := 3 if cmd & DOWN else (1 if forward else (2 if back else 0))
		if cmd & ATTACK:
			if f.y > 0:
				if not f.air_spent: choice = "air"
			elif cmd & SKILL:
				if cmd & HEAVY and (f.meter >= 3.0 or f.timer>0 and f.id=="oath"):
					choice = "pledge" if f.id=="oath" and not f.timer else "super"
				elif cmd & HEAVY:
					f.buffer = 0
					_action_hint(f,"need_meter")
				elif f.id == "oath":
					if not f.timer:
						choice = BREAKS[oath_id] if ex else "vow"
				elif cmd & DOWN: choice = "rise"
				elif forward:
					if not f.plate: choice = "slide"
					else:
						f.buffer = 0
						_action_hint(f,"plate_out" if f.plate > 0 else "plate_returning")
				elif back:
					if f.plate > 0: choice = "recall"
					else:
						f.buffer = 0
						_action_hint(f,"plate_missing" if not f.plate else "plate_returning")
				elif f.stock: choice = "ninth" if f.stock == 9 else "release"
				elif f.connected and f.move in ["light","upper"]: choice = "bank"
				else: choice = "seal"
			elif cmd & HEAVY:
				if cmd & DOWN: choice = "sweep"
				elif forward and absf(gap) <= 1.10 and f.move == "": choice = "throw"
				elif f.vow >= 0 and f.oath == 0: choice = "break"
				else: choice = "heavy" if f.id=="oath" else "upper"
			else: choice = "light"
		elif cmd & UP and f.y == 0 and f.move == "":
			f.vy = 0.143
			f.y = 0.01
			f.buffer = 0
			emit("jump",f)
		if choice != "":
			var repeat_light := choice=="light" and f.lights < (2 if f.id=="oath" else 3)
			var cancel := f.connected and ((f.move == "light" and (repeat_light or choice in ["heavy","upper","break"])) or (f.move in ["light","heavy","upper"] and cmd & SKILL))
			if f.frame <= CHORD_FRAMES and f.move == "parry" and choice == "parry" and ex and not f.enhanced:
				# Guard fired the parry immediately. Upgrade in place: never extend its 8 ticks.
				f.buffer = 0
				f.enhanced = true
				_pay_enhancement(f)
			elif f.frame <= CHORD_FRAMES and f.move in ["heavy","upper","vow","slide","recall","rise","seal","release","ninth","throw","sweep","break"] and not f.enhanced:
				if choice in ["super","pledge"] or ex:
					if f.move == "vow" and choice in BREAKS and ex:
						# Resolve the completed chord against the oath at the first press.
						f.oath = f.previous_oath
						f.vow = f.previous_vow
					if f.move in ["release","ninth"]:
						# Re-entering an EX ninth needs no stock. Never restore an
						# already-consumed ninth when a late heavy completes a super.
						if f.move == "release": f.stock = f.power
						if ex: choice = f.move
					f.move = ""
			if f.move == "" or cancel:
				_start(f,choice,ex,cancel,oath_id)
	# Vows trigger on a fresh direction or guard press only, never on the held chord.
	if f.vow >= 0 and f.oath > 0 and f.y == 0 and not (f.held & ATTACK) and f.fresh & dir_keys[f.oath]:
		if f.move == "" or f.connected and f.move in ["light","heavy"]:
			_start(f,BREAKS[f.oath],false,f.move != "")
	if f.move != "":
		var m = MOVES[f.move]
		if f.frame < m[0]:
			var travel: float = m[8]
			if f.move == "rush": travel += f.power*0.11
			if f.move == "super" and f.id == "oath": travel += 1.52
			f.x += f.face * travel / m[0]
		if f.frame == m[0]:
			if f.move == "vow":
				f.vow = 0
				emit("vow",f,"绝不"+OATHS[f.oath])
			elif f.move == "bank":
				f.stock = f.power
				emit("vow",f,"末击已留")
			elif f.move == "slide":
				f.plate = 103
				f.plate_x = f.x + f.face*0.39
				f.plate_dir = f.face
				f.plate_hit = false
				f.plate_ex = f.enhanced
				emit("swing",f)
			elif f.move == "recall":
				if not f.plate: return
				f.plate = -42
				f.plate_hit = false
				f.plate_ex = f.enhanced
				emit("swing",f)
			elif f.move not in PASSIVE: emit("swing",f,"",0.7 if f.move == "light" else 1.15)
		if f.move == "air": f.x += direction * 0.045
		return
	f.frame += 1
	if f.y > 0:
		f.state = "jump"
		f.x += direction * 0.077
	elif guarding: f.state = "lowguard" if crouch else "guard"
	elif crouch: f.state = "crouch"
	elif direction:
		f.state = "walk"
		f.x += direction * (0.082 if direction == f.face else 0.059)
		f.walk_phase += direction * f.face * 0.24
	else: f.state = "idle"

func _start(f: Fighter, choice: String, ex: bool, cancel: bool, oath_id := 0):
	var bank_kind := 2 if f.move == "upper" else 1
	f.previous_vow = -1
	if choice == "vow":
		f.previous_oath = f.oath
		f.previous_vow = f.vow
		f.oath = oath_id
		f.vow = -1
	f.buffer = 0
	f.frame = 0
	f.chain = f.chain+1 if cancel else 0
	f.lights = (f.lights+1 if cancel else 1) if choice == "light" else 0
	f.move = choice
	f.state = choice
	f.touched = false
	f.connected = false
	f.power = 0
	f.enhanced = ex and f.meter >= 1 and choice not in ["super","pledge","vow","bank","air"]
	if choice == "air": f.air_spent = true
	if choice == "bank": f.power = bank_kind
	if choice in BREAKS:
		if f.vow >= 0 and BREAKS[f.oath]==choice:
			f.power = 3 + int(f.vow/30.0)
			f.vow = -1
			emit("cue",f,"反悔 · "+LABELS[choice])
	if choice in ["release","ninth"]:
		f.power = f.stock if choice == "release" else 0
		f.stock = 0
		if choice == "ninth": f.timer = 0
	if choice == "pledge":
		f.meter = 0
		f.vow = -1
		f.timer = 300
		emit("charge",f,"绝不放大招！",1.5)
	elif choice == "super":
		if f.id == "oath": f.power = int((300-f.timer)/20.0)
		else:
			f.meter = 0
			# Committing a new super replaces the prior timed reserve, even
			# on whiff or block. Only the eighth hit can award a fresh one.
			if f.stock == 9: f.stock = 0
		f.timer = 0
		freeze = 10
		emit("charge",f,"八转留一" if f.id == "echo" else "还是得放！",2.0)
	elif f.enhanced:
		_pay_enhancement(f)
	elif choice in ["release","ninth","throw"]:
		emit("cue",f,LABELS[choice])

func _pay_enhancement(f: Fighter):
	f.meter -= 1
	emit("charge",f,"强化 · 第九击！" if f.move=="ninth" else "强化",1.25)

func _plate(f: Fighter,t: Fighter):
	if f.plate == 0: return
	var returning := f.plate < 0
	if returning:
		f.plate_x = move_toward(f.plate_x,f.x,0.24)
		f.plate += 1
		if absf(f.plate_x-f.x)<0.12: f.plate = 0
	else:
		if f.plate>70: f.plate_x = clampf(f.plate_x+0.174*f.plate_dir,-WALL,WALL)
		f.plate -= 1
	if f.plate_hit or t.y>0.38 or absf(f.plate_x-t.x)>0.38 or _immune(t): return
	f.plate_hit = true
	_hit({"i":f.index,"move":"recall" if returning else "slide","block":t.state in ["lowguard","guard","block"],"ex":f.plate_ex,"power":0,"punish":false})

func _immune(t: Fighter) -> bool:
	return t.safe>0 or t.move == "evade" and t.frame<11 or t.move != "" and t.enhanced and t.frame <= 4 and t.move != "parry"

func _separate():
	var a = fighters[0]
	var b = fighters[1]
	a.x = clampf(a.x,-WALL,WALL)
	b.x = clampf(b.x,-WALL,WALL)
	if absf(a.y-b.y) > 1.04: return
	var left: Fighter = a if a.x < b.x else b
	var right: Fighter = b if a.x < b.x else a
	if right.x-left.x < 0.86:
		left.x = clampf((a.x+b.x-0.86)*0.5,-WALL,WALL-0.86)
		right.x = left.x + 0.86

func _contact(f: Fighter, target: Fighter) -> Dictionary:
	if f.move in PASSIVE or f.touched: return {}
	var m = MOVES[f.move]
	if f.frame < m[0] or f.frame >= m[0]+m[1]: return {}
	var dist := (target.x-f.x) * f.face
	if f.move != "ninth" and (dist < -0.04 or dist > m[3]+(0.25 if f.enhanced else 0.0)): return {}
	if f.move == "throw" and (target.y > 0 or target.stun or target.invul): return {}
	var low := target.state in ["crouch","lowguard","sweep"]
	var height: float = f.y+m[7]
	if f.move == "rise":
		if target.y>2.5: return {}
	elif height < target.y-0.09 or height > target.y+(1.08 if low else 2.09): return {}
	if _immune(target): return {}
	var block := target.state in ["guard","lowguard","block"] and f.move != "throw"
	if f.move == "sweep" and target.state == "guard": block = false
	if f.move == "air" and target.state == "lowguard": block = false
	return {"i":f.index,"move":f.move,"block":block,"ex":f.enhanced,"power":f.power,
		"punish":target.move != "" and target.frame >= MOVES[target.move][0]+MOVES[target.move][1]}

func _hit(hit: Dictionary, trade := false):
	var f := fighters[hit.i]
	var t := fighters[1-hit.i]
	var m = MOVES[hit.move]
	if hit.move not in ["slide","recall"]:
		f.touched = true
		f.connected = not hit.block
	if t.move=="parry" and t.frame <= 7 and hit.move != "throw":
		var stored := t.power
		var enhanced := t.enhanced
		_start(t,"counter",false,false)
		t.power = stored
		t.enhanced = enhanced
		t.safe = 6
		f.connected = false
		emit("guard",t,"抓到了！")
		freeze = 6
		return
	t.move = ""
	t.previous_vow = -1
	t.chain = 0
	t.frame = 0
	t.connected = false
	t.buffer = 0
	t.flash = 4
	var bonus := 5 if hit.ex else 0
	var damage: int = m[4]+hit.power+bonus
	if hit.move == "release" and hit.power==2: damage += 3
	if hit.block:
		t.state = "block"
		t.stun = 9 if hit.move == "light" else 13
		t.push = f.face * 0.064
		f.push = -f.face * 0.023
		t.hp = maxi(1,t.hp - (2 if damage >= 12 else 0))
		freeze = 4
		emit("guard",t,"格挡",0.8)
	else:
		t.state = "hit"
		t.stun = m[5]
		if hit.punish: damage += 3
		if hit.move == "seal" and not f.stock: f.stock = 1
		if hit.move == "super" and not trade:
			if f.id == "echo":
				barrage = 7
				damage = 4
			else:
				barrage = 2
				damage = 6+hit.power
			striker = f.index
			t.stun = 40
		t.push = f.face * float(m[6]) * 0.18
		if hit.move == "break": t.push *= 1.0+hit.power*0.1
		if hit.move in ["rise","throw","break","upper"] and t.y <= 0.05: t.vy = 0.077
		if hit.move == "release" and hit.power == 2: t.vy = 0.095
		f.combo = f.combo+1 if t.locked else 1
		t.locked = true
		if f.combo>2 and hit.move != "super":
			damage = maxi(2,roundi(damage*maxf(0.56,1.0-(f.combo-2)*0.13)))
		if f.combo >= 5 and hit.move != "super":
			t.safe = t.stun+10
			t.push = f.face*0.31
		f.combo_time = 54
		var hp_before := t.hp
		t.hp = maxi(0,t.hp-damage)
		freeze = maxi(freeze,4 if hit.move == "light" else (10 if damage >= 14 else 7))
		var caption := "惩罚" if hit.punish else ("破防" if hit.move == "throw" else ("末击已留" if hit.move == "seal" else ""))
		if hit.move == "ninth": caption = "是故意的！"
		emit("hit",t,caption,clampf(damage/10.0,0.65,2.0))
		# A plate may already have removed the last HP on this tick. Keep
		# the original contact event, but only credit actual damage to recap.
		if t.hp < hp_before:
			events.back()["attack"] = hit.move
			events.back()["punish"] = hit.punish
	if hit.move != "super" and not hit.ex:
		f.meter = minf(3.0,f.meter + (0.16 if hit.block else 0.35))
	t.meter = minf(3.0,t.meter + (0.13 if hit.block else 0.26))

func _continue_super():
	var f := fighters[striker]
	var t := fighters[1-striker]
	barrage -= 1
	f.combo += 1
	f.combo_time = 60
	var last := barrage == 0
	var damage := 2 if f.id == "echo" else (14 if last else 6)
	t.hp = maxi(0,t.hp-damage)
	t.flash = 4
	freeze = 10 if last else (3 if f.id == "echo" else 6)
	var caption := ""
	if last and f.id == "echo":
		f.stock = 9
		f.timer = 300
		f.frame = f.duration()-10
		t.stun = 10
		caption = "第九击已留"
	emit("hit",t,caption,1.9 if last else 0.88)
