extends RefCounted
## One owner per Body. Only instance overrides, never mutate imported materials.
const SURFACE := preload("res://visual/fighter_surface.gdshader")
# Profile, specular amplitude, highlight exponent, edge strength.
const PROFILES := {
	"skin": Vector4(1, .052, 11, .20),
	"warm": Vector4(1, .056, 11, .22),
	"stubble": Vector4(1, .022, 10, .13),
	"twill": Vector4(2, .034, 10, .19),
	"canvas": Vector4(3, .046, 12, .20),
	"satin": Vector4(4, .096, 15, .23),
	"chestnut": Vector4(0, .132, 17, .31),
	"hide": Vector4(0, .185, 23, .24),
	"brushed": Vector4(5, .40, 25, .32),
	"alloy": Vector4(5, .26, 22, .16),
	"enamel": Vector4(0, .042, 20, .016),
}
var _paint: Array[ShaderMaterial] = []
var _cloth: Array[ShaderMaterial] = []
# Hold lens and LED overrides until Body teardown, just like the animated paints.
var _accents: Array[BaseMaterial3D] = []
var _alt := false
var _flash := 0.0

func setup(meshes: Array[MeshInstance3D], role: String) -> void:
	_accents.clear()
	_paint.clear()
	_cloth.clear()
	_alt = false
	_flash = 0.0
	if role != "echo" and role != "oath": return
	var copies := {}
	for mi in meshes:
		if not is_instance_valid(mi) or not mi.mesh or mi.material_override: continue
		for s in mi.mesh.get_surface_count():
			var base := mi.mesh.surface_get_material(s) as BaseMaterial3D
			if not base or not (mi.mesh.surface_get_format(s) & Mesh.ARRAY_FORMAT_COLOR): continue
			if not copies.has(base): copies[base] = _surface(base, role)
			if copies[base]: mi.set_surface_override_material(s, copies[base])

func _surface(base: BaseMaterial3D, role: String) -> Material:
	var key := base.resource_name.to_lower().replace(".", " ").get_slice(" ", 1)
	if key == "citrine" and role == "echo":
		# Do not prewrite depth over the iris or reflect the sun in both faces.
		var lens := base.duplicate() as BaseMaterial3D
		lens.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		lens.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
		lens.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		lens.vertex_color_use_as_albedo = false
		lens.albedo_color = Color(.95, .61, .18, minf(.12, base.albedo_color.a))
		_accents.append(lens)
		return lens
	if key == "signal" and role == "echo":
		var led := base.duplicate() as BaseMaterial3D
		led.emission_energy_multiplier = minf(.46, base.emission_energy_multiplier)
		led.metallic_specular = .09
		_accents.append(led)
		return led
	if not PROFILES.has(key) or base.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED:
		return null
	var mat := ShaderMaterial.new()
	mat.shader = SURFACE
	mat.resource_name = base.resource_name
	var profile: Vector4 = PROFILES[key]
	if key == "enamel" and role == "echo": profile.x = 6.0
	mat.set_shader_parameter(&"finish", profile)
	if base.albedo_texture: mat.set_shader_parameter(&"cloth_map", base.albedo_texture)
	mat.set_shader_parameter(&"alternate", false)
	mat.set_shader_parameter(&"impact", 0.0)
	_paint.append(mat)
	if key == "twill" or key == "canvas": _cloth.append(mat)
	return mat

func update(alt: bool, flash: float) -> void:
	if _alt != alt:
		_alt = alt
		for mat in _cloth: mat.set_shader_parameter(&"alternate", alt)
	var amount := clampf(flash, 0.0, 1.0) if is_finite(flash) else 0.0
	if amount != _flash:
		_flash = amount
		for mat in _paint: mat.set_shader_parameter(&"impact", amount)
