shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;

uniform float clock;
uniform float strength;
uniform bool rain;
uniform vec3 center;
varying float intensity;

void vertex() {
	vec3 seed = INSTANCE_CUSTOM.xyz;
	if (rain) {
		// Follow the camera without moving individual raindrops when panning.
		float t = fract(seed.y - clock * (.72 + seed.x * .27));
		vec2 wind = vec2(3.2, 1.5);
		vec2 p = mod(seed.xz * 60. - center.xz + 30., 60.) - 30.;
		vec3 anchor = center + vec3(p.x,t * 31. - 10.,p.y);
		VERTEX.xz -= wind * (VERTEX.y / 31. + t);
		VERTEX += anchor;
		intensity = (.32 + .26 * seed.z) * strength * (1.-smoothstep(19.,29.,length(p)));
	} else {
		float beat = clock * (1.2 + seed.x * 2.2) + seed.z * 50.;
		VERTEX += vec3(cos(beat*.41),.58*sin(beat*.87),sin(beat*.55));
		intensity = smoothstep(.2,.8,sin(beat)) * strength;
	}
}

void fragment() {
	ALBEDO = rain ? vec3(.71,.86,1.) : vec3(1.7,2.1,.37);
	ALPHA = intensity;
}
