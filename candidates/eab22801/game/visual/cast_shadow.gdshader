shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, fog_disabled, shadows_disabled;

// World-oriented local XZ. One soft union over the deck, independent of mirroring.
uniform vec4 links[12];
uniform vec4 soles[2];
uniform vec2 pressure;
uniform float lift;
uniform float density;
varying vec2 deck;
void vertex() { deck = VERTEX.xz; }

float d2(vec2 p, vec4 link) {
	vec2 v = link.zw-link.xy;
	vec2 q = p-link.xy;
	q -= v*clamp(dot(q,v)/max(dot(v,v),0.00001),0.,1.);
	return dot(q,q);
}
float soft(float d,float r,float blur) {
	return 1.-smoothstep(r*r,(r+blur)*(r+blur),d);
}
void fragment() {
	float penumbra = 0.18 + lift*0.28;
	float torso = min(d2(deck,links[0]), d2(deck,links[1]));
	float arms = min(min(d2(deck,links[2]),d2(deck,links[3])), min(d2(deck,links[4]),d2(deck,links[5])));
	float legs = min(min(d2(deck,links[6]),d2(deck,links[7])), min(d2(deck,links[8]),d2(deck,links[9])));
	float hands = min(d2(deck,links[10]),d2(deck,links[11]));
	float cast = max(soft(torso,.172,penumbra),soft(arms,.074,penumbra*.90));
	cast = max(cast,soft(hands,.104,penumbra));
	cast = max(cast,soft(legs,.093,penumbra*.65));
	cast *= density*(1.-lift*.75);
	float contact=0.;
	for(int i=0;i<2;i++){
		float foot=d2(deck,soles[i]);
		float occlusion=.48*soft(foot,.060,.20)+.44*soft(foot,.057,.068);
		contact=max(contact,pressure[i]*occlusion);
	}
	ALBEDO = vec3(.038,.024,.093);
	ALPHA = 1.-(1.-cast)*(1.-contact);
}
