shader_type spatial;
render_mode cull_disabled, depth_draw_never, specular_schlick_ggx;
#include "res://terrain/land.gdshaderinc"

void vertex() {
	float t = sqrt(UV.y);
	VERTEX.z += .9*t + .05*sin(UV.x*19. + TIME*3.) + .04*sin(UV.x*41. - TIME*4.4)*t;
	VERTEX.x *= 1. + .16*UV.y;
}

void fragment() {
	// Water speeds up as it drops, so the strands stretch towards the pool.
	float t = 2.*sqrt(UV.y) - TIME*1.7;
	float wide = noise_at(vec2(UV.x*7., t*1.5));
	float strands = noise_at(vec2(UV.x*21. + wide*1.5, t*1.1));
	float threads = noise_at(vec2(UV.x*52., t*1.9 + 4.));
	float white = .5*strands + .3*threads + .3*wide;
	float lip = 1. - smoothstep(.0, .10, UV.y);
	float foot = smoothstep(.62, 1., UV.y);
	// Three flat tones like brush strokes laid on top of each other.
	float tone = smoothstep(.40, .46, white + .5*foot - .25*lip)*.55 + smoothstep(.62, .67, white + .45*foot - .2*lip)*.45;
	ALBEDO = mix(vec3(.05,.36,.42), vec3(.90,.98,.97), tone);
	EMISSION = ALBEDO*.12;
	ROUGHNESS = .3;
	float edge = abs(UV.x - .5)*2.;
	float torn = 1. - smoothstep(.0, .12, edge - .84 - .16*noise_at(vec2(UV.x*3., t*2.6)));
	ALPHA = clamp(.72 + .3*tone, 0., 1.)*torn*(1. - .75*smoothstep(.9, 1., UV.y));
}
