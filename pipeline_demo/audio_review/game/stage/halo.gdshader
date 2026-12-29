shader_type spatial;
render_mode unshaded, cull_disabled, blend_add, depth_draw_never, fog_disabled;
void fragment() {
	float r=length(UV*2.-1.);
	float bloom=pow(max(1.0-r,0.),3.)*.67+exp(-r*r*77.)*.41;
	ALBEDO=COLOR.rgb;
	ALPHA=COLOR.a*bloom*(.955+.045*sin(2.3*TIME+VERTEX.x*1.71));
}
