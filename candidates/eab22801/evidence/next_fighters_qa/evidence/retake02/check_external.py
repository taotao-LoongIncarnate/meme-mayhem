"""Retake02 only. Generate a private runner and adapt two obsolete visual API checks."""
from pathlib import Path
import difflib,sys
qa=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(qa))
from run import digest,replace,need
pin="eab22801856c7a8cdaafb219cc49625ebf85996c5d700eefb9b6413a5215c2cc"

def adapt(dest):
    probe=dest/"probe.gd"
    need(digest(probe)=="e2afbf24f5027e949f639229448c26505cc37fff1844ce316a640779dd5ef141","unexpected historical probe")
    old=probe.read_text(encoding="utf8")
    new=replace(old,"Viewport.MSAA_DISABLED if fast else Viewport.MSAA_4X","Viewport.MSAA_2X if fast else Viewport.MSAA_4X")
    new=replace(new,"func showcase():",'''func integrated_actor(body,role):
	if body.role!=role or not body.error.is_empty() or not body.visible or body.motion==null:return false
	if body.imported.scene_file_path!="res://fighters/"+role+".glb":return false
	if body.skeleton.get_bone_count()!=45 or body.bones.size()!=45 or body.meshes.size()!=1:return false
	var node=body.meshes[0]
	if node.skin==null or node.get_node_or_null(node.skeleton)!=body.skeleton:return false
	if node.mesh.get_surface_count()!=7 or not node.is_visible_in_tree():return false
	for i in 7:
		if not node.mesh.surface_get_format(i) & Mesh.ARRAY_FORMAT_WEIGHTS:return false
		if node.get_active_material(i)==null:return false
	return true

func showcase():''')
    new=replace(new,"main.bodies[0].batches.size()==4 and main.bodies[1].batches.size()==4",'integrated_actor(main.bodies[0],"oath") and integrated_actor(main.bodies[1],"echo")')
    new=replace(new,"main.bodies[0].batches.size(),main.bodies[1].batches.size()","main.bodies[0].role,main.bodies[1].role")
    need(old.count("check(")==new.count("check("),"assertion count")
    (dest/"visual.patch").write_bytes("".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"old/probe.gd","retake02/probe.gd")).encode())
    probe.write_bytes(new.encode())

if __name__=="__main__":
    code=(qa/"run.py").read_text(encoding="utf8")
    code=replace(code,"    path=dest/'verify.py'","    adapt(dest)\n    path=dest/'verify.py'")
    code=replace(code,"    repo=args.repo.resolve(strict=True)","    need(args.mode=='final' and args.suite=='external' and args.sha==pin,'only retake02 external')\n    repo=args.repo.resolve(strict=True)")
    exec(compile(code,str(qa/"run.py"),"exec"),dict(globals(),__file__=str(qa/"run.py")))
