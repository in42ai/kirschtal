shader_type spatial;
render_mode cull_disabled, specular_disabled;

uniform float calm = 1.;
varying vec3 tint;

void vertex() {
	vec4 seed = INSTANCE_CUSTOM;
	float t = TIME*(.32 + .2*seed.x) + seed.y*70.;
	// A wandering loop with hops in it. Now and then one glides with open wings.
	vec3 at = vec3(sin(t) + .45*sin(t*2.3 + seed.z*9.), 0., cos(t*.83) + .4*sin(t*1.9))*(1.2 + 1.8*seed.w);
	at.y = .35*sin(t*3.1) + .16*sin(t*7.7);
	vec2 way = vec2(cos(t) + 1.035*cos(t*2.3 + seed.z*9.), -.83*sin(t*.83) + .76*cos(t*1.9));
	vec2 dir = normalize(way + .0001);
	float rest = smoothstep(.55, .9, sin(t*.9 + seed.x*20.));
	float flap = mix(sin(TIME*(19. + 9.*seed.z) + seed.y*40.)*1.05 + .35, .5 + .2*sin(TIME*2.5), rest);
	vec3 v = VERTEX;
	float reach = abs(v.x);
	v.x = sign(v.x)*reach*cos(flap);
	v.y += reach*sin(flap) + .012*sin(TIME*19. + seed.y*40.);
	v.xz = vec2(v.x*dir.y + v.z*dir.x, -v.x*dir.x + v.z*dir.y);
	VERTEX = v*(1.05 + .5*seed.x)*step(.05, calm) + at;
	int kind = int(seed.z*3.99);
	vec3 base = kind == 0 ? vec3(.95,.78,.10) : (kind == 1 ? vec3(.93,.90,.80) : (kind == 2 ? vec3(.12,.32,.85) : vec3(.88,.22,.03)));
	vec3 rim = kind == 1 ? vec3(.35,.30,.25) : vec3(.035,.018,.04);
	tint = mix(base, rim, smoothstep(.62, 1., UV.y)*smoothstep(.45, .8, UV.x) + step(UV.x, .001));
}

void fragment() {
	if (calm < .05) { discard; }
	ALBEDO = tint;
	BACKLIGHT = tint*.5;
}
