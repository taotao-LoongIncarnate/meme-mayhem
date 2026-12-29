extends "edges.gd"
# Same interval between two physics steps. No timer or game-state edits.
func local():
	fresh()
	h._joy_changed(81,true)
	h._joy_changed(82,true)
	tap(KEY_RIGHT)
	tap(KEY_ENTER)
	frames(64)
	assert(h.mode=="fight" and h.controls.seats==[81,82] and not h.cpu)

func same_tick(label:String,seq:Array):
	local()
	var initial=h.duel
	var trace=[h.mode]
	for cmd in seq:
		match cmd:
			"detach": h._joy_changed(82,false)
			"out": h.notification(OUT)
			"in": h.notification(BACK)
			"esc": tap(KEY_ESCAPE)
			"start": press(81,JOY_BUTTON_START)
			"guard": press(81,JOY_BUTTON_B)
			"jump": key(KEY_W,true)
			"jab": key(KEY_J,true)
			"echo": key(KEY_J,true,true)
		trace.append(h.mode+"/"+str(h.cursor))
	frames(2)
	print("ORDER ",label," ",seq," -> ",trace," after=",h.mode," original_duel=",initial==h.duel," remaining=",h.duel.remaining," focused=",h.focused)
	expect(h.mode=="pause" and initial==h.duel and h.duel.remaining==4500,label+" remains paused pending a later input")
	key(KEY_W,false)
	key(KEY_J,false)

func run():
	if not gate(): return
	local()
	key(KEY_W,true)
	key(KEY_J,true)
	frames(2)
	print("CONTROL no pause move=",h.duel.fighters[0].move," y=",h.duel.fighters[0].y," held=",h.held)
	key(KEY_W,false)
	key(KEY_J,false)
	local()
	tap(KEY_ESCAPE)
	frames(2)
	tap(KEY_UP)
	tap(KEY_ENTER)
	expect(h.mode=="menu","deliberate later menu exit still works")
	same_tick("manual first",["esc","detach"])
	same_tick("focus second",["start","out","in"])
	same_tick("focus first",["out","esc","in"])
	same_tick("held key echo",["jab","detach","echo"])
	same_tick("two manual pauses",["start","esc"])
	same_tick("manual after disconnect",["detach","esc"])
	same_tick("guard first",["guard","detach"])
	same_tick("guard second",["detach","guard"])
	same_tick("attack first",["jump","jab","detach"])
	same_tick("attack second",["detach","jump","jab"])
	local()
	tap(KEY_RIGHT) # in fight, a 2P direction tap
	h._joy_changed(82,false)
	frames(1)
	tap(KEY_ESCAPE)
	frames(1)
	expect(h.mode=="fight" and h.held==[0,0],"next tick deliberate resume available")
	h.free()
	print("RACE failures=",faults)
	quit(10 if faults else 0)
