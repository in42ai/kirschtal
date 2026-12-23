shader_type spatial;
render_mode cull_disabled, specular_disabled;
#include "res://terrain/land.gdshaderinc"
global uniform float wind;

varying vec3 tint;
varying float thin;

void vertex() {
	vec3 p = MODEL_MATRIX[3].xyz;
	float phase = INSTANCE_CUSTOM.r*TAU;
	float rate = mix(1.7, 3.4, INSTANCE_CUSTOM.g);
	float t = TIME*(.8 + .2*wind);
	// The same long gusts that rock the trees run visibly across the meadow.
	float gust = sin(dot(p.xz, vec2(.23, .16)) - TIME*1.25 + .6*sin(p.z*.21 + TIME*.4));
	float sway = sin(t*rate + phase);
	float flutter = sin(t*(rate + 2.8) + phase + COLOR.a*TAU);
	vec2 push = vec2(.10 + .17*gust + .07*sway, .06*cos(t*rate*.79 + phase) + .06*gust);
	push += vec2(.05, .03)*flutter*UV.x;
	// Wind travels in world space even though every plant has its own orientation.
	vec3 bend = transpose(mat3(MODEL_MATRIX))*vec3(push.x, 0., push.y)*wind;
	float lever = UV.x*VERTEX.y;
	VERTEX.xz += bend.xz*lever;
	VERTEX.y -= dot(push, push)*wind*wind*lever*.5;
	VERTEX *= 1. - smoothstep(27., 45., distance(p, CAMERA_POSITION_WORLD));
	// Take the colour of the soil at the root and catch more sun towards the tip.
	vec3 soil = turf_color(p.xz);
	soil *= mix(vec3(.86,.97,1.06), vec3(1.16,1.05,.84), INSTANCE_CUSTOM.b);
	vec3 leaf = soil*COLOR.rgb*mix(.55, 1.75, UV.x)*(1. + .16*gust*UV.x);
	tint = mix(COLOR.rgb, leaf, UV.y)*cloud_light(p.xz, TIME);
	thin = UV.x;
}

void fragment() {
	ALBEDO = tint;
	ROUGHNESS = 1.;
	// Lit like the ground it stands on, from both sides.
	NORMAL = (VIEW_MATRIX*vec4(0., 1., 0., 0.)).xyz;
}

void light() {
	float through = pow(clamp(-dot(VIEW, LIGHT), 0., 1.), 3.)*thin;
	DIFFUSE_LIGHT += (clamp(dot(NORMAL, LIGHT), 0., 1.) + .8*through)*ATTENUATION*LIGHT_COLOR/PI;
}
