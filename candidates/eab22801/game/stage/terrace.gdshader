shader_type spatial;
render_mode specular_disabled, fog_disabled, ambient_light_disabled;
varying vec2 pos;

void vertex() {
	pos = VERTEX.xz;
}

float hash(vec2 p){
	vec3 a = fract(vec3(p.xyx) * vec3(0.1031,0.1030,0.0973));
	a += dot(a,a.yzx+33.33);
	return fract((a.x+a.y)*a.z);
}

float grain(vec2 p) {
	vec2 i = floor(p);
	vec2 t = fract(p);
	t = t*t*(3.0-2.0*t);
	return mix(mix(hash(i),hash(i+vec2(1.,0.)),t.x),
	           mix(hash(i+vec2(0.,1.)),hash(i+1.),t.x),t.y);
}

float stripe(float d, float width, float aa) {
	return 1.0-smoothstep(width-aa,width+aa,abs(d));
}

float pool(float x,float w){
	float u = x/w;
	return 1./(1.+u*u);
}

void fragment(){
	vec2 p=pos;
	vec2 q=vec2(p.x/1.16+0.5,p.y/0.83+0.5);
	vec2 cell=floor(q);
	vec2 f=fract(q);
	vec2 footprint=fwidth(p);
	float aa=length(footprint)*0.48;
	float rough=grain(p*vec2(4.,23.))*.48+grain(p*vec2(11.,63.))*.25+grain(p*2.)*.27;
	float grit=hash(floor(p*192.));
	float wet=smoothstep(.34,.65,grain(p*vec2(1.3,3.2))*.55+rough*.45);
	float warp=(rough-.5)*1.34+(grit-.5)*.105;
	float shine=0.30+wet*.5+.26*rough;
	vec3 col=mix(vec3(.075,.097,.198),vec3(.214,.269,.449),0.32*hash(cell)+.27*rough+.1*grit+.2);
	col *= 1.0-.28*smoothstep(1.8,4.5,abs(p.y));
	// Screen-printed brass compass and chipped lane markings.
	float r=length(p);
	float a=atan(-p.y,p.x);
	float s=mod(a+0.314159,1.256637)-.628319;
	vec2 sector=r*vec2(cos(s),abs(sin(s)));
	float star=sector.x*.29+sector.y*.83;
	float emblem=max(stripe(star-.35,.034,aa),.58*(1.-smoothstep(.29-aa,.29+aa,star)));
	emblem=max(emblem,stripe(r-1.57,.045,aa)+stripe(r-1.43,.012,aa));
	emblem=max(emblem,stripe(r-1.7,.02,aa)*step(.31,fract(a*7.63944)));
	float rail=stripe(abs(p.y)-1.92,.042,aa)+stripe(abs(p.y)-2.05,.014,aa);
	rail+=stripe(abs(p.x)-5.56,.039,aa)*step(abs(p.y),1.95);
	rail+=stripe(abs(p.y)-1.72,.084,aa)*step(.54,fract((abs(p.x)+.53*p.y)*5.))*smoothstep(3.4,4.0,abs(p.x))*step(abs(p.x),5.43);
	float ink=1.-smoothstep(.60,.75,rough*.67+grit*.33);
	col=mix(col,vec3(.89,.65,.38),ink*clamp(rail*.81+emblem*.70,0.,1.));
	// Streaked reflection bands broken up by rain and tile bevels.
	float x=p.x+warp+.10*(hash(cell)-.5);
	float center=.67-CAMERA_POSITION_WORLD.x*.14;
	float strip=pool(x-center,.95);
	vec3 light=vec3(.93,.39,.135)*(strip*.74+pool(x-center,.19)*.46);
	light+=vec3(.99,.155,.035)*(pool(x+4.5,.55)+pool(x+6.,.21));
	light+=vec3(.06,.59,.92)*pool(x-5.,.74)+vec3(.92,.11,.53)*pool(x-3.92,.28);
	light+=vec3(.97,.39,.19)*.22*pool(p.y+2.67,.35);
	float fade=1.-smoothstep(-2.3,3.7,p.y)*.72;
	col+=light*shine*fade*.66;
	vec2 edge=min(f,1.-f);
	float gap=min(edge.x*1.16,edge.y*.83);
	col *= 0.37+.63*smoothstep(.004-aa*.38,.012+aa*.38,gap);
	col += (.094+light*.37)*max(stripe(f.y-.024,.007,aa),stripe(f.x-.02,.005,footprint.x))*.7;
	float ao=1.-.4*smoothstep(2.43,4.2,-p.y);
	ao*=1.-.23*smoothstep(5.35,9.8,abs(p.x));
	// Ground the stall legs, chalkboards, and pots.
	vec2 m = vec2(abs(p.x),p.y);
	ao *= 1.-.54*exp(-length((m-vec2(3.06,-3.63))*vec2(3.,6.)));
	ao *= 1.-.58*exp(-length((m-vec2(3.75,-3.07))*vec2(2.6,6.)));
	ao *= 1.-.55*exp(-length((m-vec2(7.84,-2.26))*vec2(3.,6.)));
	ao *= 1.-.37*smoothstep(3.50,4.40,m.x)*smoothstep(2.32,3.22,-m.y)*(1.-smoothstep(7.1,7.8,m.x));
	ALBEDO=col*ao*.81;
}

void light(){
	// The backlight casts the fighters' shadows. Keep a little reflected light in shadow.
	DIFFUSE_LIGHT += vec3(1.) * ATTENUATION * (LIGHT.z < 0.0 ? 0.60 : 0.40);
}
