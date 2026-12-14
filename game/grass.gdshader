shader_type spatial;
render_mode cull_disabled, specular_disabled;

void vertex() {
	vec3 p = MODEL_MATRIX[3].xyz;
	float phase = INSTANCE_CUSTOM.r * TAU;
	float rate = mix(1.7, 3.8, INSTANCE_CUSTOM.g);
	float blade = INSTANCE_CUSTOM.a;
	float gust = sin(dot(p.xz, vec2(.37, .22)) - TIME * 1.53 + .46 * sin(p.z * .54 + TIME));
	float sway = sin(TIME * rate + phase);
	float flutter = sin(TIME * (rate + 2.8) + phase + COLOR.a * TAU);
	vec2 wind = vec2(.055 + .081 * gust + .073 * sway, .062 * cos(TIME * rate * .79 + phase));
	wind += vec2(.051, .031) * flutter * blade;
	// Wind travels in world space even though every plant has its own orientation.
	vec3 bend = transpose(mat3(MODEL_MATRIX)) * vec3(wind.x, 0., wind.y);
	VERTEX.xz += bend.xz * VERTEX.y * mix(1., smoothstep(.0, .35, VERTEX.y), blade);
	VERTEX *= 1. - smoothstep(25., 43., distance(p, CAMERA_POSITION_WORLD));
	COLOR.rgb *= mix(vec3(.74, .94, 1.), vec3(1.34, 1.15, .81), INSTANCE_CUSTOM.b);
	NORMAL = vec3(0.,1.,0.);
}

void fragment() {
	ALBEDO = COLOR.rgb;
	ROUGHNESS = .97;
}
