shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_opaque;

// The locked side camera sees the softbox from upper right and a warm
// backlight from upper left. Shape the response here, independent of stage gain.
uniform sampler2D cloth_map : source_color, hint_default_white, filter_linear_mipmap, repeat_enable;
uniform vec4 finish;
uniform bool alternate = false;
uniform float impact : hint_range(0.0, 1.0) = 0.0;
varying vec3 dye;

vec3 display_rgb(vec3 c) {
	return mix(12.92*c, 1.055*pow(max(c, vec3(0.0)), vec3(1.0/2.4))-0.055,
		step(vec3(0.0031308), c));
}

vec3 linear_rgb(vec3 c) {
	return mix(c/12.92, pow((c+0.055)/1.055, vec3(2.4)), step(vec3(0.04045), c));
}

void vertex() {
	// Both GLBs store linear COLOR_0. Grade the paint once per vertex in display space.
	vec3 c = display_rgb(COLOR.rgb);
	float peak = max(c.r, max(c.g, c.b));
	int kind = int(finish.x);
	if (kind == 1) {
		// Keep freckles, lips and hand-painted contact shading.
		float warm = smoothstep(0.08, 0.38, c.r-c.b);
		c += warm * vec3(-0.006, 0.055, 0.088) * peak;
	} else if (kind == 2) {
		float orange = smoothstep(0.18, 0.40, c.r-c.b) * smoothstep(0.04, 0.22, c.g-c.b);
		vec3 thread = alternate ? vec3(0.12, 0.83, 1.0)*peak : c*vec3(1.09,1.13,1.02);
		c = mix(c, thread, orange);
	} else if (kind == 3) {
		// Canvas includes the white T-shirt, trousers, sneakers and violet jacket.
		float violet = smoothstep(0.09, 0.23, c.b-c.g) * smoothstep(0.025, 0.13, c.b-c.r);
		vec3 thread = alternate ? vec3(1.13, 0.71, 0.13)*peak : c*vec3(1.07,1.15,1.05);
		c = mix(c, thread, violet);
		c += vec3(0.024,0.032,0.049) * (1.0-smoothstep(0.14,0.42,peak));
	} else if (kind == 4) {
		float mint = smoothstep(0.045, 0.22, c.g-c.r);
		// The painted halo curls are subpixel tubes. Bring the palest mint
		// closer to the lock beneath them, without touching the iris or shoe.
		float strand = mint*smoothstep(0.61, 0.76, c.g)*(1.0-smoothstep(0.79,0.85,c.g));
		c += mint * vec3(0.115, 0.082, 0.101) * (1.0-0.46*peak);
		c = mix(c, vec3(0.235, 0.595, 0.48), strand*0.74);
	} else if (kind == 6) {
		// The tiny gold arc is opaque Enamel paint #fff0b0, not the lens.
		// Isolate this swatch from the white of the eye, teeth and catchlights.
		vec3 diff = COLOR.rgb - vec3(1.0, 0.871, 0.433);
		c = mix(c, vec3(0.87, 0.655, 0.355), 1.0-smoothstep(0.0001,0.0009,dot(diff,diff)));
	}
	dye = c + vec3(0.022,0.023,0.035) * (1.0-smoothstep(0.03,0.30,peak));
}

void fragment() {
	vec3 texel = texture(cloth_map, UV).rgb;
	if (!OUTPUT_IS_SRGB) { texel = display_rgb(texel); }
	vec3 base = dye * mix(vec3(1.0), texel, 0.80);
	// Orient the double-sided normal towards the viewer after negative X scaling.
	// Fade its contribution at grazing angles instead of flipping a highlight.
	vec3 n = NORMAL * inversesqrt(max(dot(NORMAL,NORMAL), 0.00001));
	float nv = dot(n, VIEW);
	n *= smoothstep(-0.11, 0.11, nv)*2.0 - 1.0;
	float stability = 1.0 / (1.0 + 1.45 * length(fwidth(n)));
	vec3 key = vec3(0.34, 0.68, 0.65);
	float lit = smoothstep(-0.36, 0.93, dot(n, key));
	float edge = 1.0 - clamp(abs(nv), 0.0, 1.0);
	float sun = smoothstep(0.14, 0.86, dot(n, vec3(-0.76,0.64,-0.19)));
	// Broad cool fill opposite the sunset. No environment or screen lookup.
	vec3 tone = mix(vec3(0.54,0.518,0.63), vec3(1.08,1.048,1.025), lit);
	float cool = max(n.x, 0.0) * (1.0-lit);
	tone += vec3(0.047,0.090,0.135) * cool;
	vec3 shine = normalize(key + VIEW);
	float gloss = pow(clamp(dot(n, shine), 0.0, 1.0), finish.z);
	vec3 glint = vec3(0.96,0.97,1.0);
	if (finish.x == 5.0) {
		// A broad horizon reflection on the spring and clasps. Thin wire
		// receives less contrast as the projected normal gradient increases.
		float band = 1.0-smoothstep(0.035,0.26,abs(n.y-0.27));
		tone *= 1.0 - 0.11*stability;
		gloss += 0.76*band;
		glint = mix(glint, base, 0.42);
	}
	vec3 rgb = base * tone + glint * finish.y * gloss * stability;
	float rim = sun * (0.24 + edge) * stability;
	rgb += vec3(1.0,0.674,0.396) * finish.w * rim;
	// Soft shoulder above 80% leaves room for the hit flash.
	vec3 bright = max(rgb - 0.80, vec3(0.0));
	rgb = min(rgb, vec3(0.80)) + bright / (1.0 + 3.6*bright);
	rgb = mix(rgb, vec3(1.0,0.89,0.74), impact*0.46);
	ALBEDO = OUTPUT_IS_SRGB ? rgb : linear_rgb(rgb);
}
