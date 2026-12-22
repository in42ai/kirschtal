shader_type spatial;
render_mode diffuse_burley, specular_disabled;

uniform float map_size;
uniform sampler2D paths : hint_default_black, filter_linear, repeat_disable;

uniform sampler2D water_mask : hint_default_black, filter_linear, repeat_disable;
uniform sampler2D liquid : hint_default_black, filter_linear, repeat_disable;
uniform bool stained = false;
uniform float rain = 0.;

varying vec3 ground;
varying vec3 slope;

float hash21(vec2 p) {
	vec3 v = fract(p.xyx * vec3(0.1031, 0.1030, 0.0973));
	v += dot(v, v.yzx + 33.33);
	return fract((v.x + v.y) * v.z);
}

float noise_at(vec2 p) {
	vec2 cell = floor(p);
	vec2 f = fract(p);
	f = f*f*(3.0 - 2.0*f);
	return mix(
		mix(hash21(cell), hash21(cell + vec2(1,0)), f.x),
		mix(hash21(cell + vec2(0,1)), hash21(cell + 1.0), f.x), f.y);
}

void vertex() {
	ground = VERTEX;
	slope = NORMAL;
}

void fragment() {
	vec2 p = ground.xz;
	vec2 rock_uv = p + ground.y * vec2(0.38, 0.71);
	float broad = noise_at(p * 0.085);
	float tufts = noise_at(p * 1.25 + 0.45 * broad);
	float close = 1.0 - smoothstep(0.02, 0.10, length(fwidth(ground)));
	float flecks = mix(0.5, noise_at(rock_uv * 8.5), close);
	float grain = mix(0.5, noise_at(rock_uv * 28.0), close);
	float dapple = 0.58*broad + 0.3*tufts + 0.12*flecks;
	vec3 meadow = mix(vec3(0.082, 0.217, 0.042), vec3(0.46, 0.587, 0.108), dapple);
	float moss = smoothstep(0.50, 0.92, noise_at(rock_uv * 0.53) + 0.13*flecks);
	meadow = mix(meadow, vec3(0.072, 0.244, 0.063), moss * 0.54);
	meadow *= 0.93 + 0.13*grain + 0.13*smoothstep(0.62, 0.76, flecks);

	float stratum = ground.y + 0.47 * tufts + 0.11 * flecks;
	float veins = noise_at(vec2((p.x+p.y) * 0.48, stratum * 3.1));
	vec3 stone = mix(vec3(0.154, 0.123, 0.101), vec3(0.41, 0.364, 0.285), veins);
	stone *= 0.82 + 0.31*flecks + 0.12*grain;
	float grass = smoothstep(0.49, 0.77, slope.y + 0.12*(moss-0.5));
	vec3 natural = mix(stone, meadow, grass);

	// The lane mask is drawn in pitch coordinates, independent of mirroring.
	vec2 road = texture(paths, p/map_size + 0.5).rg;
	float wear = 0.18*(tufts - 0.5) + 0.16*(flecks - 0.5);
	vec3 clay = mix(vec3(0.42, 0.224, 0.089), vec3(0.73, 0.478, 0.209), 0.6*tufts + 0.4*flecks);
	vec2 cobble = (p + 0.033*vec2(flecks, tufts)) * vec2(2.4, 3.3);
	cobble.x += 0.5*mod(floor(cobble.y), 2.0);
	vec2 edge = abs(fract(cobble)-0.5);
	float mortar = smoothstep(0.43, 0.51, max(edge.x,edge.y) + 0.35*min(edge.x,edge.y)*min(edge.x,edge.y));
	vec3 paving = mix(vec3(0.27,0.205,0.16), vec3(0.56,0.47,0.35), hash21(floor(cobble)));
	paving *= 1.0 - 0.52*mortar*close;
	natural = mix(natural, clay, smoothstep(0.14, 0.90, road.r + wear));
	natural = mix(natural, paving, smoothstep(0.14, 0.90, road.g + wear));

	// Surface Nets stores disturbance and depth below the original sod.
	vec3 soil = mix(vec3(0.233,0.065,0.032), vec3(0.51,0.179,0.072), 0.65*veins + 0.35*flecks);
	soil *= 0.82 + 0.29*grain;
	soil = mix(soil, stone, smoothstep(0.45,0.85, COLOR.g + 0.19*veins));
	ALBEDO = mix(natural, soil, smoothstep(0.08, 0.78, COLOR.r + 0.09*wear));
	if (ground.y < -0.5) {
		float submerged = texture(water_mask, p/map_size + 0.5).r;
		float wet = submerged * smoothstep(0.85, 1.17, -ground.y);
		vec3 bed = mix(vec3(0.052,0.17,0.14), vec3(0.46,0.50,0.27), tufts*0.63 + flecks*0.37);
		float light = sin(p.x*3.1 + sin(p.y*2.7 + TIME) + TIME*0.6)
		            + cos(p.y*3.8 + 1.3*sin(p.x*1.6 - TIME*0.45));
		float caustic = 1.0 - smoothstep(0.0,0.21,abs(light + 0.22));
		ALBEDO = mix(ALBEDO, bed + caustic*vec3(0.09,0.21,0.17),wet);
	}
	ROUGHNESS = 0.92;
	if (rain > .01 && close > .01 && ground.y > -1.) {
		vec2 uv = p*1.6;
		vec2 cell = floor(uv);
		float phase = fract(hash21(cell)+TIME*2.7);
		vec2 hit = vec2(hash21(cell+1.),hash21(cell+3.))*.44+.28;
		float distance_from_ring = abs(length(fract(uv)-hit)-phase*.28);
		float ripple = (1.-smoothstep(.0,.032,distance_from_ring))*(1.-phase);
		ALBEDO *= 1.-.19*rain;
		ALBEDO += vec3(.37,.45,.53)*ripple*rain*close*grass;
		ROUGHNESS -= .44*rain;
	}
	if (stained) {
		vec2 layer = texture(liquid, p / map_size + 0.5).rg;
		if (layer.r > 0.00015 && abs(ground.y-layer.g) < .54) {
			float edge = .00048 + .00125*flecks + .00063*grain;
			float cover = smoothstep(edge*.52, edge*1.6, layer.r);
			float pool = smoothstep(.002,.012,layer.r);
			vec3 pigment = ALBEDO*vec3(.56,.064,.094) + vec3(.073,.0,.005);
			pigment = mix(pigment,vec3(.092,.001,.008),pool);
			ALBEDO = mix(ALBEDO, pigment*(.74+.42*flecks), cover);
			ROUGHNESS = mix(.92, .21, cover);
		}
	}
}
