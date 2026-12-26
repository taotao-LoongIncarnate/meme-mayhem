extends RefCounted

# Physical sources are tracked independently. Only the union for a seat reaches Duel.tick.
const MAP = [
	[KEY_A,KEY_D,KEY_W,KEY_S,KEY_J,KEY_K,KEY_L,KEY_I],
	[KEY_LEFT,KEY_RIGHT,KEY_UP,KEY_DOWN,KEY_KP_1,KEY_KP_2,KEY_KP_3,KEY_KP_5],
]
const ALT_P2 = [KEY_1,KEY_2,KEY_3,KEY_5]
const BUTTONS = [JOY_BUTTON_DPAD_LEFT,JOY_BUTTON_DPAD_RIGHT,JOY_BUTTON_DPAD_UP,
	JOY_BUTTON_DPAD_DOWN,JOY_BUTTON_A,JOY_BUTTON_X,JOY_BUTTON_Y,JOY_BUTTON_B]
const NAV = [KEY_LEFT,KEY_RIGHT,KEY_UP,KEY_DOWN]
const PRESS = 0.55
const RELEASE = 0.35
var seats := [-1,-1]
var devices := {}
var sources := [{},{}]
var held := [0,0]
var edges := [0,0]
const D = preload("res://combat/duel.gd")
const BUTTON_MASK = D.ATTACK | D.GUARD
const HORIZONTAL = D.LEFT | D.RIGHT
const VERTICAL = D.UP | D.DOWN

func attach(id: int) -> bool:
	if id < 0 or devices.has(id) or devices.size() >= 2: return false
	var slot := seats.find(-1)
	seats[slot] = id
	devices[id] = {"axes":[0,0],"blocked":[false,false],"buttons":{}}
	return true

func detach(id: int):
	var slot := seats.find(id)
	if slot < 0: return
	seats[slot] = -1
	devices.erase(id)

func clear():
	for i in 2:
		held[i] = 0
		edges[i] = 0
		sources[i].clear()
	for device in devices.values():
		for axis in 2:
			if device.axes[axis] != 0: device.blocked[axis] = true
			device.axes[axis] = 0

func _record(seat: int, source: int, mask: int):
	var inputs: Dictionary = sources[seat]
	if mask: inputs[source] = mask
	else: inputs.erase(source)
	var combined := 0
	for active in inputs.values(): combined |= int(active)
	var pressed: int = combined & ~held[seat]
	held[seat] = combined
	if not pressed: return
	# A direction tap lasts one tick. A later opposite direction replaces it.
	for pair in [HORIZONTAL,VERTICAL]:
		if pressed & pair:
			edges[seat] = (edges[seat] & ~pair) | (combined & pair)
	if pressed & BUTTON_MASK:
		# Keep an actual simultaneous button sample, never the union of taps.
		# A real chord supersedes a single action. Releasing either before the
		# physics callback must not erase the overlap.
		var live := combined & BUTTON_MASK
		var prior: int = edges[seat] & BUTTON_MASK
		var chord := (live & D.SKILL) != 0 and (live & (D.HEAVY | D.GUARD)) != 0
		if not prior or chord or (prior == D.GUARD and live & D.ATTACK):
			edges[seat] = (edges[seat] & ~BUTTON_MASK) | live

func sample(seat: int) -> int:
	var down: int = held[seat]
	var pending: int = edges[seat]
	var result := (pending if pending & BUTTON_MASK else down) & BUTTON_MASK
	for pair in [HORIZONTAL,VERTICAL]:
		var active: int = (down if down & pair else pending) & pair
		if active != pair: result |= active
	return result

func keyboard(event: InputEventKey, battle: bool) -> int:
	if event.echo or (event.pressed and (event.alt_pressed or event.meta_pressed or event.ctrl_pressed)): return 0
	var physical := int(event.physical_keycode)
	var logical := int(event.keycode)
	var key := logical if logical else physical
	var source := physical if physical else logical
	if not event.pressed:
		for seat in 2:
			if sources[seat].has(source): _record(seat,source,0)
		return 0
	# Resolve both seats together so an alternate layout cannot press two buttons.
	for code in [physical,logical]:
		if code == 0: continue
		for i in 2:
			var action: int = MAP[i].find(code)
			if i == 1 and action == -1 and code in ALT_P2: action = 4+ALT_P2.find(code)
			if action == -1: continue
			if battle: _record(i,source,1 << action)
			return code
	return key

func gamepad(event: InputEvent, state: String, training: bool, solo: bool) -> int:
	var seat := seats.find(event.device)
	if seat < 0: return 0
	var device: Dictionary = devices[event.device]
	var playing := state in ["fight","intro"]
	var active := not playing or not solo or seat == 0
	if event is InputEventJoypadMotion:
		var axis: int = event.axis
		if axis not in [JOY_AXIS_LEFT_X,JOY_AXIS_LEFT_Y]: return 0
		var v: float = event.axis_value
		var last: int = device.axes[axis]
		if device.blocked[axis]:
			if absf(v) <= RELEASE: device.blocked[axis] = false
			return 0
		var dir := int(signf(v)) if absf(v) >= PRESS else (last if v*last > RELEASE else 0)
		if last == dir: return 0
		device.axes[axis] = dir
		if not active: return 0
		var action := axis*2 + int(dir>0)
		if playing: _record(seat,-20-axis,(1 << action) if dir else 0)
		return NAV[action] if dir else 0
	if not event is InputEventJoypadButton: return 0
	var button: int = event.button_index
	if event.pressed:
		if device.buttons.has(button): return 0
		device.buttons[button] = true
	else: device.buttons.erase(button)
	if not active: return 0
	var n := BUTTONS.find(button)
	if n >= 0 and playing:
		_record(seat,-1-button,(1 << n) if event.pressed else 0)
		return 0
	if not event.pressed: return 0
	if n >= 0 and n < 4: return NAV[n]
	if playing:
		match button:
			JOY_BUTTON_START: return KEY_ESCAPE
			JOY_BUTTON_BACK: return KEY_F1
		if training:
			match button:
				JOY_BUTTON_LEFT_SHOULDER: return KEY_R
				JOY_BUTTON_RIGHT_SHOULDER: return KEY_T
				JOY_BUTTON_RIGHT_STICK: return KEY_TAB
				JOY_BUTTON_LEFT_STICK: return KEY_F5
		return 0
	if state == "settings" and button == JOY_BUTTON_RIGHT_SHOULDER: return KEY_F4
	if state in ["menu","pause"]:
		match button:
			JOY_BUTTON_LEFT_STICK: return KEY_F6
			JOY_BUTTON_RIGHT_SHOULDER: return KEY_F4
			JOY_BUTTON_X: return KEY_F1
	if state == "menu":
		match button:
			JOY_BUTTON_Y: return KEY_F3
			JOY_BUTTON_LEFT_SHOULDER,JOY_BUTTON_RIGHT_STICK: return KEY_TAB
	match button:
		JOY_BUTTON_START: return KEY_ESCAPE if state in ["pause","guide","settings"] else KEY_ENTER
		JOY_BUTTON_BACK,JOY_BUTTON_B: return KEY_ESCAPE
		JOY_BUTTON_A: return KEY_ENTER
	return 0
