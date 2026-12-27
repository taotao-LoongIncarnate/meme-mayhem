"""Fighter v1. Pure Python layout and weights, lazy Blender imports."""
from math import sqrt, isfinite

def add(a,b): return tuple(x+y for x,y in zip(a,b))
def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def mul(a,k): return tuple(x*k for x in a)
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def unit(v):
    n=sqrt(dot(v,v))
    if n<1e-7: raise ValueError("zero-length bone")
    return mul(v,1/n)
def lerp(a,b,t): return add(a,mul(sub(b,a),t))
def smooth(t):
    t=max(0,min(1,t))
    return t*t*(3-2*t)

def anchors(role, scale=1, width=1, overrides=None):
    if role not in ('oath','echo') or min(scale,width)<=0: raise ValueError((role,scale,width))
    big=role=='oath'
    p={'root':(0,0,0)}
    center=dict(pelvis=(0,0,.95),spine=(0,0,1.13),chest=(0,0,1.36),neck=(0,0,1.62),
        head=(0,-.025,1.70),crown=(0,-.025,2.06),jaw=(0,-.054,1.842),
        chin=(0,-.208,1.736),pack_socket=(0,.232,1.435),belt_socket=(0,-.218,1.06)) if big else dict(
        pelvis=(0,0,.91),spine=(0,0,1.06),chest=(0,0,1.25),neck=(0,0,1.44),
        head=(0,-.016,1.52),crown=(0,-.016,1.84),jaw=(0,-.045,1.637),
        chin=(0,-.148,1.541),pack_socket=(0,.161,1.29),belt_socket=(0,-.166,.984))
    side=dict(eye=(.078,-.196,1.91),hair=(.116,-.004,2.01),clavicle=(.08,0,1.538),
        shoulder=(.355,0,1.55),elbow=(.665,.035,1.29),wrist=(.940,-.025,1.055),palm=(1.030,-.045,.978),
        hip=(.155,0,.95),knee=(.204,-.046,.515),ankle=(.238,0,.135),toe=(.238,-.206,.065)) if big else dict(
        eye=(.068,-.162,1.696),hair=(.155,.045,1.80),clavicle=(.056,0,1.383),
        shoulder=(.235,0,1.39),elbow=(.494,.028,1.18),wrist=(.724,-.024,.989),palm=(.795,-.040,.930),
        hip=(.119,0,.91),knee=(.159,-.040,.484),ankle=(.185,0,.108),toe=(.185,-.173,.050))
    p.update(center)
    overrides=overrides or {}
    for s,sign in [('.L',1),('.R',-1)]:
        for k,(x,y,z) in side.items():p[k+s]=(x*sign,y,z)
    p.update(overrides)
    for s,sign in [('.L',1),('.R',-1)]:
        eye,w,palm,toe=[p[k+s] for k in ('eye','wrist','palm','toe')]
        axis=unit(sub(palm,w))
        spring=big and sign==1
        glove=add(w,mul(axis,.218)) if spring else palm
        p.update({k+s:v for k,v in dict(
            brow=add(eye,(0,-.003,.054 if big else .047)),
            lid=add(eye,(0,-.023,.018)),palm_socket=palm,
            prop_socket=add(palm,(0,-.055 if big else -.039,0)),
            thumb=add(lerp(w,palm,.63),(0,-.036,0)),
            fingers=add(palm,mul(axis,.026)),tip=add(palm,mul(axis,.115 if big else .096)),
            glove=glove,fist_socket=add(glove,mul(axis,.142 if spring else .064)),
            toe_tip=add(toe,(0,-.115 if big else -.092,-.013))).items()})
    bad=set(overrides)-({'root'}|set(center)|{k+s for s in ('.L','.R') for k in list(side)+['brow','lid','palm_socket','prop_socket','thumb','fingers','tip','glove','fist_socket','toe_tip']})
    if bad: raise KeyError(bad)
    p.update(overrides)
    return {k:(x*width*scale,y*scale,z*scale) for k,(x,y,z) in p.items()}

def bones(role,scale=1,width=1,overrides=None):
    p=anchors(role,scale,width,overrides)
    b={}
    def put(name,a,z,parent):
        a=p[a] if isinstance(a,str) else a
        z=p[z] if isinstance(z,str) else z
        unit(sub(z,a))
        if parent and parent not in b:raise KeyError(parent)
        b[name]=(a,z,parent)
    def short(k,parent,v):put(k,k,add(p[k],mul(v,scale)),parent)
    short('root',None,(0,0,.15))
    for n,t,parent in [('pelvis','spine','root'),('spine','chest','pelvis'),('chest','neck','spine'),
                       ('neck','head','chest'),('head','crown','neck'),('jaw','chin','head')]:put(n,n,t,parent)
    short('pack_socket','chest',(0,0,.08))
    short('belt_socket','pelvis',(0,0,.06))
    for s in ('.L','.R'):
        for name,a,t,parent in [('clavicle','clavicle','shoulder','chest'),('upper_arm','shoulder','elbow','clavicle'+s),
          ('forearm','elbow','wrist','upper_arm'+s),('hand','wrist','palm','forearm'+s),
          ('fingers','fingers','tip','hand'+s),('thigh','hip','knee','pelvis'),
          ('shin','knee','ankle','thigh'+s),('foot','ankle','toe','shin'+s),('toe','toe','toe_tip','foot'+s)]:
            put(name+s,a+s,t+s,parent)
        for n,v in [('eye',(0,-.045,0)),('brow',(0,0,.031)),('lid',(0,0,.023)),('hair',(0,.018,.092))]:
            short(n+s,'head',v)
        y=unit(sub(p['palm'+s],p['wrist'+s]))
        for n in ('thumb','palm_socket','prop_socket','glove'):
            v=add(mul(y,.05),(0,-.036,0)) if n=='thumb' else mul(y,.058)
            short(n+s,'hand'+s,v)
        short('fist_socket'+s,'glove'+s,mul(y,.055))
    return b

def axes(a,z):
    y=unit(sub(z,a))
    ref=(0,0,1) if abs(y[1])>.9 else (0,-1,0)
    zz=unit(sub(ref,mul(y,dot(y,ref))))
    x=tuple(y[(i+1)%3]*zz[(i+2)%3]-y[(i+2)%3]*zz[(i+1)%3] for i in range(3))
    return x,y,zz

def chain_weights(p,B,chain,radius=.075):
    """Successive smooth joint planes. Use separate anatomical chains for left/right."""
    if not chain or radius<=0:raise ValueError("empty chain or invalid radius")
    weights={}
    remaining=1.
    for first,second in zip(chain,chain[1:]):
        a,b,_=B[first]
        c,d,_=B[second]
        tangent=unit(add(unit(sub(b,a)),unit(sub(d,c))))
        t=smooth(.5+dot(sub(p,c),tangent)/(2*radius))
        weights[first]=remaining*(1-t)
        remaining*=t
    weights[chain[-1]]=remaining
    return {k:v for k,v in weights.items() if v>0}

def spring_weights(p,P):
    a=P['wrist.L']
    d=sub(P['glove.L'],a)
    t=min(1,max(0,dot(sub(p,a),d)/dot(d,d)))
    return {'hand.L':1-t,'glove.L':t}

def create_armature(role,scale=1,width=1,overrides=None):
    import bpy
    from mathutils import Vector
    B=bones(role,scale,width,overrides)
    ctx=bpy.context
    if ctx.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
    ctx.scene.unit_settings.system='METRIC'
    ctx.scene.unit_settings.scale_length=1.
    data=bpy.data.armatures.new('FighterRig')
    arm=bpy.data.objects.new('FighterRig',data)
    ctx.collection.objects.link(arm)
    arm['fighter_role']=role
    arm['rig_version']=1
    bpy.ops.object.select_all(action='DESELECT')
    ctx.view_layer.objects.active=arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    try:
        for name,(a,b,parent) in B.items():
            bone=data.edit_bones.new(name)
            bone.head=a
            bone.tail=b
            if parent:bone.parent=data.edit_bones[parent]
            bone.use_connect=False
            bone.align_roll(Vector(axes(a,b)[2]))
    finally:bpy.ops.object.mode_set(mode='OBJECT')
    for pb in arm.pose.bones:pb.rotation_mode='QUATERNION'
    arm.show_in_front=True
    data.display_type='STICK'
    ctx.view_layer.update()
    return arm

def normalized(weights):
    if isinstance(weights,str):weights={weights:1.}
    if any(not isfinite(v) or v<0 for v in weights.values()): raise ValueError(weights)
    items=sorted(((k,v) for k,v in weights.items() if v>1e-8),key=lambda kv:-kv[1])[:4]
    total=sum(v for k,v in items)
    if not total:raise ValueError("unweighted vertex")
    return {k:v/total for k,v in items}

def bind(obj,arm,weights):
    """Bind a mesh once. Callable receives a 3-tuple in armature rest space."""
    import bpy
    if obj.type!='MESH' or arm.type!='ARMATURE':raise TypeError("mesh, armature required")
    if obj.mode!='OBJECT' or arm.mode!='OBJECT':raise ValueError("use Object mode")
    if obj.data.users>1:obj.data=obj.data.copy()
    bpy.context.view_layer.update()
    matrix=arm.matrix_world.inverted() @ obj.matrix_world
    names=set(arm.data.bones.keys())
    batches={}
    for v in obj.data.vertices:
        w=weights(tuple(matrix@v.co)) if callable(weights) else (weights if isinstance(weights,(str,dict)) else weights[v.index])
        for name,amount in normalized(w).items():
            if name not in names:raise KeyError(name)
            batches.setdefault((name,round(amount,8)),[]).append(v.index)
    mods=[m for m in obj.modifiers if m.type=='ARMATURE']
    if len(mods)>1 or (mods and mods[0].object not in (None,arm)):raise ValueError("conflicting armature")
    for g in list(obj.vertex_groups):
        if g.name in names:obj.vertex_groups.remove(g)
    groups={name:obj.vertex_groups.new(name=name) for name in sorted({k for k,v in batches})}
    for (name,v),indices in batches.items():groups[name].add(indices,v,'REPLACE')
    world=obj.matrix_world.copy()
    obj.parent=arm
    obj.parent_type='OBJECT'
    obj.matrix_world=world
    mod=mods[0] if mods else obj.modifiers.new('FighterSkin','ARMATURE')
    mod.object=arm
    mod.use_deform_preserve_volume=False
    return obj
