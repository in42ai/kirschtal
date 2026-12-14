shader_type spatial;
render_mode cull_disabled, depth_draw_never;

void vertex() {
	float t = sqrt(UV.y);
	VERTEX.z += .9*t + .026*sin(UV.x*38.0+TIME*4.0);
	VERTEX.x *= 1.0+.12*UV.y;
}

void fragment() {
	float t = 2.0*sqrt(UV.y)-TIME*1.94;
	float wave = sin(26.0*UV.x + 0.57*sin(5.5*t)) + 0.53*sin(73.0*UV.x+2.7*t);
	float veil = sin(12.0*t+4.0*wave) * sin(5.7*t + 1.7*wave);
	float rim = smoothstep(0.35,0.5,abs(UV.x-0.5));
	float foam = smoothstep(0.65,1.0,UV.y) + 0.26*wave + 0.26*veil + rim;
	ALBEDO = mix(vec3(0.065,0.41,0.51), vec3(.79,1.0,.95),clamp(foam+.33,0.,1.));
	EMISSION = ALBEDO*.41;
	ROUGHNESS = .27;
	ALPHA = clamp(.82 + foam*.2 - rim*.4, .44, .96);
}
