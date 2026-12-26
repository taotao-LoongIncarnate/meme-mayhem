extends SceneTree
const D = preload("res://combat/duel.gd")
const Brain = preload("res://combat/brain.gd")
const L = 16
const H = 32
const S = 64
const G = 128
const B = 1
const F = 2
const U = 4
const C = 8
const MAP = [[KEY_A,KEY_D,KEY_W,KEY_S,KEY_J,KEY_K,KEY_L,KEY_I],
	[KEY_LEFT,KEY_RIGHT,KEY_UP,KEY_DOWN,KEY_1,KEY_2,KEY_3,KEY_5]]
var main
var a
var b
var last = [0,0]
var cases = 0
var failed = 0

func _initialize():
	call_deferred("run")

func check(test, name, detail = ""):
	cases += 1
	if not test: failed += 1
	print("PASS|" if test else "FAIL|", name, "|", detail)

func key(k, down):
	var ev = InputEventKey.new()
	ev.keycode = k
	ev.physical_keycode = k
	ev.pressed = down
	root.push_input(ev, true)

func tap(k):
	key(k,true)
	key(k,false)

func keys(side, mask):
	for n in 8:
		if (last[side] ^ mask) & (1 << n):
			key(MAP[side][n], bool(mask & (1 << n)))
	last[side] = mask

func play(ticks, p = 0, q = 0):
	keys(0,p)
	keys(1,q)
	for i in ticks: main._physics_process(1.0 / 60)

func fresh(swap=false, distance=1.0, meter=1.0):
	keys(0,0)
	keys(1,0)
	main.swap = swap
	main.cpu = false
	main._start()
	play(65)
	a = main.duel.fighters[0]
	b = main.duel.fighters[1]
	a.x = 0.0
	b.x = distance
	a.meter = meter

func first_pass():
	fresh(true, 1.2, 3.0)
	play(1,H|S)
	play(440)
	var before = b.hp
	var bank = a.stock
	play(1,S)
	var move = a.move
	play(45)
	check(bank != 9 and move != "ninth", "ninth_expiry", [bank, before, move, b.hp])
	fresh(false, 1.2, 3.0)
	play(1,H|S)
	play(400)
	check(a.meter >= 2 and b.hp == 100,"vow_refund", [a.meter,b.hp])
	for dir in [0,F,B,C]:
		fresh(false)
		play(1,dir|S)
		var opening = a.move
		play(60)
		check(a.vow >= 0 and b.hp == 100, "vow_input_%d"%dir, [opening,a.vow,b.hp,a.info()])
	for dir in [0,F,B,C]:
		fresh(true)
		play(1,dir|S)
		var opening = a.move
		play(60)
		print("OBS|echo_",dir,"|",[opening,a.stock,b.hp,a.info()])
	fresh(false)
	play(1,U)
	play(19)
	play(1,L,C|G)
	play(32,0,C|G)
	print("OBS|jump_vs_lowguard|",b.hp)

func run():
	main = load("res://main.tscn").instantiate()
	root.add_child(main)
	main.set_physics_process(false)
	main.set_process(false)
	tap(KEY_RIGHT)
	tap(KEY_ENTER)
	play(65)
	check(main.mode == "fight" and not main.cpu, "keyboard_start",main.mode)
	first_pass()
	basics()
	combos()
	promises()
	storage()
	guide_checks()
	boundary()
	pressure()
	cpu_trials()
	print("BASELINE|",cases,"|failures=",failed)
	reversed_inputs()
	hold_and_chords()
	freeze_edges()
	deadlines()
	charged_chord()
	with_guard_first()
	showcase()
	replay_state()
	documented_training()
	main.queue_free()
	await process_frame
	await process_frame
	print("QA_DONE|cases=",cases," failures=",failed)
	quit(0)

func basics():
	for swap in [false,true]:
		var who = "echo" if swap else "oath"
		fresh(swap, 2.0)
		play(3,F,B)
		check(a.x>0 and b.x<2 and a.state=="walk" and b.state=="walk",who+"_walk")
		play(1,C,C|G)
		check(a.state=="crouch" and b.state=="lowguard",who+"_crouch")
		play(1,U|F)
		play(47,F)
		check(a.x>b.x and a.face==-1 and a.y==0,who+"_cross", [a.x,b.x,a.face])
		fresh(swap)
		play(60,L)
		check(b.hp==95,who+"_light_no_autofire",b.hp)
		fresh(swap)
		play(15,H)
		check(b.hp<100 and (not swap or b.vy>0),who+"_heavy", [b.hp,b.vy])
		fresh(swap)
		play(25,L,G)
		check(b.hp==100,who+"_guard")
		fresh(swap)
		play(26,C|H,G)
		check(b.hp<100,who+"_sweep_stand")
		fresh(swap)
		play(26,C|H,C|G)
		check(b.hp==100,who+"_sweep_low")
		for defense in [G,C|G]:
			fresh(swap)
			play(1,U)
			play(30)
			play(16,L,defense)
			check((b.hp==100)==(defense==G),who+"_air_vs_%d"%defense,b.hp)
		for defense in [G,B|H,U]:
			fresh(swap)
			play(9,F|H,defense)
			check(a.hp==100 and ((b.hp<100)==(defense==G)) and (defense!= (B|H) or a.stun>0 and b.stun>0),who+"_throw_vs_%d"%defense,[a.hp,b.hp,a.state,b.state])
		fresh(swap,4.0)
		play(18,H)
		play(1,S)
		check(a.move in ["heavy","upper"] and b.hp==100,who+"_whiff_locked")
		fresh(swap,1.3)
		play(1,L,L)
		play(15)
		check(a.hp==95 and b.hp==95,who+"_trade")
		fresh(swap,1.0,2.99)
		play(1,H|S)
		check(a.move not in ["super","pledge"] and is_equal_approx(a.meter,2.99),who+"_under_3",[a.move,a.meter])
		fresh(swap,1.0,0.99)
		play(1,S|G)
		check(not a.enhanced and is_equal_approx(a.meter,0.99),who+"_under_1",[a.move,a.meter])
		fresh(swap,1.0,2.99)
		play(12,L)
		check(a.meter==3,who+"_meter_cap",a.meter)
		for dir in [0,F,B,C]:
			fresh(swap,1.0,1.0)
			if swap and dir==B:
				play(1,F|S)
				play(42)
				a.meter = 1.0
			play(1,dir|S|G)
			var prep = [a.move,a.enhanced,a.meter]
			play(49)
			check(prep[1] and prep[2]==0 and a.meter==0,who+"_ex_%d"%dir,[prep,b.hp])
		fresh(swap)
		play(1,S)
		play(1,S|G)
		check(a.enhanced and a.meter==0,who+"_ex_chord",[a.move,a.meter])
		fresh(swap,1.0,3.0)
		play(1,H)
		play(1,H|S)
		check(a.move in ["super","pledge"] and a.meter==0,who+"_super_chord",[a.move,a.meter])

func route(swap, sequence, expected, label):
	fresh(swap)
	var track = []
	for cmd in sequence:
		play(1,cmd)
		var move = a.move
		play(1)
		for i in 55:
			if a.connected and not main.duel.freeze or not a.move: break
			play(1)
		track.append([move,a.combo,b.hp,b.stun])
	check(a.combo==expected and b.hp<100 and b.stun>0,label,track)

func combos():
	route(false,[L,L,H],3,"oath_LL_H")
	route(false,[L,H,F|S|G],3,"oath_L_H_EX_rush")
	route(false,[L,H,S|G],3,"oath_L_H_EX")
	route(true,[L,L,L,H],4,"echo_LLL_H")
	route(true,[L,H,C|S],3,"echo_L_H_steam")
	route(false,[L,H,S],2,"oath_L_H_vow")
	route(true,[L,H,S],2,"echo_L_H_bank")
	var guide = FileAccess.get_file_as_string("res://visual/overlay.gd")
	for stale in ["轻击命中 → 重击 → 技能，逐次按下","最多等四秒","下＋技命中存末击","前＋技突进，后＋技对空"]:
		check(not guide.contains(stale),"guide_old_text",stale)

func promises():
	for n in 4:
		var dir = [0,F,B,C][n]
		var trigger = [H,F,B,G][n]
		var move = ["break","rush","evade","parry"][n]
		var samples = []
		for wait in [18,190]:
			fresh(false,1.5 if n!=2 else 1.0)
			play(1,dir|S)
			play(wait)
			var charge = a.vow
			var threat = L if n>=2 else 0
			play(1,trigger,threat)
			var opening = a.move
			var power = a.power
			play(60)
			samples.append([100-b.hp,b.x,a.hp,a.x,charge,power])
			check(a.vow==-1 and a.hp==100 and b.hp<100 and opening==move and a.meter>=1 and charge<=180,"break_%s_%d"%[move,wait],[opening,samples.back()])
		check(samples[1][0]>samples[0][0] and samples[1][4]==180,"gain_"+move,samples)
		if n==0: check(samples[1][1]>samples[0][1],"heavy_push_gain",samples)
		if n==1:
			var xs = []
			for wait in [18,190]:
				fresh(false,5.0)
				play(1,F|S)
				play(wait)
				play(1,F)
				play(15)
				xs.append(a.x)
			check(xs[1]>xs[0] and xs[0]>1.5,"rush_distance",xs)
	fresh()
	play(1,C|S)
	play(25)
	play(1,G,B|H)
	play(26)
	check(a.hp<100 and b.hp==100,"throw_beats_parry",[a.hp,b.hp])
	fresh()
	play(1,S)
	play(190)
	play(1,0,L)
	play(1,F|S)
	play(40)
	var after = [a.hp,a.oath,a.vow,a.info()]
	play(1,F)
	check(not (a.hp<100 and a.move=="rush" and a.power>=9),"interrupted_oath_charge",[after,a.move,a.power])
	fresh()
	play(1,S)
	play(190)
	play(1,F|S)
	play(20)
	check(a.oath==1 and a.vow<30,"new_vow_resets_charge",[a.oath,a.vow])
	var damage = []
	for wait in [20,260]:
		fresh(false,2.5,3.0)
		play(1,H|S)
		check(a.meter==0 and a.timer==300 and b.hp==100,"pledge_start_%d"%wait,[a.meter,a.timer])
		play(wait)
		play(1,H|S)
		play(100)
		damage.append(100-b.hp)
		check(a.timer==0 and a.meter==0 and b.hp<100,"pledge_finish_%d"%wait,[a.timer,a.meter,b.hp])
	check(damage[1]>damage[0],"pledge_wait_bonus",damage)
	fresh(false,1.0,3.0)
	play(1,H|S)
	play(299)
	check(a.timer==1 and a.meter==0,"refund_not_early",[a.timer,a.meter])
	play(1)
	check(a.timer==0 and a.meter==2,"refund_on_300",[a.timer,a.meter])
	play(350)
	check(a.meter==2,"refund_only_once")
	fresh(false,1.0,3.0)
	play(1,H|S)
	play(298)
	play(1,H|S)
	play(100)
	check(b.hp<100 and a.meter==0,"pledge_last_live_tick",[a.meter,b.hp])

func storage():
	for cmd in [L,H]:
		for guard in [0,G]:
			fresh(true)
			play(1,cmd)
			play(13 if cmd==L else 19)
			play(1,S)
			play(39)
			var stored = a.stock
			var hp = b.hp
			play(1,S,guard)
			play(45,0,guard)
			check(stored==(1 if cmd==L else 2) and a.stock==0 and (hp-b.hp>=10 if not guard else hp-b.hp<=2),"store_%d_guard_%d"%[cmd,guard],[stored,hp,b.hp,a.stock])
	fresh(true)
	play(1,S,G)
	play(48,0,G)
	check(a.stock==0,"block_no_stock",a.stock)
	fresh(true)
	play(1,S)
	play(52)
	play(100,B,F)
	var prior = b.hp
	play(1,S)
	play(60)
	check(prior<100 and b.hp==prior and a.stock==0,"release_whiff_spent",[prior,b.hp,a.stock])
	fresh(true)
	play(1,B|S)
	play(35)
	check(b.hp==100 and not a.plate,"no_phantom_plate",[b.hp,a.plate])
	fresh(true,2.1)
	play(1,F|S)
	play(43)
	var first = b.hp
	var position = a.plate_x
	play(1,B|S)
	play(56)
	check(first<100 and position>2.1 and b.hp<first and not a.plate,"slide_recall",[position,first,b.hp,a.plate])
	fresh(true,2.1)
	play(1,F|S,U)
	play(38)
	check(b.hp==100,"jump_plate",b.hp)
	fresh(true)
	play(1,0,U)
	play(10)
	play(1,C|S)
	play(16)
	check(b.hp<100 and b.y>0,"steam_anti_air",[b.hp,b.y])
	for guard in [0,G]:
		fresh(true,1.1,3.0)
		play(1,H|S)
		play(93)
		check(a.meter==0 and a.stock==9 and b.hp==82 and not a.move and not b.stun,"eight_and_free_%d"%guard,[a.meter,a.stock,b.hp,a.timer,a.move,b.stun])
		play(84,B,F)
		var distance = absf(b.x-a.x)
		play(1,S,guard)
		play(55,0,guard)
		check(distance>6 and a.stock==0 and not a.timer and (b.hp>=80 if guard else b.hp==62),"delayed_ninth_%d"%guard,[distance,b.hp,a.timer,a.stock])
	fresh(true,1.1,3.0)
	play(1,H|S,G)
	play(120,0,G)
	check(a.meter==0 and not a.stock and b.hp>=98,"guard_super_no_ninth",[a.meter,a.stock,b.hp])

func boundary():
	for swap in [false,true]:
		fresh(swap)
		play(6,L)
		play(9 if not swap else 10,0,G)
		play(13,H,G)
		check(b.hp>=95 or a.combo>=2, "guard_stun_end_"+a.id,[a.combo,b.hp,b.state])
	fresh()
	play(1,S)
	play(40)
	var state = [main.clock,main.duel.remaining,a.vow,b.hp]
	tap(KEY_ESCAPE)
	play(120,H)
	check(main.mode=="pause" and state==[main.clock,main.duel.remaining,a.vow,b.hp],"pause_freezes",state)
	tap(KEY_F1)
	tap(KEY_RIGHT)
	play(80)
	check(main.mode=="guide" and main.guide_page==1 and a.vow==state[2],"guide_pause")
	tap(KEY_ESCAPE)
	tap(KEY_ESCAPE)
	play(20)
	check(main.mode=="fight" and b.hp==100 and not a.move and a.vow>state[2],"resume_no_leak")
	main._notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	check(main.mode=="pause","focus_out")
	tap(KEY_DOWN)
	tap(KEY_DOWN)
	tap(KEY_ENTER)
	play(65)
	check(main.mode=="fight" and main.duel.fighters[0].vow<0 and main.wins==[0,0],"pause_restart")
	for swap in [false,true]:
		fresh(swap)
		for round_no in 2:
			main.duel.remaining = 1
			main.duel.fighters[1].hp = 95
			play(96)
			if round_no==0: play(65)
		check(main.mode=="result" and main.wins==[2,0] and main.round_id==2, "best_of_three_%s"%swap)
		if swap: tap(KEY_DOWN)
		tap(KEY_ENTER)
		play(65)
		check(main.wins==[0,0] and main.round_id==1 and main.mode=="fight" and not main.swap and main.duel.fighters[1].hp==100,"rematch_swap_%s"%swap)
	fresh()
	main.duel.remaining=1
	play(1)
	check(main.last_winner==2 and main.wins==[0,0],"draw")
	fresh()
	tap(KEY_KP_1)
	play(10)
	check(a.hp==95,"p2_numpad",a.hp)
	fresh()
	tap(KEY_ESCAPE)
	tap(KEY_UP)
	tap(KEY_ENTER)
	check(main.mode=="menu","menu_return")
	for n in 4: tap(KEY_DOWN)
	tap(KEY_ENTER)
	if not main.training:
		check(false,"training_entry",main.mode)
		return
	tap(KEY_T)
	play(15,L)
	check(main.mode=="fight" and main.duel.fighters[1].hp==100,"training_guard")
	tap(KEY_TAB)
	tap(KEY_R)
	check(main.duel.fighters[0].id=="echo" and main.duel.fighters[0].meter==3 and main.duel.fighters[1].hp==100,"training_switch_reset")
	main._menu()

func pressure():
	for swap in [false,true]:
		var worst = 0
		var maximum = 0
		var total = 0
		var out = false
		for side in [1,-1]:
			for cadence in range(2,26):
				for cmd in [L,H,C|H,S,F|S,C|S]:
					var d = D.new(swap)
					var attacker = d.fighters[0]
					var target = d.fighters[1]
					attacker.x = 4.6*side
					target.x = 5.5*side
					var streak = 0
					for i in 300:
						var mask = cmd if side==1 or cmd!=(F|S) else B|S
						d.tick(mask if i%cadence==0 else 0, G if target.hp<100 else 0)
						if absf(target.x)>5.501 or absf(attacker.x)>5.501: out=true
						streak = streak+1 if target.state=="hit" else 0
						worst = maxi(streak,worst)
						maximum = maxi(maximum,attacker.combo)
						if d.winner>=0: break
					total+=1
		check(not out and worst<180 and maximum<=5,"corner_echo_%s"%swap,[total,worst,maximum])

func cpu_trials():
	var wins = [0,0,0]
	var longest = 0
	var invalid = false
	var starts = {}
	for i in 54:
		var d = D.new(bool(i%2))
		var left = Brain.new(i%3,52000+i)
		var right = Brain.new(int(i/3.0)%3,94000+i)
		var frames = 0
		while d.winner<0 and frames<6500:
			d.tick(left.choose(d,0),right.choose(d,1))
			frames += 1
			for f in d.fighters:
				if f.hp<0 or f.hp>100 or f.meter<0 or f.meter>3 or absf(f.x)>5.501 or f.y<0: invalid=true
				if f.frame==0 and f.move and not d.freeze: starts[f.move] = starts.get(f.move,0)+1
		if d.winner<0:
			check(false,"cpu_timeout",i)
			return
		longest=maxi(longest,frames)
		wins[d.winner]+=1
	check(not invalid,"cpu_54_rounds",[wins,longest,starts])

func guide_checks():
	var doc = FileAccess.get_file_as_string("res://INTERFACE.md")
	check(not doc.contains("下技立誓或留击"),"interface_controls")
	for defense in [G,U]:
		fresh(false,2.4,3.0)
		play(1,H|S)
		play(50)
		play(9,0,defense)
		play(1,H|S,defense)
		play(70,0,defense)
		check(b.hp>=98 and a.timer==0,"pledge_defense_%d"%defense,b.hp)
		fresh(true,1.1,3.0)
		play(1,H|S)
		play(100)
		play(1,S,defense)
		play(55,0,defense)
		check(b.hp>=80 and not a.stock,"ninth_defense_%d"%defense,b.hp)
		fresh(true,2.1)
		play(1,F|S,defense)
		play(49,0,0 if defense==U else G)
		play(1,B|S,defense)
		play(48,0,defense)
		check(b.hp==100 and not a.plate,"plate_both_legs_defense_%d"%defense,b.hp)
	fresh(true)
	play(1,C|S,G)
	play(37,0,G)
	check(b.hp==100,"guard_steam",b.hp)
	for delay in [2,3]:
		fresh()
		play(1,C|S)
		play(40)
		play(1,G)
		play(delay-1)
		play(1,0,L)
		play(42)
		check((b.hp<100 and a.hp==100) if delay==2 else a.hp<100,"parry_incoming_f%d"%(delay+6),[a.hp,b.hp])
	fresh(true,1.2,3.0)
	play(1,H|S)
	var hits = 0
	for n in 180:
		play(1)
		for ev in main.duel.events:
			if ev.kind=="hit": hits+=1
		if a.stock==9 and not main.duel.freeze and not a.move and not b.stun: break
	var free_window = a.timer
	check(hits==8 and free_window>=299 and free_window<=300,"eight_window",[hits,free_window])
	play(free_window-1)
	check(a.stock==9 and a.timer==1,"ninth_last_visible",[a.stock,a.timer])
	play(1)
	check(not a.stock and not a.timer,"ninth_timeout",[a.stock,a.timer])
	fresh(true,1.2,3.0)
	play(1,H|S)
	play(96)
	play(1,0,C|S)
	play(32)
	play(1,S)
	play(16)
	play(1,0,G)
	play(55)
	check(b.hp==82 and a.stock==0 and b.vow<0 and a.hp<100,"vow_parries_ninth",[a.hp,b.hp,a.stock,b.vow])
	fresh(true,1.2)
	play(1,H)
	play(19)
	play(1,S)
	play(40)
	var upper = a.stock
	play(1,S)
	play(1,S|G)
	play(48)
	check(upper==2 and not a.stock and b.hp==68,"upper_ex_late_guard",[upper,a.stock,b.hp,a.meter])
	fresh(false)
	play(1,F|S)
	play(30,F|S)
	check(a.vow>=0 and not a.move,"held_no_accidental_break")
	fresh(false)
	play(1,H,G)
	play(30,0,G)
	play(1,0,L)
	play(13)
	check(a.hp<95 and b.hp==100,"blocked_heavy_punish",[a.hp,b.hp])
	fresh(true)
	a.x = 4.5
	b.x = 5.5
	for cmd in [L,L,L,H,C|S]:
		play(1,cmd)
		play(1)
		for n in 48:
			if a.connected and not main.duel.freeze or not a.move: break
			play(1)
	var chain = [a.combo,b.safe,b.stun,b.hp]
	for n in 65:
		if not b.stun: break
		play(1)
	play(1,0,U|B)
	play(16,0,B)
	check(chain[0]==5 and chain[1]>chain[2] and b.y>1.0 and b.hp==chain[3],"corner_five_escape",[chain,b.y,b.hp])

# Candidate-specific cases. F/B in the original suite are physical RIGHT/LEFT.
func cross_over(swap):
	fresh(swap,2.0)
	play(1,F|U)
	play(36,F)
	play(12)
	return a.x>b.x and a.face==-1 and b.face==1 and a.y==0

func reversed_inputs():
	for swap in [false,true]:
		var actor = "echo" if swap else "oath"
		var ok = cross_over(swap)
		var owner = a if swap else b
		var rival = b if swap else a
		var hp = rival.hp
		play(1,(B|S) if swap else 0,0 if swap else (F|S))
		var action = owner.move
		play(42)
		var outbound = rival.hp
		check(ok and action=="slide" and owner.plate_dir==owner.face and outbound<hp,actor+"_cross_forward_plate",[owner.index,owner.plate_dir,outbound])
		play(1,(F|S) if swap else 0,0 if swap else (B|S))
		action = owner.move
		play(50)
		check(action=="recall" and rival.hp<outbound and not owner.plate,actor+"_cross_back_recall",[action,rival.hp])
		for towards in [true,false]:
			ok = cross_over(swap)
			var o = b if swap else a
			var direction = F if swap==towards else B
			play(1,0 if swap else direction|S,direction|S if swap else 0)
			play(30)
			var chosen = o.oath
			play(1,0 if swap else direction,direction if swap else 0)
			var correct = chosen==(1 if towards else 2) and o.move==("rush" if towards else "evade")
			check(ok and correct and o.vow<0,"cross_vow_%d_%s"%[o.index,towards],[direction,chosen,o.move])
		ok = cross_over(swap)
		play(6,B,F)
		play(8,B|H,F|H)
		check(ok and a.hp==100 and b.hp==100 and a.stun>0 and b.stun>0,actor+"_reverse_tech",[a.state,b.state])

func hold_and_chords():
	for swap in [false,true]:
		for cmd in [H,U,S,S|G,H|S]:
			fresh(swap,1.1,3.0)
			var starts = 0
			var jumps = 0
			var prev = ""
			for n in 420:
				play(1,cmd)
				if a.move and a.move!=prev: starts+=1
				prev = a.move
				for event in main.duel.events:
					if event.kind=="jump" and event.i==0: jumps+=1
			var ok = (jumps==1 and not starts) if cmd==U else starts==1
			if cmd==(H|S): ok = ok and not a.timer and not a.stock and b.hp==(82 if swap else 100) and a.meter==(0 if swap else 2)
			if cmd==S and swap: ok = ok and a.stock==1 and b.hp==93
			check(ok,"hold_%s_%d"%[a.id,cmd],[starts,jumps,a.meter,b.hp,a.stock])
		for pair in [H|S,G|S]:
			for initial in [S,pair^S]:
				for lag in [1,2]:
					fresh(swap,1.1,3.0)
					play(lag,initial)
					play(1,pair)
					var valid = a.enhanced and a.meter==2 if pair==(G|S) else a.move==("super" if swap else "pledge") and a.meter==0
					check(valid,"chord_%s_%d_%d_%d"%[a.id,pair,initial,lag],[a.move,a.meter])
		fresh(swap,1.1,2.99)
		play(1,H|S)
		var signaled = false
		for e in main.duel.events:
			if e.kind=="cue" and e.text.contains("三格"): signaled = true
		play(45)
		check(signaled and b.hp==100 and not a.move and not a.stock and a.vow<0 and is_equal_approx(a.meter,2.99),"insufficient_no_fallback_"+a.id)
	fresh(true)
	play(1,S)
	play(50)
	play(150,S)
	check(b.hp==80 and not a.stock,"release_held_once",[b.hp,a.stock])

func freeze_edges():
	for n in 3:
		var trigger = [F,B,G][n]
		var pledge = [F,B,C][n]
		for offset in range(5):
			fresh(false,1.18)
			play(1,pledge|S)
			play(19)
			play(6,L)
			var freeze = main.duel.freeze
			var before = [a.frame,a.vow,b.stun,main.duel.remaining]
			play(offset)
			play(1,trigger)
			if offset<4:
				play(3-offset)
				check(freeze==4 and before==[a.frame,a.vow,b.stun,main.duel.remaining],"freeze_static_%d_%d"%[trigger,offset])
				play(1)
			check(freeze==4 and a.move==["rush","evade","parry"][n] and a.vow<0,"freeze_edge_%d_%d"%[trigger,offset],[freeze,a.move,a.vow])
	for swap in [false,true]:
		fresh(swap)
		play(6,L)
		play(10 if not swap else 11,0,G)
		play(13,H,G)
		check(b.hp==95 and b.state=="block","first_guardable_"+a.id,[b.hp,b.state])
		fresh(swap)
		play(6,L)
		play(1,H)
		play(3)
		check(a.buffer==7 and a.move=="light","freeze_attack_buffer_"+a.id,[a.buffer,a.move])
		play(1)
		check(a.move==("upper" if swap else "heavy"),"resume_attack_"+a.id,a.move)

func expiring(swap, at):
	fresh(swap,1.1,3.0)
	play(1,H|S)
	play(96)
	# Approach by foot after the eight hits. No timer or stun is injected.
	for i in 65:
		if b.x-a.x<=1.2: break
		play(1,0,B)
	play(maxi(0,a.timer-at))

func deadlines():
	for swap in [false,true]:
		var cmd = S if swap else H|S
		var finisher = "ninth" if swap else "super"
		expiring(swap,1)
		var shown = main.hud._players[0].hint
		check(a.timer==1 and shown==a.info() and shown.contains("0.1"),"timer_hud_"+a.id,shown)
		play(1,cmd)
		var move = a.move
		var spent = a.meter
		play(100)
		# Ninth is a separate, non-EX hit. It earns the normal 0.35 on contact.
		check(move==finisher and spent==0 and not a.stock and not a.timer and b.hp==(62 if swap else 60) and is_equal_approx(a.meter,0.35 if swap else 0.0),"last_frame_release_"+a.id,[move,b.hp,spent,a.meter])
		expiring(swap,1)
		play(1)
		play(1,cmd)
		check(a.move==("seal" if swap else "") and a.meter==(0 if swap else 2) and not a.timer,"post_deadline_"+a.id,[a.move,a.meter])
		expiring(swap,7)
		play(6,0,L)
		var stopped = main.duel.freeze
		play(1,cmd)
		play(3)
		check(stopped==4 and a.timer==1 and a.stun>0 and a.buffer==7,"freeze_final_tick_"+a.id,[stopped,a.timer,a.stun,a.buffer])
		play(1)
		var at_zero = [a.timer,a.stock,a.buffer,a.meter]
		play(35)
		check(at_zero.slice(0,3)==[0,0,0] and not a.move and a.vow<0 and not a.stock and is_equal_approx(a.meter,0.26 if swap else 2.26),"locked_expiry_"+a.id,[at_zero,a.move,a.meter])
	fresh(true,1.1,3.0)
	play(1,H|S)
	play(110)
	b.hp = 1
	play(1,S,G)
	play(50,0,G)
	check(b.hp==1 and main.duel.winner==-1 and not a.stock,"chip_nonlethal",[b.hp,main.duel.winner])
	fresh()
	main.duel.remaining = 6
	play(6,L)
	check(main.duel.winner==0 and b.hp==95 and main.duel.remaining==0,"last_round_tick_hit",[main.duel.winner,b.hp])

func charged_chord():
	# A completed two-key shortcut should resolve to the same attack either way.
	for dir in [0,F,B,C]:
		var results = []
		for lag in [0,1,2]:
			fresh(false,1.1,1.0)
			play(1,dir|S)
			play(190)
			if lag: play(lag,dir|S)
			play(1,dir|S|G,L if dir in [B,C] else 0)
			var opened = [a.move,a.power,a.enhanced,a.meter]
			play(60)
			results.append(opened+[b.hp,a.hp])
		check(is_charged(results,dir),"charged_chord_%d"%dir,results)

func clean_match(meter):
	var d = main.duel
	if d.freeze or d.barrage or d.winner!=-1 or d.remaining!=D.TIME: return false
	if main.wins!=[0,0] or main.round_id!=1 or main.held!=[0,0] or main.edges!=[0,0]: return false
	if main.fx.paused or main.fx.bursts.size() or main.fx.shake or main.match_point: return false
	for f in d.fighters:
		if f.hp!=100 or f.meter!=meter or f.stun or f.move or f.state!="idle" or f.combo or f.safe or f.locked: return false
		if f.vow!=-1 or f.stock or f.timer or f.plate or f.buffer or f.held or f.last or f.fresh: return false
		var icon = main.hud._players[f.index]
		if icon.hp!=100 or icon.meter!=meter or icon.hint!=f.info() or icon.wins or not main.bodies[f.index].visible: return false
	return true

func quality(fast):
	main._process(1.0/60.0)
	var sun = main.stage.get_node("Sun")
	var paving = main.stage.get_node("Terrace").material_override
	return main.fast==fast and sun.shadow_enabled!=fast and (paving!=null)==fast and root.msaa_3d==(Viewport.MSAA_DISABLED if fast else Viewport.MSAA_4X)

func showcase():
	keys(0,0)
	keys(1,0)
	main._menu()
	if main.swap: tap(KEY_TAB)
	check(main.stage.name=="LanternQuay" and main.hud!=null and main.bodies.size()==2 and main.bodies[0].batches.size()==4 and main.bodies[1].batches.size()==4,"integrated_assets",[main.stage.name,main.bodies[0].batches.size(),main.bodies[1].batches.size()])
	check(quality(true),"fast_default")
	tap(KEY_F3)
	check(main.showing and main.training and main.mode=="fight" and not main.swap and clean_match(3),"demo_start")
	# Physical arrow keys are navigation shortcuts here. Test attack keys alone.
	play(212,H,L)
	var user = main.duel.fighters[0]
	check(user.vow==180 and user.hp==100 and main.duel.fighters[1].hp==100 and user.meter==3,"demo_ignore_inputs",[user.vow,user.hp])
	tap(KEY_F2)
	check(quality(false) and user.vow==180 and main.page_clock==212,"demo_quality_high")
	play(50)
	check(user.vow==-1 and main.duel.fighters[1].hp==79,"demo_charged_hit",main.duel.fighters[1].hp)
	play(68)
	check(main.showing and main.swap and main.page_clock==0 and clean_match(3),"demo_auto_next")
	play(142)
	user = main.duel.fighters[0]
	check(user.stock==9 and user.timer>0 and main.duel.fighters[1].hp==82 and "8/9" in main.hud._players[0].hint,"demo_eight",user.info())
	play(113)
	check(user.stock==0 and user.timer==0 and main.duel.fighters[1].hp==80 and main.hud._players[1].hp==80,"demo_guard_chip")
	tap(KEY_LEFT)
	check(not main.swap and main.showing and main.page_clock==0 and clean_match(3),"demo_left")
	tap(KEY_RIGHT)
	check(main.swap and main.showing and main.page_clock==0 and clean_match(3),"demo_right")
	play(100)
	tap(KEY_ESCAPE)
	check(main.mode=="menu" and not main.showing and not main.training and not main.swap and not main.hud.visible,"demo_restore_original")
	tap(KEY_TAB)
	tap(KEY_F3)
	play(100)
	tap(KEY_TAB)
	tap(KEY_F3)
	check(main.mode=="menu" and main.swap and not main.showing,"demo_restore_echo")
	tap(KEY_F3)
	play(42)
	tap(KEY_ENTER)
	check(main.training and not main.showing and main.swap and main.mode=="fight" and main.dummy==0 and clean_match(3),"demo_enter_during_barrage")
	tap(KEY_F2)
	check(quality(true) and clean_match(3),"practice_fast_again")
	play(1,F|S)
	play(34)
	var active = main.duel.fighters[0].plate>0 and main.duel.fighters[1].hp<100
	tap(KEY_R)
	check(active and clean_match(3) and main.training and not main.reset_wait,"training_plate_reset")
	play(1,H|S)
	play(102)
	active = main.duel.fighters[0].stock==9
	tap(KEY_TAB)
	check(active and clean_match(3) and not main.swap,"training_switch_ninth")
	play(1,H|S)
	play(122)
	active = main.duel.fighters[0].timer>0 and main.duel.fighters[0].meter==0
	tap(KEY_R)
	check(active and clean_match(3),"training_pledge_reset")
	main.duel.fighters[1].hp=1
	play(6,L)
	check(main.reset_wait==42,"practice_ko_wait")
	play(42)
	check(main.training and clean_match(3) and not main.reset_wait,"practice_auto_reset")
	tap(KEY_ESCAPE)
	tap(KEY_UP)
	tap(KEY_ENTER)
	check(not main.training and not main.showing and main.mode=="menu","practice_exit")

func replay_state():
	for swap in [false,true]:
		fresh(swap,1.1,3.0)
		for n in 2:
			var p = main.duel.fighters[0]
			var t = main.duel.fighters[1]
			p.meter = 3.0
			p.x = 0
			t.x = 1.1
			play(1,H|S)
			play(98)
			check((p.stock==9 if swap else p.timer>0),"dirty_round_%s_%d"%[swap,n])
			if not swap: t.hp=95
			main.duel.remaining = 1
			play(96)
			if n==0:
				check(main.wins==[1,0] and main.duel.fighters[0].timer==0 and not main.duel.fighters[0].stock and main.duel.fighters[0].meter==1,"between_rounds_%s"%swap)
				play(65)
		main._process(1.0/60)
		var result = main.mode=="result" and main.wins==[2,0] and not main.bodies[1].visible
		if swap: tap(KEY_DOWN)
		tap(KEY_ENTER)
		check(result and main.mode=="intro" and clean_match(1) and not main.training and not main.showing and not main.swap,"clean_rematch_%s"%swap)
		play(75)
		check(main.mode=="fight" and not main.duel.fighters[0].move and not main.duel.fighters[1].move,"no_input_leak_%s"%swap)

func with_guard_first():
	for dir in [0,F,B,C]:
		var samples = []
		for delay in [0,1,2]:
			fresh(false,1.1,1.0)
			play(1,dir|S)
			play(190)
			if delay: play(delay,G)
			play(1,dir|S|G,L if dir in [B,C] else 0)
			var opened = [a.move,a.power,a.enhanced,a.meter]
			play(60)
			samples.append(opened+[b.hp,a.hp])
		check(is_charged(samples,dir),"charged_guard_first_%d"%dir,samples)

func is_charged(samples,dir):
	var expected = {0:["break",74],F:["rush",77],B:["evade",74],C:["parry",71]}[dir]
	return samples[0]==[expected[0],9,true,0.0,expected[1],100] and samples[0]==samples[1] and samples[0]==samples[2]

func documented_training():
	var doc = FileAccess.get_file_as_string("res://INTERFACE.md")
	var guide = FileAccess.get_file_as_string("res://visual/overlay.gd")
	var missing = []
	for s in ["前技出盘","后技撤盘","下技蒸汽","重、前、后、防","J → K → D＋L＋I","J → K → S＋L"]:
		if not doc.contains(s): missing.append(s)
	for s in ["轻 → 轻 → 重","轻 → 重 → 前＋技＋防","轻 → 轻 → 轻 → 重","轻 → 重 → 下＋技"]:
		if not guide.contains(s): missing.append(s)
	check(missing.is_empty(),"interface_and_guide",missing)
	main._menu()
	if main.swap: tap(KEY_TAB)
	for n in 4: tap(KEY_DOWN)
	tap(KEY_ENTER)
	for n in 4:
		if main.dummy==0: break
		tap(KEY_T)
	var paths = [[L,L,H],[L,H,F|S|G],[L,L,L,H],[L,H,C|S]]
	for i in 4:
		tap(KEY_TAB if i==2 else KEY_R)
		var p = main.duel.fighters[0]
		var t = main.duel.fighters[1]
		var ready = main.training and is_equal_approx(t.x-p.x,1.19) and main.swap==(i>=2)
		for cmd in paths[i]:
			play(1,cmd)
			play(1)
			for frame in 45:
				if (p.connected and not main.duel.freeze) or not p.move: break
				play(1)
		check(ready and p.combo==paths[i].size() and t.hp==[80,72,79,75][i] and t.stun>0,"training_route_%d"%i,[p.id,p.combo,t.hp,p.meter])
