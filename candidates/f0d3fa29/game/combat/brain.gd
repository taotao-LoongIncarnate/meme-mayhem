extends RefCounted
const D = preload("res://combat/duel.gd")
var rng := RandomNumberGenerator.new()
var level: int
var wait := 0
var intent := 0
var reset := 0
var planned := 0
var tell := 0
var previous := 0
var seen := ""
var pressure := 0
var respect := 0
var linked := ""
var old_threat := ""

# Challenge only. Units are active simulation ticks, not wall time.
const SWEEP_MEMORY = 90
const REPLY_COOLDOWN = 80
const HOP_READ_FRAME = 5
var sweep_memory := 0
var repeated_sweep := false
var jump_reply := false
var reply_cooldown := 0

# Read a run of short high attacks from visible starts. Count active ticks
# only, so one multi-hit move or hitstop cannot establish a rhythm.
const FAST_WINDOW = 32
const READ_DELAY = 8
const TURN_COOLDOWN = 52
var fast_memory := 0
var fast_age := -1
var turn_cooldown := 0

# Only observe completed simulation ticks, never this tick's opponent input.
func _observe(t):
	sweep_memory = maxi(0,sweep_memory-1)
	reply_cooldown = maxi(0,reply_cooldown-1)
	turn_cooldown = maxi(0,turn_cooldown-1)
	fast_memory = maxi(0,fast_memory-1)
	if not fast_memory: fast_age = -1
	elif fast_age >= 0: fast_age += 1
	if t.move == "" or t.frame != 0: return
	var m = D.MOVES[t.move]
	if t.y == 0 and m[0] <= D.MOVES["light"][0] and m[7] > 1.08 and m[3] > 0:
		if fast_memory and fast_age < 0: fast_age = 0
		fast_memory = FAST_WINDOW
	else:
		fast_memory = 0
		fast_age = -1
	# Back-to-back starts may not pass through idle. A hitstop or additional
	# impact of the same move is not a new startup.
	old_threat = ""
	repeated_sweep = t.move == "sweep" and sweep_memory > 0
	sweep_memory = SWEEP_MEMORY if t.move == "sweep" else 0

func _init(difficulty: int, seed_value: int):
	level = difficulty
	rng.seed = seed_value

func chance(prob: float) -> bool:
	return rng.randf() < prob

# Commit to a normal input. A delayed jump, block or change of spacing can bait it.
func _contest(f, dist: float, away: int) -> int:
	var sweep = D.MOVES["sweep"]
	if fast_age < READ_DELAY or turn_cooldown or dist > sweep[3]+sweep[8]: return 0
	turn_cooldown = TURN_COOLDOWN
	if not chance(0.8): return 0
	wait = 0
	intent = 0
	respect = 0
	reset = 0
	var jab = D.MOVES["light"]
	if dist <= jab[3]+jab[8]:
		if f.state == "block" or chance(0.18): return D.LIGHT
	elif absf(f.x) < D.WALL-0.4 and chance(0.18):
		wait = 4
		intent = away
		return away
	return D.DOWN | D.HEAVY

func choose(game, slot: int) -> int:
	var f = game.fighters[slot]
	var t = game.fighters[1-slot]
	if game.freeze > 0 or game.barrage > 0: return intent & D.GUARD
	var toward := D.RIGHT if t.x >= f.x else D.LEFT
	var away := D.LEFT if toward==D.RIGHT else D.RIGHT
	var dist := absf(f.x-t.x)
	if t.move!="" and t.frame==1: pressure = 118
	else: pressure = maxi(0,pressure-1)
	if level==2:
		_observe(t)
		if jump_reply:
			if f.y<=0 or f.stun or f.move!="":
				jump_reply = false
			elif f.vy<0 and f.y<1.24 and dist<1.60:
				return D.LIGHT
			else:
				return toward if dist>1.24 else 0
		if not f.stun and f.move=="" and f.y==0 and not planned and f.hp-t.hp<28:
			var reply := _contest(f,dist,away)
			if reply: return reply
	if f.stun or f.move!="":
		planned = 0
		tell = 0
		f.warning = ""
	if f.stun:
		if f.stun==1 and f.state=="hit": respect = rng.randi_range(7,13)
		reset = 0
		seen = ""
	elif f.move!="":
		if f.move != seen:
			seen = f.move
			reset = 0
		if f.frame==f.duration()-1 and f.move not in ["vow","pledge","bank","slide","parry"]:
			# Disengage after a commitment. Re-establish spacing, guard, then
			# approach again. Beginners have a longer visible recovery pattern.
			reset = rng.randi_range(56,84) if level==0 else (rng.randi_range(22,42) if level==1 else rng.randi_range(8,18))
			if not f.touched and f.move not in ["release","ninth"]: reset = int(reset*0.62)
			if t.hp<=24 and level==0: reset += 26
			if f.hp-t.hp >= 30:
				reset += 26
				wait = 0
	elif respect>0:
		respect -= 1
		if t.move!="" or respect>4: return D.GUARD | (D.DOWN if t.move=="sweep" else 0)
		if dist<1.34 and absf(f.x)<4.7: return away
		if dist>1.61: return toward
	elif reset>0:
		reset -= 1
		seen = ""
		var far := 3.56 if level==0 else 3.01
		if dist<far and absf(f.x)<4.82 and reset>10 and not (t.move!="" and dist<2.12): return away
		if reset<9 and dist>1.58: return toward
		return D.GUARD | (D.DOWN if t.move=="sweep" else 0)
	if planned:
		tell -= 1
		if tell>0:
			if dist>2.45: return toward
			return D.DOWN if planned & D.DOWN else 0
		var fire := planned
		planned = 0
		f.warning = ""
		return fire
	var pick := _decide(game,slot)
	if not pick & D.ATTACK or f.y>0 or f.move!="" or f.stun: return pick
	# Avoid converting a low response to a high that whiffs over the sweep.
	var low_punish := level==2 and sweep_memory>0 and pick==(D.DOWN|D.HEAVY)
	if pick==previous and dist<1.97 and not f.stock and not f.timer and not low_punish:
		if pick==D.HEAVY: pick = D.DOWN|D.HEAVY if dist>1.5 else D.LIGHT
		elif pick in [D.LIGHT,D.DOWN|D.HEAVY,D.SKILL,toward|D.HEAVY]: pick = D.HEAVY
	previous = pick
	# With a clear lead take a more readable risk, never alter damage or health.
	var showing_off: bool = f.hp-t.hp >= 28 and pressure>0
	if (level==0 or showing_off) and not (pick & D.SKILL and f.id=="oath" and not pick & D.HEAVY):
		planned = pick
		tell = rng.randi_range(15,23) if not pressure or showing_off else rng.randi_range(6,10)
		f.warning = "要出技" if pick & D.SKILL else ("扫腿" if pick & D.DOWN else ("近投" if pick & toward and pick & D.HEAVY else ("重击" if pick & D.HEAVY else "轻击")))
		return 0
	return pick

func _decide(game, slot: int) -> int:
	var f = game.fighters[slot]
	var t = game.fighters[1-slot]
	var dist := absf(f.x-t.x)
	var toward := D.RIGHT if t.x >= f.x else D.LEFT
	var away := D.LEFT if toward == D.RIGHT else D.RIGHT
	if game.freeze > 0 or game.barrage > 0: return intent
	if f.stun > 0:
		wait = 0
		return D.GUARD if f.state == "block" else 0
	if f.move != "":
		if f.connected and linked != f.move and f.move in ["light","heavy","upper"]:
			linked = f.move
			if f.hp-t.hp < 28 and chance([0.11,0.47,0.78][level]):
				if f.move == "light": return D.HEAVY
				if f.id == "oath" and f.timer > 0: return D.HEAVY | D.SKILL
				if f.id == "oath" and f.meter >= 1 and chance(0.5): return toward | D.GUARD | D.SKILL
				if f.id == "echo" and chance(0.4): return D.DOWN | D.SKILL
				return D.SKILL | (D.HEAVY if f.meter >= 3 else 0)
		wait = 0
		intent = 0
		return 0
	linked = ""
	# Predict a repeated low only after seeing its startup. The early hop
	# can be baited. After the active window, try a grounded punish.
	if level==2 and repeated_sweep and sweep_memory>0 and f.y==0:
		var low: bool = t.move=="sweep"
		if low and t.frame==HOP_READ_FRAME and reply_cooldown==0 and dist<3.8 and chance(0.65):
			repeated_sweep = false
			reply_cooldown = REPLY_COOLDOWN
			wait = 0
			intent = 0
			if f.id=="echo" and dist>2.14 and not f.plate and chance(0.6):
				return toward | D.SKILL
			jump_reply = true
			return D.UP | (toward if dist>1.24 else 0)
		var sweep = D.MOVES["sweep"]
		if (low and t.frame>=sweep[0]+sweep[1]) or t.state=="crouch":
			repeated_sweep = false
			if dist<=2.0 and chance(0.78):
				wait = 0
				intent = 0
				if f.id=="echo" and not f.plate and dist>1.7: return toward | D.SKILL
				return D.DOWN | D.HEAVY
			if dist>2.0 and dist<3.8 and reply_cooldown==0 and chance(0.6):
				reply_cooldown = REPLY_COOLDOWN
				jump_reply = true
				return D.UP | toward
	if t.move == "": old_threat = ""
	if t.move != "" and t.move != old_threat and t.frame >= [11,6,3][level] and not t.touched:
		old_threat = t.move
		if chance([0.44,0.61,0.76][level]):
			wait = 15
			intent = D.GUARD | (D.DOWN if t.move == "sweep" else 0)
			if t.move == "throw": return D.UP
			return intent
	if wait > 0:
		wait -= 1
		return intent
	wait = rng.randi_range(6,13) + [18,6,0][level]
	intent = 0
	if chance([0.24,0.115,0.04][level]):
		intent = away if chance(0.52) and absf(f.x)<4.9 else 0
		return intent
	if f.y > 0.05:
		intent = toward
		return toward | (D.LIGHT if dist < 1.8 and f.vy < 0 else 0)
	if f.id == "oath" and f.timer > 0 and (f.timer < 60 or dist < 4.3 and f.timer<200 and chance(0.52)): return D.SKILL | D.HEAVY
	if f.id == "echo" and f.plate>0 and chance(0.53): return away | D.SKILL
	if f.stock and dist < (6.1 if f.stock == 9 else 4.4) and chance(0.63): return D.SKILL
	if dist > 2.58:
		intent = toward
		if f.id == "oath" and f.vow < 0 and dist > 3.28 and chance(0.34): return D.SKILL | [0,toward,away,D.DOWN][rng.randi_range(0,3)]
		if dist < 3.35 and f.id=="echo" and not f.plate and chance(0.31): return toward | D.SKILL
		if dist < 4.2 and chance(0.12): return toward | D.UP
		return toward
	if dist > 1.62 and chance(0.47):
		intent = toward
		wait = 5
		return intent
	if t.state in ["guard","lowguard","block"] and chance(0.76):
		if dist <= 1.1: return toward | D.HEAVY
		if t.state == "guard" and dist < 1.89: return D.DOWN | D.HEAVY
		intent = toward
		wait = 5
		return intent
	if f.meter >= 3 and chance([0.28,0.58,0.73][level]): return D.SKILL | D.HEAVY
	if f.vow >= 45 and chance(0.68): return [D.HEAVY,toward,away,D.GUARD][f.oath]
	if t.y > 0.38 and dist < 1.72: return D.DOWN | D.SKILL if f.id=="echo" else D.GUARD
	if chance(0.18):
		intent = D.GUARD
		return intent
	if f.id == "echo" and not f.stock and chance(0.29): return D.SKILL
	if f.meter >= 1 and chance(0.12): return D.GUARD | D.SKILL
	if dist < 1.54 and chance(0.59): return D.LIGHT
	if dist < 2.09 and chance(0.63): return D.HEAVY | (D.DOWN if chance(0.32) else 0)
	if f.id=="echo" and f.plate: return toward if dist>2.0 else D.HEAVY
	if f.id=="oath" and f.vow>=0: return toward if dist>1.9 else D.HEAVY
	return D.SKILL | (toward if dist > 2.25 else 0)
