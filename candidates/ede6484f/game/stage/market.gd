@tool
extends Node3D
## 穿楼夜市. Static geometry is grouped by atlas. The tram moves as a single mesh.
const KITCHENS = preload("res://stage/kitchens.png")
const NEON = preload("res://stage/lettering.png")
const SIGNS = preload("res://stage/wayfinding.png")
const HALO = preload("res://stage/halo.gdshader")
const STEAM = preload("res://stage/steam.gdshader")
const COBALT := Color("1c1b38")
const STEEL := Color("373558")
const AMBER := Color("ffb34c")
const PEACH := Color("ffe6ab")
const WARM := Color("ff6132")
const CYAN := Color("60ffe7")
const PINK := Color("ff4d9c")
const GRAPE := Color("462339")
const DUSK := Color("252849")
const SHOP_SIGN := Color("7986a3")
const SHOP_WINDOW := Color("5c607a")
const FULL := Rect2(0,0,1,1)
var _rng := RandomNumberGenerator.new()
const START := 4.84
var _clock := START
var _rail: MeshInstance3D
var _batches := {}
var _economy := false
var _paving: Material
var _base := Vector3.ZERO
var _basis := Basis.IDENTITY
var _haze := 0.0
var _haze_color := Color("a37587")

class Batch:
	var vertices := PackedVector3Array()
	var colors := PackedColorArray()
	var coords := PackedVector2Array()
	var indices := PackedInt32Array()

	func face(a: Vector3,b: Vector3,c: Vector3,d: Vector3,tint: Color,uv: Rect2):
		var i := vertices.size()
		vertices.append(a)
		vertices.append(b)
		vertices.append(c)
		vertices.append(d)
		for j in 4: colors.append(tint)
		coords.append(uv.position)
		coords.append(Vector2(uv.end.x,uv.position.y))
		coords.append(uv.end)
		coords.append(Vector2(uv.position.x,uv.end.y))
		indices.append(i)
		indices.append(i+1)
		indices.append(i+2)
		indices.append(i)
		indices.append(i+2)
		indices.append(i+3)

	func flush(mesh: ArrayMesh, key):
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = vertices
		arrays[Mesh.ARRAY_COLOR] = colors
		arrays[Mesh.ARRAY_TEX_UV] = coords
		arrays[Mesh.ARRAY_INDEX] = indices
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		var slot := mesh.get_surface_count()-1
		if key is Shader:
			var fx := ShaderMaterial.new()
			fx.shader = key
			mesh.surface_set_material(slot,fx)
		else:
			var mat := StandardMaterial3D.new()
			mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			mat.cull_mode = BaseMaterial3D.CULL_DISABLED
			mat.vertex_color_use_as_albedo = true
			mat.vertex_color_is_srgb = true
			mat.albedo_texture = key
			# Street graphics are unlit and do not respond to the fighter lights.
			# Recess their white point and lift deep blacks into the violet haze.
			mat.albedo_color = Color(.69,.66,.73) if key else Color(.80,.77,.84)
			mat.emission_enabled = true
			mat.emission = Color(.12,.094,.146) if key else Color(.07,.052,.093)
			mesh.surface_set_material(slot,mat)

func _flush(label: String) -> MeshInstance3D:
	var inst := MeshInstance3D.new()
	inst.name = label
	var mesh := ArrayMesh.new()
	for key in _batches:
		_batches[key].flush(mesh,key)
	_batches.clear()
	inst.mesh = mesh
	inst.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(inst)
	return inst

func _face(a: Vector3,b: Vector3,c: Vector3,d: Vector3,tint: Color,key=null,uv:=FULL):
	if not _batches.has(key): _batches[key]=Batch.new()
	# Bake atmospheric perspective at construction, never over the fighters or court.
	# Station and train use the same distant mauve. The stalls keep cooler local colour.
	if key == null:
		if _haze > 0.0:
			tint = tint.lerp(_haze_color, _haze)
		else:
			tint = tint.lerp(Color("665375"), .16)
	_batches[key].face(_base+_basis*a,_base+_basis*b,_base+_basis*c,_base+_basis*d,tint,uv)

func _panel(p: Vector3,w: float,h: float,col: Color,key=null,uv:=FULL):
	var u := Vector3(w*.5,0,0)
	var v := Vector3(0,h*.5,0)
	_face(p-u+v,p+u+v,p+u-v,p-u-v,col,key,uv)

func _box(p: Vector3,w: float,h: float,d: float,col: Color):
	var x := Vector3(w*.5,0,0)
	var y := Vector3(0,h*.5,0)
	var z := Vector3(0,0,d*.5)
	_face(p-x+y+z,p+x+y+z,p+x-y+z,p-x-y+z,col)
	_face(p-x+y-z,p+x+y-z,p+x+y+z,p-x+y+z,col.lightened(.14))
	_face(p-x-y-z,p+x-y-z,p+x-y+z,p-x-y+z,col.darkened(.47))
	for side in [-1.0,1.0]:
		var edge: Vector3 = p+x*side
		_face(edge+y+z,edge+y-z,edge-y-z,edge-y+z,col.darkened(.30))

func _rod(a: Vector3,b: Vector3,r: float,col: Color,n:=6):
	var axis := (a-b).normalized()
	var right := axis.cross(Vector3.FORWARD)
	if right.length_squared()<.01: right=axis.cross(Vector3.UP)
	right=right.normalized()*r
	var up := axis.cross(right)
	var prev := right
	for i in range(1,n+1):
		var t := TAU*i/n
		var u := right*cos(t)+up*sin(t)
		_face(a+prev,a+u,b+u,b+prev,col.darkened(.17+.16*cos(t)))
		prev=u

func _glow(p: Vector3,diameter: float,c: Color,power: float):
	_panel(p,diameter,diameter,Color(c,power),HALO)

func _lantern(p: Vector3,r: float,c: Color,glow := .56):
	var prev := p+Vector3.UP*r*1.25
	var width := 0.0
	for k in range(1,11):
		var t := PI*k/10
		var pt := p+Vector3.UP*cos(t)*r*1.25
		var w := r*pow(sin(t) if k<10 else 0.0,.68)
		var color := c.lerp(PEACH,.53*pow(sin(t),3)).darkened(.45*absf(cos(t)))
		for i in 12:
			var a := Vector3(cos(i*PI/6),0,sin(i*PI/6))
			var b := Vector3(cos((i+1)*PI/6),0,sin((i+1)*PI/6))
			_face(prev+a*width,prev+b*width,pt+b*w,pt+a*w,color.darkened(.2*absf(a.x)))
			if k in [3,5,7]:
				_face(pt+a*w*1.012,pt+b*w*1.012,pt+b*w*1.012+Vector3.UP*r*.034,pt+a*w*1.012+Vector3.UP*r*.034,c.darkened(.13))
		prev=pt
		width=w
	for s in [-1,1]:
		_rod(p+Vector3.UP*s*r*1.06,p+Vector3.UP*s*r*1.34,r*.54,GRAPE,10)
	_rod(p+Vector3.DOWN*r*1.30,p+Vector3.DOWN*r*2.15,r*.125,AMBER)
	_glow(p+Vector3.BACK*r*1.06,r*6,c,glow)

func _festoon(a: Vector3,b: Vector3,sag: float,count: int,big: bool):
	var prev := a
	for i in range(1,count+1):
		var t := float(i)/count
		var p := a.lerp(b,t)+Vector3.DOWN*sag*4*t*(1-t)
		_rod(prev,p,.018 if big else .012,COBALT,4)
		prev=p
		if i==count: continue
		if big and i%4==1:
			_lantern(p-Vector3.UP*.20,.155,WARM if i%8==1 else Color("ff964e"))
		else:
			_rod(p,p-Vector3.UP*.064,.027,STEEL)
			var bulb := p-Vector3.UP*.092
			_rod(bulb+Vector3.UP*.034,bulb-Vector3.UP*.031,.042,PEACH)
			_rod(bulb-Vector3.UP*.031,bulb-Vector3.UP*.047,.031,PEACH)
			_glow(bulb+Vector3.BACK*.05,.67,AMBER if i%4 else PINK,.9)

func _fence():
	for h in [.13,.48,.91]:
		_box(Vector3(0,h,-4.95),34,.058,.081,COBALT)
	_box(Vector3(0,.942,-4.95),34,.011,.085,Color("fc9961"))
	_box(Vector3(0,.096,-4.86),34,.18,.24,STEEL)
	_box(Vector3(0,.139,-4.72),34,.023,.022,Color("f6774c"))
	for i in range(-16,17):
		var x := float(i)
		_box(Vector3(x,.51,-4.95),.069,.89,.10,COBALT)
		_box(Vector3(x,.245,-4.95),.16,.17,.17,STEEL)
		_box(Vector3(x,.974,-4.95),.098,.064,.106,AMBER)
		for j in range(1,4):
			_box(Vector3(x+j*.25,.5,-4.95),.017,.76,.03,STEEL)
	for s in [-1,1]:
		# Hang the paired exits between the lower rails, below the spring's travel.
		var pt := Vector3(s*.67,.325,-4.82)
		_box(pt,1.326,.368,.085,COBALT)
		_panel(pt+Vector3.BACK*.05,1.276,.319,Color(.675,.675,.73),SIGNS,Rect2(0,.25 if s<0 else .5,1,.25))

func _stall(side: int):
	_haze_color = Color("514561")
	_haze = .47
	var red := side<0
	var wood := GRAPE if red else Color("173652")
	var cloth := Color("c32c29") if red else Color("08748b")
	var neon := WARM if red else CYAN
	var cream := Color("f8ac62") if red else Color("f387b2")
	_base=Vector3(5.56*side,0,-4.34)
	_basis=Basis(Vector3.UP,-side*.235)
	_box(Vector3(0,1.42,-.44),3.97,2.84,1.18,wood)
	_panel(Vector3(0,1.70,.16),3.78,1.79,SHOP_WINDOW,KITCHENS,Rect2(.01,.004 if red else .505,.98,.487))
	_box(Vector3(0,.43,.59),3.96,.84,1.02,wood)
	for i in 21:
		var x := (i-10)*.183
		_box(Vector3(x,.43,1.114),.159,.77,.04,wood.lerp(cloth,_rng.randf_range(.11,.48)))
	for y in [.14,.71,.83]:
		_box(Vector3(0,y,1.155),4.08,.061,.071,wood.lightened(.09))
	_box(Vector3(0,.866,.8),4.18,.096,.95,cream.darkened(.19))
	_box(Vector3(0,.809,1.255),4.13,.032,.04,neon)
	for j in [-1,1]:
		for z in [.23,1.03]:
			_box(Vector3(j*1.932,1.34,z),.113,2.68,.124,wood)
			_box(Vector3(j*1.91,1.64,z+.068),.021,1.4,.014,cream)
		_rod(Vector3(j*1.932,2.33,1.02),Vector3(j*1.932,2.61,1.47),.038,wood)
		_lantern(Vector3(j*1.70,2.10,1.22),.209,WARM if red else PINK,.27)
	# Folded canvas awning and individually scalloped valance.
	_box(Vector3(0,2.765,-.02),4.24,.21,2.04,COBALT)
	for i in 15:
		var l := -2.175+.29*i
		var r := l+.29
		var c := cloth if i%2==0 else cream
		_face(Vector3(l,2.96,-.44),Vector3(r,2.96,-.44),Vector3(r,2.49,1.49),Vector3(l,2.49,1.49),c)
		_face(Vector3(l,2.49,1.49),Vector3(r,2.49,1.49),Vector3(r,2.35,1.49),Vector3(l,2.35,1.49),c.darkened(.20))
		_face(Vector3(l,2.35,1.49),Vector3(r,2.35,1.49),Vector3(r-.065,2.295,1.49),Vector3(l+.065,2.295,1.49),c.darkened(.25))
		_box(Vector3(l+.145,2.36,1.51),.286,.015,.017,PEACH)
	_box(Vector3(0,2.83,1.21),3.21,.79,.20,wood)
	_panel(Vector3(0,2.83,1.315),3.12,.737,SHOP_SIGN,NEON,Rect2(0,0 if red else .25,1,.25))
	var edge := -2.46*side
	_box(Vector3(edge,2.69,1.53),.57,1.21,.17,wood)
	_panel(Vector3(edge,2.69,1.627),.545,1.136,SHOP_SIGN,NEON,Rect2(0 if red else .25,.5,.25,.5))
	for y in [2.32,2.99]:
		_box(Vector3(-2.13*side,y,1.41),.72,.051,.17,STEEL)
		_box(Vector3(-1.87*side,y,.88),.08,.079,1.18,STEEL)
	_box(Vector3(-1.87*side,2.75,.68),.09,.62,.10,wood)
	_glow(Vector3(edge,2.67,1.69),1.62,neon,.09)
	_glow(Vector3(0,2.87,1.46),3.13,neon,.06)
	# Blackboard, counter wares, and lit cooking steam.
	var board := Vector3(-1.47*side,.48,1.68)
	_box(board,.55,.95,.081,wood)
	_panel(board+Vector3.BACK*.045,.509,.91,Color("ccc7db"),NEON,Rect2(.5 if red else .75,.5,.25,.5))
	for i in 7:
		var p := Vector3(side*(.69+i*.151),.92,1.019)
		var h := _rng.randf_range(.144,.29)
		_rod(p,p+Vector3.UP*h,.062,cloth if i%2 else cream,8)
		_rod(p+Vector3.UP*h,p+Vector3.UP*(h+.065),.03,AMBER)
		_rod(p+Vector3.UP*.067,p+Vector3.UP*.124,.063,PEACH)
	for i in 3:
		var y := .926+i*.103
		var x := -1.168*side
		_rod(Vector3(x,y,.89),Vector3(x,y+.107,.89),.252,Color("e68c43") if red else Color("93c9e7"),16)
		_rod(Vector3(x,y+.08,.89),Vector3(x,y+.106,.89),.258,cream,16)
	if red:
		for i in 3: _panel(Vector3(1.18+i*.091,1.699,1.21+i*.01),.49,.99,Color(1.,.91,.78,.25),STEAM)
	_base=Vector3.ZERO
	_basis=Basis.IDENTITY
	_haze = 0.0

func _tower(side: int):
	_base=Vector3(side*8.71,0,-12.80)
	var plaster := Color("966a70") if side<0 else Color("745571")
	var shade := Color("3b3358")
	# Outlying wing closes the view at either wall of the fighting lane.
	_box(Vector3(side*8.0,1.1,1.46),8.23,16.,3.11,shade)
	for k in 4:
		var u := side*(4.56+1.29*k)
		_box(Vector3(u,1.3,3.13),1.13,2.39,.22,COBALT)
		for j in 5:
			var y := .5+j*1.36
			_panel(Vector3(u,y,3.30),.84,.83,Color("7b4f6a"))
			_panel(Vector3(u,y+.29,3.31),.75,.12,Color("ef9461"))
			_box(Vector3(u,y-.45,3.27),1.03,.075,.44,plaster)
			_box(Vector3(u,y,3.30),.048,1.,.19,shade)
	# The facade wraps around the track. The portal stays open at train height.
	_box(Vector3(0,1.25,-1.46),7.9,24,1.85,shade)
	_box(Vector3(0,7.66,1.35),7.9,10,3.93,plaster)
	_box(Vector3(0,-4.40,1.35),7.9,8.82,3.93,plaster)
	_box(Vector3(side*.67,1.34,2.96),6.56,2.68,.77,shade)
	_box(Vector3(-side*3.34,1.34,3.02),1.49,2.68,.71,plaster)
	_box(Vector3(-side*4.02,1.32,2.45),.29,2.64,2.38,shade)
	_box(Vector3(-side*4.04,1.33,3.66),.26,2.65,.12,plaster.lightened(.35))
	for j in 8:
		_box(Vector3(-side*4.21,.24+j*.291,3.65),.11,.134,.09,AMBER)
	for k in 5:
		_box(Vector3(-side*(2.91+k*.178),1.29,3.48),.072,2.40,.085,shade)
	_box(Vector3(-side*3.36,1.29,3.54),.97,.12,.032,Color("e2977d"))
	_box(Vector3(-side*4.30,2.48,2.48),.52,.24,2.62,shade)
	_box(Vector3(-side*4.35,2.39,2.53),.42,.042,2.70,AMBER)
	for y in [.07,2.67]:
		_box(Vector3(0,y,1.42),8.04,.21,4.18,shade)
		_box(Vector3(0,y+.07,1.42),8.12,.067,4.22,Color("ec9e84"))
	for j in 6:
		var y := 3.48+j*1.48
		for k in 7:
			var x := (k-3)*1.1
			var lit := _rng.randf()<.39
			_box(Vector3(x,y,3.36),.90,1.04,.22,shade)
			_panel(Vector3(x,y,3.48),.73,.79,Color("d38c69") if lit else Color("494974"))
			_panel(Vector3(x,y,3.49),.046,.91,plaster)
			_box(Vector3(x,y-.446,3.52),.97,.09,.32,plaster.lightened(.11))
			if (k+j)%3==0:
				_box(Vector3(x+.33,y-.47,3.73),.39,.26,.21,Color("aa8184"))
				_panel(Vector3(x+.33,y-.47,3.85),.21,.18,shade)
		for z in [.06,1.3,2.56]:
			_box(Vector3(-side*3.99,y,z),.23,.94,.9,shade)
			_box(Vector3(-side*4.12,y,z),.05,.74,.69,Color("ffbc73") if j%2 else STEEL)
		_box(Vector3(0,y+.64,1.39),8.09,.14,4.18,plaster.lightened(.17))
	for i in 8:
		_box(Vector3(-3.82+i*1.09,6.05,3.39),.079,6.55,.155,plaster.lightened(.21))
	if side<0:
		_box(Vector3(6.29,2.85,3.68),2.02,.91,.11,COBALT)
		_panel(Vector3(6.29,2.85,3.745),1.92,.804,Color(.89,.89,.89),SIGNS,Rect2(.19,.019,.425,.218))
		_box(Vector3(5.43,2.18,3.55),.10,.55,.11,STEEL)
		_glow(Vector3(5.43,1.97,3.75),.72,WARM,.65)
		_panel(Vector3(5.43,1.97,3.73),.105,.131,WARM)
	for i in 5:
		_box(Vector3(-side*3.96,2.46,.16+i*.655),.20,.055,.23,AMBER)
	# Glazed waiting hall and vertical louvers above the lower wall.
	for i in 8:
		var x := side*(i*.79-2.07)
		_box(Vector3(x,1.44,3.41),.74,1.35,.18,COBALT)
		_panel(Vector3(x,1.445,3.52),.66,1.20,Color("614163"))
		_panel(Vector3(x,1.922,3.53),.60,.11,Color("ffbe89"))
		_panel(Vector3(x,1.12,3.53),.62,.36,STEEL)
		_panel(Vector3(x,1.39,3.54),.65,.055,AMBER)
		_box(Vector3(x,.33,3.47),.59,.26,.11,STEEL)
		_box(Vector3(x,.33,3.55),.55,.051,.11,Color("926785"))

	_base=Vector3.ZERO

func _viaduct():
	_haze_color = Color("a37587")
	_haze = .49
	for side in [-1,1]: _tower(side)
	for i in range(-2,3):
		var x := 5.85*i+2.92
		_box(Vector3(x,-4.6,-12.18),.44,8.48,.60,STEEL)
		_box(Vector3(x,-.59,-12.18),1.28,.29,.73,Color("5f486a"))
		for s in [-1,1]:
			_rod(Vector3(x,-1.36,-12.17),Vector3(x+s*.72,-.57,-12.17),.16,STEEL)
	_box(Vector3(0,-.196,-12.2),50,.59,.75,Color("684d65"))
	_box(Vector3(0,-.116,-11.81),50,.264,.065,Color("383253"))
	_box(Vector3(0,.119,-12.2),50,.062,.858,Color("ffc178"))
	_box(Vector3(0,-.435,-12.2),50,.074,.86,Color("302944"))
	for i in range(-17,18):
		_box(Vector3(i*.72,-.137,-11.753),.25,.055,.04,Color("ff996b"))
		_box(Vector3(i*.72,-.141,-11.756),.046,.439,.052,Color("76536a"))
	_haze = 0.0

func _train():
	# Keep warm passenger windows inside a cooler shell, away from the red armour.
	_haze_color = Color("a37587")
	_haze = .51
	var enamel := Color("8997af")
	var glass := Color("353154")
	var band := Color("218896")
	for j in 3:
		var x := -5.93*j
		_box(Vector3(x,1.24,0),5.72,1.77,1.25,enamel)
		_box(Vector3(x,2.165,0),5.48,.126,1.04,Color("80647c"))
		_box(Vector3(x,2.251,0),4.99,.072,.89,Color("ffb66b"))
		_box(Vector3(x,.359,0),5.61,.316,1.07,STEEL)
		_panel(Vector3(x,1.54,.64),5.71,.91,glass)
		_panel(Vector3(x,.86,.65),5.71,.39,band)
		_panel(Vector3(x,.57,.65),5.71,.07,Color("35bca6"))
		_panel(Vector3(x,2.07,.65),5.73,.065,Color("ffb76a"))
		for k in 7:
			var u := x+(k-3)*.76
			if k in [1,5]:
				_panel(Vector3(u,1.21,.662),.74,1.67,Color("66637b"))
				for s in [-1,1]:
					_panel(Vector3(u+s*.176,1.21,.672),.32,1.59,enamel)
					_panel(Vector3(u+s*.176,1.54,.68),.257,.69,glass)
					_panel(Vector3(u+s*.176,1.56,.69),.201,.55,Color("d5a383"))
			else:
				_panel(Vector3(u,1.55,.665),.656,.62,Color("b78e85"))
				_panel(Vector3(u,1.775,.67),.64,.149,Color("e8ba8f"))
				_panel(Vector3(u,1.29,.67),.64,.116,Color("92657a"))
				for s in [-1,1]:
					if _rng.randf()<.17: continue
					var pt := Vector3(u+s*.135,_rng.randf_range(1.30,1.44),.695)
					var tint := Color("65455a").lightened(_rng.randf()*.17)
					for i in 9:
						var a := TAU*i/9
						var b := TAU*(i+1)/9
						_face(pt,pt+Vector3(.083*cos(a),.107*sin(a),0),pt+Vector3(.083*cos(b),.107*sin(b),0),pt,tint)
					_panel(pt+Vector3.DOWN*.093,.113,.091,tint)
					_face(pt+Vector3(-.112,-.12,0),pt+Vector3(.115,-.12,0),Vector3(pt.x+.126,1.23,.696),Vector3(pt.x-.126,1.23,.696),tint)
				_face(Vector3(u-.12,1.855,.72),Vector3(u-.045,1.855,.72),Vector3(u-.146,1.606,.72),Vector3(u-.19,1.606,.72),Color("ffe2a6"))
		for i in 3:
			_box(Vector3(x+(i-1)*1.54,2.316,0),.98,.128,.67,Color("75637b"))
			for k in 3:
				_panel(Vector3(x+(i-1)*1.54,2.284+k*.032,.35),.81,.014,Color("383359"))
		for y in [.47,.52,1.956]: _panel(Vector3(x,y,.717),5.66,.012,Color("ffdca4"))
		if j>0: _box(Vector3(x+2.96,1.25,0),.26,1.48,1.05,STEEL)
	# Custom cross sections taper into the wraparound windscreen.
	for s in [-1.0,1.0]:
		var cab := 0.0 if s==1 else -11.86
		var strip := [0.,.085,.21,.37,.45,.77,.82,.93,1.]
		var palette := [STEEL,enamel,band,Color("269696"),glass,Color("4b4661"),enamel,AMBER]
		for i in range(8):
			for j in range(8):
				var v0: float = strip[j]
				var v1: float = strip[j+1]
				_face(_nose(cab,s,i*.125,v1),_nose(cab,s,(i+1)*.125,v1),_nose(cab,s,(i+1)*.125,v0),_nose(cab,s,i*.125,v0),palette[j].darkened(i*.014))
		_panel(Vector3(cab+s*2.42,1.573,.829),1.44,.387,Color("bcc4d9"),SIGNS,Rect2(0,.75,1,.25))
		var lamp := Vector3(cab+s*3.51,.99,.61)
		_panel(lamp,.31,.086,PEACH if s==1 else WARM)
		_glow(lamp+Vector3.BACK*.11,.78,AMBER if s==1 else WARM,.24)
	_haze = 0.0
	_rail=_flush("Monorail")
	_rail.position=Vector3(-24.+_clock*4.47,0,-12.16)

func _nose(x: float,s: float,t: float,v: float) -> Vector3:
	var profile := 1.-.58*pow(absf(v-.41)*1.68,2.)
	return Vector3(x+s*(2.848+sin(t*PI*.5)*profile),.355+v*1.77,cos(t*PI*.5)*.64)

func _greenery(x: float,z: float):
	_base = Vector3(x,0,z)
	var clay := Color("8e4240")
	_rod(Vector3.ZERO,Vector3.UP*.37,.241,clay,12)
	_rod(Vector3.UP*.31,Vector3.UP*.38,.263,Color("dd8263"),12)
	_rod(Vector3.UP*.25,Vector3.UP*.284,.246,Color("febb60"),12)
	for i in 22:
		var p := Vector3(_rng.randf_range(-.16,.16),.347,_rng.randf_range(-.15,.15))
		var a := _rng.randf_range(-PI,PI)
		var dir := Vector3(sin(a),0,cos(a))
		var off := Vector3(-dir.z,0,dir.x)*_rng.randf_range(.04,.113)
		var middle := p+dir*.21+Vector3.UP*_rng.randf_range(.17,.55)
		var end := middle+dir*_rng.randf_range(.06,.26)+Vector3.UP*_rng.randf_range(-.24,.25)
		var green := Color("133449").lerp(Color("55a46d"),_rng.randf_range(0.,.85))
		_face(p,middle+off,end,middle+Vector3.UP*.04,green)
		_face(p,middle-off,end,middle+Vector3.UP*.04,green.darkened(.33))
		_face(end,middle+off,middle+off+Vector3.UP*.012,end+Vector3.UP*.007,Color("ebae58"))
	_base=Vector3.ZERO

## Call before add_child() or between rounds. The first switch loads the bake.
## Contact shadows belong to the fighters. Viewport AA and resolution stay host-owned.
func set_performance_mode(enabled: bool) -> void:
	_economy = enabled
	if is_node_ready():
		_apply_quality()

func _apply_quality() -> void:
	if _economy and _paving == null:
		_paving = load("res://stage/baked.tres") as Material
	var use_bake := _economy and _paving != null
	$Terrace.material_override = _paving if use_bake else null
	$Sun.shadow_enabled = not use_bake

func _ready():
	_apply_quality()
	if is_instance_valid(_rail): return
	_rng.seed=258
	_viaduct()
	_flush("HillsideStation")
	_fence()
	for s in [-1,1]:
		_stall(s)
		_greenery(3.059*s,-3.63)
		_greenery(7.84*s,-2.26)
		_box(Vector3(6.82*s,2.51,-3.28),.109,5.02,.117,COBALT)
		_box(Vector3(3.87*s,2.07,-4.74),.083,4.14,.097,GRAPE)
	_festoon(Vector3(-6.82,4.99,-3.28),Vector3(6.82,4.99,-3.28),1.30,26,true)
	_festoon(Vector3(-3.87,4.12,-4.74),Vector3(3.87,4.12,-4.74),.04,17,false)
	# Warm highlights on the eaves and the wet rooftop under the signboards.
	for s in [-1,1]:
		_glow(Vector3(s*4.54,1.04,-2.23),3.45,WARM if s<0 else CYAN,.074)
		_glow(Vector3(s*5.46,2.71,-2.19),3.38,AMBER if s<0 else PINK,.060)
		_glow(Vector3(s*3.09,.25,-3.82),1.98,AMBER if s<0 else PINK,.13)
	_flush("RiverMarket")
	_train()

func _process(delta: float):
	if not is_instance_valid(_rail): return
	_clock=fmod(_clock+delta,17.0)
	_rail.position.x=-24.+_clock*4.47
