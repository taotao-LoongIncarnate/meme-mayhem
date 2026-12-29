shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_opaque;

// View-space fill and a broad amber backlight above the vanishing point.
// Same four uniforms, UV and opaque pass as the previous finish.
uniform sampler2D cloth_map : source_color, hint_default_white, filter_linear_mipmap, repeat_enable;
uniform vec4 finish;
uniform bool alternate = false;
uniform float impact : hint_range(0.0, 1.0) = 0.0;
varying vec4 dye; // RGB paint. W controls only the response of subpixel details.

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
	float fine = 0.0;
	if (kind == 1) {
		// Keep freckles, lips and hand-painted contact shading.
		float warm = smoothstep(0.08, 0.38, c.r-c.b);
		c += warm * vec3(-0.004, 0.042, 0.082) * peak;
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
		// The hair loops have two dedicated paints. The gold pin, tablet,
		// shoes, eyelids and broad sculpted green locks must stay separate.
		vec3 halo = COLOR.rgb - vec3(0.138,0.582,0.307);
		vec3 wisp = COLOR.rgb - vec3(0.013,0.429,0.189);
		fine = 1.0-smoothstep(0.00005,0.00021,min(dot(halo,halo),dot(wisp,wisp)));
		c = mix(c, vec3(0.235, 0.595, 0.48), strand*0.74);
		c = mix(c, vec3(0.172,0.51,0.41), 0.86*fine);
		// No warm sparkles on near-black brows or liner, also part of Satin.
		fine = max(fine, 1.0-smoothstep(0.16,0.25,peak));
	} else if (kind == 6) {
		// The tiny gold arc is opaque Enamel paint #fff0b0, not the lens.
		// Isolate this swatch from the white of the eye, teeth and catchlights.
		vec3 diff = COLOR.rgb - vec3(1.0, 0.871, 0.433);
		c = mix(c, vec3(0.87, 0.655, 0.355), 1.0-smoothstep(0.0001,0.0009,dot(diff,diff)));
	}
	dye = vec4(c + vec3(0.022,0.023,0.035) * (1.0-smoothstep(0.03,0.30,peak)), fine);
}

void fragment() {
	vec3 texel = texture(cloth_map, UV).rgb;
	if (!OUTPUT_IS_SRGB) { texel = display_rgb(texel); }
	vec3 weave = mix(vec3(1.0), texel, 0.80);
	if (finish.x == 2.0 || finish.x == 3.0) {
		// Reuse the filtered cloth sample. Different pivots keep each
		// weave's own brightness. No new frequency or UV manipulation.
		float pivot = finish.x == 2.0 ? 0.89 : 0.79;
		weave += 0.17 * (texel - vec3(pivot));
	}
	vec3 base = dye.rgb * weave;
	vec3 n = NORMAL * inversesqrt(max(dot(NORMAL,NORMAL), 0.00001));
	float nv = dot(n, VIEW);
	// Measure the normal footprint before orienting the two-sided surface.
	// A reflection should not turn on and off as a mirrored silhouette turns.
	float stability = 1.0 / (1.0 + 1.62 * length(fwidth(n)));
	n *= smoothstep(-0.075, 0.075, nv)*2.0 - 1.0;
	float front = clamp(abs(nv),0.0,1.0);
	vec2 tangent_xy = n.xy - VIEW.xy * front;
	float side = clamp(3.7 * VIEW.x,-1.0,1.0);
	float sun = smoothstep(0.035,0.86,0.86*tangent_xy.y + 0.73*side*tangent_xy.x + 0.09*abs(tangent_xy.x));
	vec3 key = normalize(VIEW + vec3(0.27,0.88,-0.17));
	float direct = clamp(0.19 + 0.81 * dot(n,key),0.0,1.0);
	// Preserve a gradient on lit shoulders instead of flattening the top.
	float lit = direct * (1.19 - 0.19*direct);
	float under = smoothstep(0.08,0.82,-n.y);
	vec3 tone = mix(vec3(0.51,0.49,0.63),vec3(1.105,1.07,1.035),lit);
	tone *= 1.0 - 0.105*under;
	if (finish.x == 1.0) {
		// Peach terminator and soft warm bounce under the chin / arm.
		tone += vec3(0.105,0.024,0.012) * (4.0*lit*(1.0-lit));
		tone += vec3(0.075,0.037,0.019) * under;
	}
	tone = mix(tone,vec3(0.88,0.90,0.94),dye.w*0.72);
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
	float detail = stability * (1.0-0.96*dye.w);
	vec3 rgb = base * tone + glint * finish.y * gloss * detail;
	// A muted violet sky bounce separates dark gear from the rail.
	float edge = 1.0 - front;
	float amber = sun * (0.24 + 2.15*edge*edge);
	float sky = edge * (1.0-sun) * (0.31+0.21*n.y);
	rgb += finish.w * detail * (vec3(1.0,0.686,0.397)*amber + vec3(0.51,0.55,0.86)*sky);
	rgb += vec3(0.022,0.023,0.034) * (1.0-lit) * (1.0-base);
	// Soft shoulder above 80% leaves room for the hit flash.
	vec3 bright = max(rgb - 0.80, vec3(0.0));
	rgb = min(rgb, vec3(0.80)) + bright / (1.0 + 3.6*bright);
	rgb = mix(rgb, vec3(1.0,0.89,0.74), impact*0.46);
	ALBEDO = OUTPUT_IS_SRGB ? rgb : linear_rgb(rgb);
}
