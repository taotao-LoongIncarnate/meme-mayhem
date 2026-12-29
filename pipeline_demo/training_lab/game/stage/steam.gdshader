shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, fog_disabled;
void fragment() {
	float t=UV.y*7.+TIME*2.8+MODEL_MATRIX[3].x*1.71+VERTEX.z*3.0;
	float x=UV.x-.5+.16*sin(t)+.06*sin(1.7*t);
	float v=1.0-UV.y;
	ALBEDO=COLOR.rgb;
	ALPHA=COLOR.a*max(0.,1.-abs(x)/(.1+v*.24))*smoothstep(0.,.13,v)*(1.-v);
}
