shader_type spatial;
render_mode cull_disabled, depth_draw_never, diffuse_burley, specular_schlick_ggx;
#include "res://terrain/land.gdshaderinc"

uniform float map_size;
uniform float rain = 0.;
uniform vec2 cascade;
uniform sampler2D water_mask : filter_linear, repeat_disable;
uniform sampler2D depth_map : hint_depth_texture, filter_nearest, repeat_disable;

varying vec2 p;

float waves(vec2 q) {
	return noise_at(q*vec2(1.1, 1.7) + vec2(TIME*.22, TIME*.31))
		+ .55*noise_at(q*vec2(2.7, 3.6) + vec2(-TIME*.36, TIME*.41))
		+ .25*noise_at(q*7.3 + vec2(TIME*.8, -TIME*.6));
}

void vertex() {
	p = VERTEX.xz;
}

void fragment() {
	// Continue the surface half a cell into the bank to meet the rounded ground mesh.
	if (texture(water_mask, p/map_size + .5).r < .01) { discard; }
	// The brook hurries west and calms down in the lake.
	float brook = smoothstep(37., 49., p.x);
	vec2 q = p + vec2(TIME*(.10 + brook*.9), 0.);
	q.x *= 1. - .45*brook;
	float fade = 1. - smoothstep(.02, .22, fwidth(p.x) + fwidth(p.y));
	float w = waves(q);
	vec2 tilt = vec2(waves(q + vec2(.12, 0.)) - w, waves(q + vec2(0., .12)) - w);
	float near_fall = 1. - smoothstep(1.2, 6., distance(p, cascade));
	if (rain > .01) {
		vec2 cell = floor(p*2.2);
		float phase = fract(hash21(cell) + TIME*2.1);
		vec2 hit = vec2(hash21(cell + 1.), hash21(cell + 3.))*.5 + .25;
		vec2 away = fract(p*2.2) - hit;
		float ring = 1. - smoothstep(0., .05, abs(length(away) - phase*.3));
		tilt += normalize(away + .001)*ring*(1. - phase)*rain*.3*fade;
	}
	vec3 normal = normalize(vec3(-tilt.x*(.55 + .5*near_fall)*(.25 + .75*fade), 1., -tilt.y*(.55 + .5*near_fall)*(.25 + .75*fade)));
	NORMAL = mat3(VIEW_MATRIX)*(FRONT_FACING ? normal : -normal);

	float raw = texture(depth_map, SCREEN_UV).r;
	vec4 floor_pos = INV_PROJECTION_MATRIX*vec4(SCREEN_UV*2. - 1., raw, 1.);
	floor_pos.xyz /= floor_pos.w;
	float along = max(0., VERTEX.z - floor_pos.z);
	// How deep the bed lies below this point, whatever the angle of view.
	float below = max(0., dot(VERTEX - floor_pos.xyz, (VIEW_MATRIX*vec4(0., 1., 0., 0.)).xyz));

	vec3 water = mix(vec3(.10,.50,.42), vec3(.012,.215,.265), smoothstep(.15, 2.2, below));
	water = mix(water, vec3(.006,.085,.165), smoothstep(1.8, 5.2, below));
	// A bright seam along the bank and a second one that breathes in and out.
	float lace = noise_at(q*4.6 + 3.)*.6 + noise_at(q*9.7)*.4;
	float seam = 1. - smoothstep(.04, .13, below + .10*(lace - .5));
	float beat = .30 + .10*sin(TIME*.8 + noise_at(p*.7)*7.);
	float second = (1. - smoothstep(.018, .05, abs(below - beat)))*smoothstep(.42, .58, lace);
	float froth = near_fall*smoothstep(.62 - .42*near_fall, .82 - .42*near_fall, noise_at(q*2.6 + vec2(TIME*.7, 0.))*.6 + lace*.4);
	float rapids = brook*smoothstep(.70, .80, noise_at(q*vec2(1.3, 4.6)));
	float foam = clamp(seam + .7*second + froth + .55*rapids*fade, 0., 1.);

	float fresnel = pow(1. - clamp(dot(NORMAL, VIEW), 0., 1.), 4.);
	// Little stars where a crest catches the sun.
	vec2 spark = p*5.3;
	vec2 cell = floor(spark);
	float flash = pow(max(0., sin(TIME*(1.2 + 2.*hash21(cell)) + 40.*hash21(cell + 5.))), 24.);
	vec2 star = abs(fract(spark) - .5);
	float glint = flash*step(.80, hash21(cell + 9.))*max(0., 1. - 7.*(star.x*star.y*22. + .28*(star.x + star.y)));

	ALBEDO = mix(water, vec3(.90,.96,.95), foam)*cloud_light(p, TIME);
	EMISSION = vec3(1.5, 1.4, 1.15)*glint*fade*cloud_shade;
	ROUGHNESS = mix(.07, .8, foam);
	SPECULAR = mix(.62, .1, foam);
	float body = .30 + .62*smoothstep(.0, 2.6, below) + .3*fresnel;
	ALPHA = FRONT_FACING ? clamp(max(body, foam*.95) + glint, 0., .96)*smoothstep(0., .03, along) : .32;
}
