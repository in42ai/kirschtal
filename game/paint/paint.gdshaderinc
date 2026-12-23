// Shared surface of all models. UV.x picks the material, UV.y is how far the wind may
// push, UV2 the direction of the grain. All light and shade in the creases is painted
// into the vertex colours by art/clay.py. Same order as SURFACES in art/forms.py:
// cloth skin fur gloss steel gold leather wood plaster stone tile leaf enamel straw glass glow

// roughness, metal, soft rim, light through thin parts
const vec4 BODY[16] = {
	vec4(.9,0,.42,.0), vec4(.56,0,.2,.16), vec4(.88,0,.6,.0), vec4(.12,0,0,.0),
	vec4(.38,.72,0,.0), vec4(.3,.35,0,.0), vec4(.5,0,.05,.0), vec4(.74,0,.03,.0),
	vec4(.95,0,0,.0), vec4(.88,0,0,.0), vec4(.7,0,0,.0), vec4(.62,0,.14,.5),
	vec4(.16,0,0,.0), vec4(.8,0,.2,.12), vec4(.07,.1,0,.0), vec4(.3,0,0,.0) };
// detail channel, tiles per metre, painted contrast, relief
const vec4 TOUCH[16] = {
	vec4(2,5.5,.16,.0016), vec4(1,2.2,.05,.0), vec4(3,3.2,.34,.004), vec4(1,1.,.0,.0),
	vec4(1,1.7,.12,.0006), vec4(1,1.7,.1,.0005), vec4(1,3.,.22,.0016), vec4(0,1.15,.42,.004),
	vec4(1,.62,.15,.006), vec4(1,.9,.32,.009), vec4(1,1.6,.24,.004), vec4(1,2.6,.18,.0),
	vec4(1,1.,.03,.0), vec4(3,2.6,.42,.005), vec4(1,1.,.0,.0), vec4(1,1.,.0,.0) };

uniform sampler2D detail : filter_linear_mipmap, repeat_enable;
uniform vec4 tint : source_color = vec4(1.);

varying vec3 place;
varying vec3 facing;
varying vec3 grain;

#ifdef WIND
global uniform float wind;
#endif

#ifdef RIG
// Every pose turns one joint by a rotation vector and grows what hangs on it by w.
// art/forms.py numbers the joints.
instance uniform vec4 pose1 = vec4(0.);
instance uniform vec4 pose2 = vec4(0.);
instance uniform vec4 pose3 = vec4(0.);
instance uniform vec4 pose4 = vec4(0.);
instance uniform vec4 pose5 = vec4(0.);
instance uniform vec4 pose6 = vec4(0.);
instance uniform vec4 pose7 = vec4(0.);
instance uniform vec4 pose8 = vec4(0.);
instance uniform vec4 pose9 = vec4(0.);
instance uniform vec4 pose10 = vec4(0.);
instance uniform vec4 pose11 = vec4(0.);
instance uniform vec4 pose12 = vec4(0.);
instance uniform vec4 pose13 = vec4(0.);
instance uniform vec4 pose14 = vec4(0.);
instance uniform vec4 pose15 = vec4(0.);

vec4 pose(int joint) {
	switch (joint) {
		case 1: return pose1;
		case 2: return pose2;
		case 3: return pose3;
		case 4: return pose4;
		case 5: return pose5;
		case 6: return pose6;
		case 7: return pose7;
		case 8: return pose8;
		case 9: return pose9;
		case 10: return pose10;
		case 11: return pose11;
		case 12: return pose12;
		case 13: return pose13;
		case 14: return pose14;
		case 15: return pose15;
	}
	return vec4(0.);
}

// held: pivot, then the number of the joint plus its weight. Lids and pupils (6 to 9)
// turn around an eyeball that is flattened along eye.xyz to the share eye.w.
void turn(vec4 held, vec4 eye, inout vec3 v, inout vec3 n) {
	if (held.w < 1.) return;
	int joint = int(held.w);
	float weight = fract(held.w)/.96;
	vec4 p = pose(joint);
	if (p == vec4(0.)) return;
	bool ball = joint >= 6 && joint <= 9;
	vec3 d = v-held.xyz;
	if (ball) {
		d += eye.xyz*dot(d, eye.xyz)*(1./eye.w-1.);
		n += eye.xyz*dot(n, eye.xyz)*(eye.w-1.);
	}
	float angle = length(p.xyz)*weight;
	if (angle > .0001) {
		vec3 axis = normalize(p.xyz);
		float c = cos(angle);
		float s = sin(angle);
		d = d*c+cross(axis, d)*s+axis*dot(axis, d)*(1.-c);
		n = n*c+cross(axis, n)*s+axis*dot(axis, n)*(1.-c);
	}
	if (ball) {
		d += eye.xyz*dot(d, eye.xyz)*(eye.w-1.);
		n += eye.xyz*dot(n, eye.xyz)*(1./eye.w-1.);
	}
	v = held.xyz+d*(1.+p.w*weight);
}
#endif

int surface(float u) {
	return clamp(int(u*16.), 0, 15);
}

void vertex() {
	place = VERTEX;
	facing = NORMAL;
	vec2 o = UV2*2.-1.;
	grain = vec3(o, 1.-abs(o.x)-abs(o.y));
	if (grain.z < 0.) grain.xy = (1.-abs(grain.yx))*mix(vec2(-1.), vec2(1.), step(0., grain.xy));
	grain = normalize(grain);
#ifdef RIG
	turn(CUSTOM0, CUSTOM2, VERTEX, NORMAL);
	turn(CUSTOM1, CUSTOM2, VERTEX, NORMAL);
	turn(CUSTOM2, CUSTOM2, VERTEX, NORMAL);
	NORMAL = normalize(NORMAL);
#endif
#ifdef WIND
	if (UV.y > 0.) {
		vec3 at = (MODEL_MATRIX*vec4(VERTEX, 1.)).xyz;
		float gust = sin(dot(at.xz, vec2(.23, .16))-TIME*1.25+.6*sin(at.z*.21+TIME*.4));
		float sway = sin(TIME*1.9+dot(at, vec3(.8, .5, .6)));
		float flutter = sin(TIME*6.3+dot(at, vec3(5.1, 6.3, 4.7)));
		vec3 push = vec3(.55+.45*gust+.3*sway, .16*flutter-.12*gust, .35*gust+.25*sway);
		push += vec3(.13, .1, .13)*flutter;
		VERTEX += transpose(mat3(MODEL_MATRIX))*push*UV.y*.17*wind;
	}
#endif
}

void fragment() {
	int id = surface(UV.x);
	vec4 body = BODY[id];
	vec4 touch = TOUCH[id];
	vec3 g = normalize(grain);
	vec3 a = normalize(cross(g, abs(g.y) < .8 ? vec3(0,1,0) : vec3(1,0,0)));
	vec3 b = cross(g, a);
	// Three projections in the frame of the grain, the last one for cut ends. Where the
	// brush strokes are smaller than a pixel, or a projection hardly counts, none is read.
	vec3 at = vec3(dot(place, a), dot(place, b), dot(place, g))*touch.y;
	vec3 across = dFdx(at);
	vec3 down = dFdy(at);
	float close = smoothstep(.45, .2, max(length(across), length(down)))*step(.001, touch.z);
	float height = .5;
	if (close > 0.) {
		vec3 side = max(pow(abs(vec3(dot(facing, a), dot(facing, b), dot(facing, g))), vec3(5.))-.03, 0.);
		side /= side.x+side.y+side.z+.0001;
		int channel = int(touch.x);
		float sum = 0.;
		if (side.x > 0.) sum += textureGrad(detail, at.zy, across.zy, down.zy)[channel]*side.x;
		if (side.y > 0.) sum += textureGrad(detail, at.zx+.37, across.zx, down.zx)[channel]*side.y;
		if (side.z > 0.) sum += textureGrad(detail, at.xy+.71, across.xy, down.xy)[channel]*side.z;
		height = mix(.5, sum, close);
	}
	vec3 base = COLOR.rgb*tint.rgb*(1.+(height-.5)*2.*touch.z);
	// Relief from screen derivatives. Mipmaps flatten it with distance.
	vec3 n = NORMAL;
	vec3 dx = dFdx(VERTEX);
	vec3 dy = dFdy(VERTEX);
	vec3 rx = cross(dy, n);
	vec3 ry = cross(n, dx);
	float det = dot(dx, rx);
	vec3 slope = sign(det)*(dFdx(height)*rx+dFdy(height)*ry)*touch.w;
	NORMAL = normalize(abs(det)*n-slope);
	float rim = pow(1.-clamp(dot(n, VIEW), 0., 1.), 3.);
	ALBEDO = base*(1.+rim*body.z*2.2);
	ROUGHNESS = clamp(body.x-(height-.5)*.25*step(.2, body.x), .04, 1.);
	METALLIC = body.y;
	BACKLIGHT = base*body.w;
	EMISSION = id == 15 ? COLOR.rgb*tint.rgb*.95 : (id == 14 ? COLOR.rgb*.16 : vec3(0.));
}
