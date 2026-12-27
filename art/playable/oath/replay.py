# Apply the captured game poses from the first joint review to today's body.
trace=Path(os.environ.get('OATH_TRACE',Path(__file__).resolve().parent/'inputs/run-20261227-150655-629317/poses.json'))
if trace.is_file():
    conv=Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))
    def transform(v):
        return Matrix([list(a)+[int(i==3)] for i,a in enumerate(v)]).transposed()
    for row in json.loads(trace.read_bytes()):
        if row['step'] not in [282,894] or row['mirror']:continue
        skeleton=next(p for p in row['actors'] if p['id']=='oath')['skeletons'][0]
        def global_bones(data):
            out={}
            def solve(n):
                if n not in out:
                    parent=skeleton['parents'][n];m=transform(data[n])
                    out[n]=solve(parent)@m if parent else m
                return out[n]
            return {k:solve(k) for k in data}
        rest=global_bones(skeleton['rest']);pose=global_bones(skeleton['local'])
        ts={}
        for k in pose:
            name=k.replace('_L','.L').replace('_R','.R')
            ts[name]=conv@pose[k]@rest[k].inverted()@conv.inverted()@arm.data.bones[name].matrix_local
        for b in arm.pose.bones:
            local=b.bone.matrix_local.inverted()
            if b.parent:local=local@b.parent.bone.matrix_local@ts[b.parent.name].inverted()
            b.matrix_basis=local@ts[b.name]
        update()
        shot('replay-'+str(row['step']),(.16,-.47,.96),-80,7,3.78,1050,680)
        zero()
    # Newer headless motion capture. Keep the director's original frame names above.
    followup=trace.parents[1]/'run-20261227-152609-100837'/'poses.json'
    if followup.exists() and followup!=trace and 'detail' in ARGS:
        for row in json.loads(followup.read_bytes()):
            if row['step'] not in [282,894] or row['mirror']:continue
            skeleton=next(p for p in row['actors'] if p['id']=='oath')['skeletons'][0]
            rest=global_bones(skeleton['rest']);pose=global_bones(skeleton['local'])
            targets={}
            for k in pose:
                name=k.replace('_L','.L').replace('_R','.R')
                targets[name]=conv@pose[k]@rest[k].inverted()@conv.inverted()@arm.data.bones[name].matrix_local
            for b in arm.pose.bones:
                local=b.bone.matrix_local.inverted()
                if b.parent:local=local@b.parent.bone.matrix_local@targets[b.parent.name].inverted()
                b.matrix_basis=local@targets[b.name]
            update()
            shot('motion-'+str(row['step']),(.16,-.22,.97),-80,7,3.25,960,680)
            zero()
