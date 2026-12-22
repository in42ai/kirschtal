shader_type spatial;
render_mode cull_disabled, depth_draw_never, diffuse_burley, specular_schlick_ggx;

uniform float map_size;
uniform sampler2D water_mask : filter_linear, repeat_disable;
uniform sampler2D depth_map : hint_depth_texture, filter_nearest, repeat_disable;

varying vec2 p;

void vertex() {
	p = VERTEX.xz;
}

void fragment() {
	vec2 uv = p / map_size + 0.5;
	// Continue the surface half a cell into the bank to meet the rounded ground mesh.
	float wet = texture(water_mask, uv).r;
	if (wet < 0.01) { discard; }
	vec2 flow = p + vec2(TIME * (0.32 + smoothstep(35.0, 49.0, p.x) * 0.54), 0.0);
	float a = sin(flow.x * 2.7 + 1.6 * sin(flow.y * 1.8)) + sin(p.y * 4.0 - TIME * 1.3);
	float b = sin(flow.x * 5.2 + p.y * 4.8 + a) + cos(p.y * 2.8 + TIME * 0.94);
	float highlight = smoothstep(1.48, 1.8, a) * smoothstep(0.1, 1.5, b);
	vec3 normal = normalize(vec3(a * 0.059, 1.0, b * 0.05));
	NORMAL = mat3(VIEW_MATRIX) * (FRONT_FACING ? normal : -normal);
	float fresnel = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	float raw = texture(depth_map, SCREEN_UV).r;
	vec4 floor_pos = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, raw, 1.0);
	float depth = max(0.0, VERTEX.z - floor_pos.z / floor_pos.w);
	float froth = (1.0 - smoothstep(0.065, 0.22, depth)) * smoothstep(-1.3, 0.5, b);
	vec3 shallow = vec3(0.044, 0.51, 0.45);
	vec3 deep = vec3(0.008, 0.155, 0.25);
	vec3 water = mix(shallow, deep, smoothstep(0.45, 6.4, depth));
	float sparkle = 0.62*highlight + 0.68*froth;
	ALBEDO = mix(water, vec3(0.50, 0.86, 0.97), 0.64*fresnel);
	EMISSION = vec3(0.8, 1.0, 1.0) * sparkle;
	ROUGHNESS = 0.22;
	SPECULAR = 0.42;
	ALPHA = FRONT_FACING ? clamp(0.23 + 0.42*fresnel + 0.51*smoothstep(0.0, 5.0, depth) + sparkle, 0.12, 0.94) : 0.3;
}
