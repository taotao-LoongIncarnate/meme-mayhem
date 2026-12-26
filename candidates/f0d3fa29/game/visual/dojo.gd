extends Node3D

# Self-contained fallback stage. Geometry is batched by material.
var groups := {}
func block(pos: Vector3, size: Vector3, color: String, bright := false):
	var key := color + str(bright)
	if not groups.has(key): groups[key] = [color,bright,[]]
	groups[key][2].append(Transform3D(Basis.from_scale(size),pos))

func _ready():
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("203357")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("adc4f7")
	env.ambient_light_energy = 0.76
	var world := WorldEnvironment.new()
	world.environment = env
	add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-47,-29,0)
	sun.light_energy = 1.65
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 24
	add_child(sun)
	var rim := DirectionalLight3D.new()
	rim.rotation_degrees = Vector3(-28,161,0)
	rim.light_color = Color("ff968c")
	rim.light_energy = 1.85
	add_child(rim)
	var sky := MeshInstance3D.new()
	var plane := QuadMesh.new()
	plane.size = Vector2(130,66)
	var sh := Shader.new()
	sh.code = """
shader_type spatial;
render_mode unshaded, fog_disabled;
void fragment(){
	vec2 p=(UV-vec2(0.5,0.49))*vec2(1.97,1.0);
	float d=length(p);
	vec3 c=mix(vec3(0.065,0.115,0.25),vec3(0.74,0.305,0.434),smoothstep(-0.235,0.045,p.y));
	c+=vec3(0.32,0.121,0.024)*exp(-d*14.0);
	float stripe=step(0.001+0.003*smoothstep(-0.03,0.045,p.y),mod(p.y,0.009));
	if(d<0.076 && (stripe>0.0 || p.y< -0.016)) c=vec3(1.0,0.77+0.14*cos(p.y*32.0),0.55);
	ALBEDO=c;
}"""
	var mat := ShaderMaterial.new()
	mat.shader = sh
	plane.material = mat
	sky.mesh = plane
	sky.position = Vector3(0,0,-32)
	add_child(sky)
	var rng := RandomNumberGenerator.new()
	rng.seed = 1451
	for layer in 2:
		for i in range(-28,29):
			var x := i * 1.15
			var z := -17.0 + layer * 7.0
			var h := rng.randf_range(0.3,3.5) + minf(absf(x)*0.29,4.0) - 1.4*layer
			block(Vector3(x,h-5,z),Vector3(1.11,10,1.0),"493957" if layer == 0 else "21263f",true)
			if i%3 == 0:
				block(Vector3(x,h+0.43,z),Vector3(0.043,0.86,0.043),"1d243d",true)
				block(Vector3(x,h+0.87,z),Vector3.ONE*0.068,"ff6158",true)
			for k in 16:
				block(Vector3(x+rng.randf_range(-0.48,0.48),h-rng.randf_range(0.2,4),z+0.52),Vector3(0.095,0.043,0.02),"c38185" if k%4 == 0 else "646089",true)
	block(Vector3(0,-0.11,0),Vector3(32,0.215,14),"1a2339")
	for i in range(-18,19):
		block(Vector3(i*0.85,0,0),Vector3(0.012,0.003,12),"40455b",true)
		block(Vector3(i*0.85,0.43,-4),Vector3(0.043,0.88,0.043),"12182a")
		block(Vector3(i*0.85,0.003,1.42),Vector3(0.27,0.009,0.055),"a5cce8",true)
	for i in range(-6,7):
		block(Vector3(0,0,i*0.85),Vector3(30,0.003,0.012),"49516c",true)
	for side in [-1,1]:
		var neon := "61eee7" if side == -1 else "ff7955"
		for h in [0.12,0.53,0.89]:
			block(Vector3(side*7.5,h,-4),Vector3(15,0.04,0.06),"121a31")
		block(Vector3(side*7.5,0.075,-3.89),Vector3(15,0.05,0.06),neon,true)
		block(Vector3(side*7.5,0.005,-1.44),Vector3(15,0.01,0.038),neon,true)
		block(Vector3(side*5.53,0.007,0),Vector3(0.048,0.01,2.81),neon,true)
		for i in 9:
			block(Vector3(side*(4.81+0.084*i),0.007,1.12),Vector3(0.044,0.01,0.22),neon,true)
	for group in groups.values():
		var inst := MultiMeshInstance3D.new()
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = BoxMesh.new()
		var material := StandardMaterial3D.new()
		material.albedo_color = Color(group[0])
		if group[1]: material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		mm.mesh.material = material
		mm.instance_count = group[2].size()
		for i in mm.instance_count: mm.set_instance_transform(i,group[2][i])
		inst.multimesh = mm
		add_child(inst)
