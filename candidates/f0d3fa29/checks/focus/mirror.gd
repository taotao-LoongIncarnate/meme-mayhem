extends SceneTree

const D = preload("res://combat/duel.gd")
const C = preload("res://training/coach.gd")

func _initialize():
	var trace := HashingContext.new()
	trace.start(HashingContext.HASH_SHA256)
	var credits := 0
	var first := []
	for mirror in [false, true]:
		for block in [false, true]:
			var d = D.new(true)
			var c = C.new()
			for f in d.fighters:
				f.meter = 3.0
				if mirror: f.face *= -1
				f.x = -0.595 * f.face
			var p = d.fighters[0]
			var t = d.fighters[1]
			c.reset(d)
			for i in 6: c.toggle()
			assert(c.goal == C.Goal.OFF)
			var contacts := []
			for frame in 230:
				if frame == 190:
					assert(t.hp == 82 and p.stock == 9 and p.timer > 0)
					for i in 6: c.toggle()
					assert(c.goal == C.Goal.NINTH and not c.done)
				var a := (D.HEAVY | D.SKILL) if frame == 0 else (D.SKILL if frame == 190 else 0)
				var b := D.GUARD if block and frame >= 190 else 0
				d.tick(a, b)
				c.step(d)
				for e in d.events:
					if e.i == 1 and e.kind in ["hit","guard"]:
						contacts.append(frame)
						assert(e.kind == ("guard" if block and frame >= 190 else "hit"))
				trace.update(var_to_bytes([a,b,d.remaining,d.freeze,p.x,p.face,p.move,p.frame,p.stock,p.timer,p.meter,t.x,t.face,t.state,t.hp,t.stun,d.events]))
				if frame >= 190 and contacts.size() < 9: assert(not c.done)
			assert(contacts.size() == 9 and t.hp == (80 if block else 62))
			assert(not p.stock and (not block or not c.done))
			if c.done: credits += 1
			if not mirror: first.append(contacts)
			else: assert(contacts == first[int(block)])
	print("MIRROR credits=",credits," trace=",trace.finish().hex_encode()," contacts=",first)
	quit()
