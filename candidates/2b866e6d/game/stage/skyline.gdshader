shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled, depth_draw_never;
uniform sampler2D river : source_color, filter_linear_mipmap, repeat_disable;
varying vec2 panorama;

void vertex() {
	// Pin the painted horizon to the distant skyline. Leave slight camera parallax.
	POSITION = vec4(UV.x * 2.0 - 1.0, UV.y * 2.0 - 1.0, CLIP_SPACE_FAR, 1.0);
	vec3 eye = INV_VIEW_MATRIX[3].xyz;
	float pitch = INV_VIEW_MATRIX[2].y;
	float zoom = clamp(0.8 + 0.50 / PROJECTION_MATRIX[1][1], 0.86, 1.07);
	panorama = (UV - vec2(0.50, 0.245)) * vec2(1.35, 1.71) * zoom;
	panorama += vec2(0.506 + eye.x * 0.019, 0.446 + (pitch - 0.145) * 0.45);
}
void fragment(){
	vec3 c = texture(river, panorama).rgb;
	// Roll from the sun into cooler foothills and bridge lights in panorama space.
	c = mix(c, vec3(0.155,0.19,0.38), 0.52 * smoothstep(0.415,0.65,panorama.y));
	ALBEDO = mix(c,vec3(.44,.285,.392),.16);
}
