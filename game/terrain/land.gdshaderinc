// What the soil, the grass on it and the lake have in common.
// How strongly passing clouds shade the valley, weather.gd turns it down at night and in the rain.
global uniform float cloud_shade;

float hash21(vec2 p) {
	vec3 v = fract(p.xyx * vec3(.1031, .1030, .0973));
	v += dot(v, v.yzx + 33.33);
	return fract((v.x + v.y) * v.z);
}

float noise_at(vec2 p) {
	vec2 cell = floor(p);
	vec2 f = fract(p);
	f = f*f*(3. - 2.*f);
	return mix(
		mix(hash21(cell), hash21(cell + vec2(1,0)), f.x),
		mix(hash21(cell + vec2(0,1)), hash21(cell + 1.), f.x), f.y);
}

// Slow drift from mossy green through fresh green to sunburnt yellow. Blades take it at their root.
vec3 turf_color(vec2 p) {
	float broad = noise_at(p*.062);
	float patches = noise_at(p*.21 + 3.*broad);
	vec3 c = mix(vec3(.082,.190,.036), vec3(.185,.310,.050), smoothstep(.12,.72,.6*broad + .4*patches));
	c = mix(c, vec3(.36,.385,.085), .7*smoothstep(.58,.95,.45*broad + .55*noise_at(p*.13 + 41.)));
	return mix(c, vec3(.045,.150,.055), .6*smoothstep(.62,.9,noise_at(p*.33 + 17.)));
}

// Soft cloud shadows wander over the meadow, violet rather than grey.
vec3 cloud_light(vec2 p, float time) {
	vec2 q = p*.021 + vec2(time*.012, time*.007);
	float c = .66*noise_at(q) + .34*noise_at(q*2.3 + 7.);
	return mix(vec3(1.), vec3(.56,.58,.74), cloud_shade*smoothstep(.5,.72,c));
}
