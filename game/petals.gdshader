shader_type spatial;
render_mode cull_disabled, specular_disabled, shadows_disabled;

uniform float calm = 1.;
global uniform float wind;
varying vec4 tint;
varying float dot_shape;

void vertex() {
	vec4 seed = INSTANCE_CUSTOM;
	bool pollen = seed.w > .42;
	// A box of air travels with the camera, the petals themselves stay in the world.
	vec3 room = vec3(26., 9., 26.);
	vec3 way = seed.xyz*room + vec3(TIME*(.55 + .35*seed.y), pollen ? .12*sin(TIME*.4 + seed.x*30.) : -TIME*(.24 + .2*seed.z), TIME*.28)*mix(1., 2.2, clamp(wind - 1., 0., 1.));
	way.xz += .5*sin(TIME*.7*vec2(1., 1.3) + seed.zy*40.);
	vec3 eye = CAMERA_POSITION_WORLD;
	vec3 off = mod(way - eye + room*.5, room) - room*.5;
	float a = TIME*(1.4 + 2.*seed.x) + seed.y*50.;
	vec3 v = VERTEX;
	if (pollen) {
		v = (INV_VIEW_MATRIX*vec4(v.x, v.z*1.4, 0., 0.)).xyz*(.22 + .3*seed.x);
	} else {
		v.y += abs(v.x)*.5;
		float c = cos(a), s = sin(a);
		v.xy = vec2(v.x*c - v.y*s, v.x*s + v.y*c);
		c = cos(a*.6); s = sin(a*.6);
		v.yz = vec2(v.y*c - v.z*s, v.y*s + v.z*c);
	}
	// Only down in the valley, not in front of the view from above.
	float show = calm*(1. - smoothstep(9., 12.5, length(off)))*smoothstep(.5, 1.4, length(off))*(1. - smoothstep(16., 26., eye.y));
	VERTEX = (inverse(MODEL_MATRIX)*vec4(eye + off + v*show, 1.)).xyz;
	NORMAL = vec3(0., 1., 0.);
	tint = pollen ? vec4(1., .80, .38, .75) : (seed.w < .05 ? vec4(.78, .48, .06, 1.) : vec4(.96, .60 + .2*seed.x, .70 + .1*seed.x, 1.));
	dot_shape = pollen ? 1. : 0.;
}

void fragment() {
	vec2 q = UV*2. - 1.;
	float r = length(q);
	if (r > (dot_shape > .5 ? 1. : .98 - .25*max(0., q.x)*(1. - abs(q.y)))) { discard; }
	ALBEDO = tint.rgb;
	EMISSION = tint.rgb*(dot_shape > .5 ? .5 : .06);
	BACKLIGHT = tint.rgb*.4;
}
