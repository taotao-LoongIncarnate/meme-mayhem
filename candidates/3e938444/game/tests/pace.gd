extends SceneTree
const D = preload("res://combat/duel.gd")
const Brain = preload("res://combat/brain.gd")
func _init():
	for level in [-1,0,1,2]:
		var rounds := 90 if level<0 else 24
		var ticks := 0
		var routs := 0
		var fast_hits := 0
		var same := 0
		var attacks := 0
		var wins := [0,0,0]
		var oath := 0
		var longest := 0
		for i in rounds:
			var game = D.new(i%2==1)
			var a = Brain.new(i%3,4381+i)
			var b = Brain.new(int(i/3.0)%3 if level<0 else level,8459+i)
			var previous := ["",""]
			var last_hit := [-100,-100]
			var frame := 0
			while game.winner<0 and frame<6500:
				var p := 0
				if level<0: p = a.choose(game,0)
				game.tick(p,b.choose(game,1))
				for e in game.events:
					if e.kind=="swing":
						attacks += 1
						if previous[e.i]==e.move: same += 1
						previous[e.i]=e.move
					if e.kind=="hit":
						if frame-last_hit[e.i] < 35 and game.fighters[1-e.i].combo==1: fast_hits += 1
						last_hit[e.i]=frame
				frame += 1
			ticks += frame
			longest = maxi(longest,frame)
			if game.winner<0:
				quit(1)
				return
			wins[game.winner]+=1
			if game.winner<2:
				if game.fighters[game.winner].id=="oath": oath+=1
				if game.fighters[game.winner].hp>=65: routs += 1
		print("level=",level," n=",rounds," mean=",snappedf(ticks/(60.0*rounds),0.01)," max=",snappedf(longest/60.0,0.01)," wins=",wins," oath=",oath," routs=",routs," repeat=",same,"/",attacks," quick=",fast_hits)
	quit()
