# Read-only callback. All ordinary probe data and result gates remain unchanged.
var rb_log
var rb_dir=""
var rb_best={}
var rb_scores={}
var rb_tape=[]
func rb_open(folder):
	rb_dir=folder
	rb_log=FileAccess.open(folder.path_join("rebound.jsonl"),FileAccess.WRITE)
	check(rb_log!=null,"rebound log")
func rb_scan(locked):
	if locked or not active():return
	var seat=0 if h.bodies[0].role=="oath" else 1
	var f=h.duel.fighters[seat]
	if f.state!="hit" or f.frame<1:return
	var body=h.bodies[seat]
	var sk=body.skeleton
	var head_idx=body.bones["head"]
	var head_tr=sk.global_transform*sk.get_bone_global_pose(head_idx)
	var rest_head=sk.get_bone_global_rest(head_idx)
	var view=h.camera.get_camera_transform().affine_inverse()
	var row={"id":sample_id,"actor":focus,"slot":seat,"tick":tick_id,"elapsed":h.elapsed,"frame":f.frame,"stun":f.stun,"face":f.face,"freeze":h.duel.freeze,"input":masks.duplicate(),"head":{},"world":{},"camera":{},"down_mm":[]}
	var distance=0.0
	var middle=0.0
	for suffix in [".L",".R"]:
		var lid_idx=body.bones["lid"+suffix]
		var rest_lid=rest_head.affine_inverse()*sk.get_bone_global_rest(lid_idx)
		var now_lid=head_tr.affine_inverse()*(sk.global_transform*sk.get_bone_global_pose(lid_idx))
		var down_mm=1000.0*(rest_lid.origin.y-now_lid.origin.y)
		row.down_mm.append(down_mm)
		distance=maxf(distance,maxf(0.0,maxf(12.0-down_mm,down_mm-20.0)))
		middle=maxf(middle,absf(down_mm-16.0))
		# The anatomical eye axis is bone +Y. World-up and head-up may diverge.
		var gaze=(sk.global_transform*sk.get_bone_global_pose(body.bones["eye"+suffix])).basis.y.normalized()
		row.head[suffix]=vec((head_tr.basis.inverse()*gaze).normalized())
		row.world[suffix]=vec(gaze)
		row.camera[suffix]=vec((view.basis*gaze).normalized())
	rb_log.store_line(JSON.stringify(row,"",true,true))
	var targets=[]
	for space in ["head","world"]:
		var up=minf(row[space][".L"][1],row[space][".R"][1])
		var rank=[int(distance>0.0 or up<=0.0),int(distance>0.0),distance,maxf(0.0,-up),middle,-up]
		var tag=space+str(seat)
		var better=not rb_scores.has(tag)
		if not better:
			for k in rank.size():
				if rank[k]!=rb_scores[tag][k]:
					better=rank[k]<rb_scores[tag][k]
					break
		if better:
			rb_scores[tag]=rank
			targets.append(tag)
	if not targets.is_empty():
		var record=rb_full(h,seat)
		record.expression=row
		record.key_masks=rb_tape.duplicate(true)
		record.elapsed=h.elapsed
		for tag in targets:rb_best[tag]=record
func rb_finish():
	rb_log.close()
	check(rb_best.size()==4,"two seats and gaze spaces")
	for tag in rb_best:
		var record=rb_best[tag]
		var fname="rebound.%s.%d.json"%[tag,record.step]
		var stream=FileAccess.open(rb_dir.path_join(fname),FileAccess.WRITE)
		stream.store_line(JSON.stringify(record,"",true,true))
		stream.close()
		print("REBOUND ",fname," ",record.expression.id," ",record.expression.frame," ",rb_scores[tag])
