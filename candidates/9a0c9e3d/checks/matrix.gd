extends SceneTree
const DT=1./60
func _initialize():
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy" or Engine.max_fps!=60 or ProjectSettings.get_setting("display/window/vsync/vsync_mode")!=1:
		quit(2)
		return
	call_deferred("run")
func run():
	var file=FileAccess.open(OS.get_cmdline_user_args()[1],FileAccess.WRITE)
	file.store_line("group,first,reads,max_per_draw,wrong,snapshots")
	var total:=0
	var misses:=0
	var wrong_trials:=0
	var repeated:=0
	var most:=0
	var count:=0
	var names:=["menu","guide","oath","echo"]
	for group in range(1,9):
		for first in range(1,group+1):
			var g=load("res://main.tscn").instantiate()
			g.auto=true
			g.captures="cpu_only"
			root.add_child(g)
			paused=true
			var max_group:=0
			var frames:=0
			while g.elapsed<22 and frames<60:
				var n:int=first if frames==0 else group
				for i in n: g._physics_process(DT)
				g._process(n*DT)
				g.stage._process(n*DT)
				g.fx._process(n*DT)
				var before:int=g.reads.size()
				g.audit_drawn.emit()
				max_group=maxi(max_group,g.reads.size()-before)
				frames+=1
			var wrong:=0
			for i in names.size():
				if g.reads.size()<=i or g.reads[i][0]!=names[i] or g.reads[i][2]!=("menu" if i==0 else "guide") or (i>0 and g.reads[i][3]!=i-1): wrong+=1
			total+=1
			count+=g.reads.size()
			misses+=wrong
			wrong_trials+=int(wrong>0)
			most=maxi(most,max_group)
			repeated+=int(max_group>1)
			file.store_csv_line(PackedStringArray([group,first,g.reads.size(),max_group,wrong,str(g.reads)]))
			g.free()
			await process_frame
	file.close()
	print("MATRIX schedules=",total," reads=",count," max_reads=",most," repeated_trials=",repeated," wrong_trials=",wrong_trials," wrong_labels=",misses," ok=",total==36 and count==144)
	quit(0 if total==36 and count==144 else 1)
