shader_type sky;
// A painted sky. weather.gd mixes the colours, the sun or moon is the first light.

uniform vec3 zenith : source_color;
uniform vec3 horizon : source_color;
uniform vec3 haze : source_color;
uniform vec3 cloud_lit : source_color;
uniform vec3 cloud_dark : source_color;
uniform float cover = .5;
uniform float night = 0.;
uniform float gloom = 1.;
uniform float drift = 0.;

float hash21(vec2 p) {
	vec3 v = fract(p.xyx*vec3(.1031, .1030, .0973));
	v += dot(v, v.yzx + 33.33);
	return fract((v.x + v.y)*v.z);
}

float hash31(vec3 p) {
	p = fract(p*.1031);
	p += dot(p, p.zyx + 31.32);
	return fract((p.x + p.y)*p.z);
}

float noise_at(vec3 p) {
	vec3 c = floor(p);
	vec3 f = fract(p);
	f = f*f*(3. - 2.*f);
	vec2 e = vec2(0., 1.);
	return mix(
		mix(mix(hash31(c), hash31(c + e.yxx), f.x), mix(hash31(c + e.xyx), hash31(c + e.yyx), f.x), f.y),
		mix(mix(hash31(c + e.xxy), hash31(c + e.yxy), f.x), mix(hash31(c + e.xyy), hash31(c + 1.), f.x), f.y), f.z);
}

// Fair weather cumulus: one cloud at most in each cell of a belt round the valley.
// Round heads on a flat base. x is the opacity, y the light on it.
vec2 cumulus(float around, float height, float cells, float base, float salt, vec3 dir, vec2 sun) {
	float u = around*cells/TAU + salt*.37 + drift*.1*cells;
	float id = mod(floor(u), cells) + salt*17.;
	// Clouds form and dissolve as the cover changes.
	float formed = smoothstep(0., .1, cover + .33 - hash21(vec2(id, salt + 3.)));
	if (formed == 0.) {
		return vec2(0.);
	}
	float size = TAU/cells*cos(base + .3)*(.22 + .16*hash21(vec2(id, 5.)));
	vec2 p = vec2((fract(u) - .5)*TAU/cells*cos(height), height - base - .07*hash21(vec2(id, 9.)))/size;
	// Reaches past the widest cloud, everything else is blue sky.
	if (abs(p.x) > 1.25 || p.y < -.2 || p.y > 1.2) {
		return vec2(0.);
	}
	p += .055*(vec2(noise_at(dir*34.), noise_at(dir*34. + 40.)) - .5) + .03*(noise_at(dir*85.) - .5);
	float peak = .5*hash21(vec2(id, 21.)) - .25;
	float body = 0.;
	float light = 0.;
	float sum = 0.;
	for (int k = 0; k < 8; k++) {
		vec2 h = vec2(hash21(vec2(id, float(k) + 30.)), hash21(vec2(id, float(k) + 50.)));
		float x = (float(k%5) - 2.)*.36 + .16*(h.x - .5);
		float tall = 1. - min(abs(x - peak), 1.);
		float r = .13 + .22*tall + .07*h.y;
		vec2 c = vec2(x, k < 5 ? r*.35 : .24 + .36*tall*h.y);
		vec2 q = (p - c)/r;
		float inside = 1. - dot(q, q);
		body = max(body, inside);
		// The nearest heads share the shading, so their seams stay soft.
		float w = exp(7.*max(inside, -3.));
		sum += w;
		light += w*clamp(.5 + .5*dot(q, sun), 0., 1.);
	}
	float flat_base = smoothstep(-.02, .05, p.y);
	float shade = mix(light/sum, 1., .25)*smoothstep(.02, .62, p.y + .12*light/sum);
	return vec2(formed*smoothstep(0., .13, body)*flat_base, shade);
}

void sky() {
	vec3 dir = EYEDIR;
	float up = max(dir.y, 0.);
	vec3 c = mix(horizon, zenith, 1. - pow(1. - up, 3.2));
	c = mix(c, haze, smoothstep(.02, -.12, dir.y));
	float toward = 0.;
	vec3 light = vec3(0.);
	if (LIGHT0_ENABLED) {
		toward = dot(dir, LIGHT0_DIRECTION);
		light = LIGHT0_COLOR;
		// Warm bloom around the low sun, a small cold ring around the moon.
		c += light*(pow(max(toward, 0.), mix(12., 60., night))*.13 + pow(max(toward, 0.), 90.)*.35)*(1. - .7*cover*cover);
	}
	if (dir.y > -.02) {
		if (night > .01) {
			vec2 s = dir.xz/(dir.y + .55)*46.;
			vec2 cell = floor(s);
			float pick = hash21(cell);
			vec2 at = fract(s) - .25 - .5*vec2(hash21(cell + 7.), hash21(cell + 13.));
			float twinkle = .65 + .35*sin(drift*90.*(.5 + pick) + pick*400.);
			c += vec3(1., .95, .82)*step(.90, pick)*(1. - smoothstep(.0, .05 + .15*fract(pick*37.), length(at)))*twinkle*night*smoothstep(.03, .3, dir.y)*1.3;
			// A pale milky band leans over the ridge.
			float band = dot(dir, normalize(vec3(.62, .18, .76)));
			c += vec3(.075, .07, .16)*night*exp(-band*band*40.)*(.4 + noise_at(vec3(s*.12, 0.)))*smoothstep(.05, .4, dir.y);
		}
		if (toward > .999) {
			float disc = smoothstep(.99915, .9993, toward);
			vec3 face = mix(light*2.2 + .5, vec3(.96, .95, .86)*(.72 + .4*noise_at(dir*90.)), night);
			c = mix(c, face, disc);
		}
		// The zenith stays clear, and has no direction to place a cloud in.
		if (dir.y < .9) {
			float around = atan(dir.x, dir.z);
			float height = asin(clamp(dir.y, -1., 1.));
			vec3 sun = LIGHT0_ENABLED ? LIGHT0_DIRECTION : vec3(0., 1., 0.);
			// Which way the light comes from, seen on the painted sky.
			vec3 aside = normalize(vec3(dir.z, 0., -dir.x) + 1e-4);
			vec2 lean = normalize(vec2(dot(sun, aside)*.8, .75));
			// Far belts first.
			for (int i = 0; i < 3; i++) {
				float n = float(i);
				vec2 cloud = cumulus(around, height, 11. - 2.*n, .10 + .17*n + .03*n*n, n + 1., dir, lean);
				vec3 wash = mix(cloud_dark, cloud_lit, cloud.y);
				wash = mix(wash, horizon, .16 - .07*n);
				wash += light*pow(max(toward, 0.), 14.)*.18*cloud.x*(1. - cloud.y);
				c = mix(c, wash, cloud.x*.96);
			}
		}
		// Rain draws one heavy blanket over everything.
		float blanket = smoothstep(.5, .9, cover);
		if (blanket > 0.) {
			vec3 u = vec3(dir.xz/(up + .32)*1.1, 0.) + vec3(drift*2., drift, drift);
			float fold = .6*noise_at(u) + .28*noise_at(u*2.3 + 7.) + .12*noise_at(u*5.1 + 3.);
			float sheet = smoothstep(1. - blanket*1.15, 1.25 - blanket*1.15, fold);
			c = mix(c, mix(cloud_dark, cloud_lit, smoothstep(.25, .8, fold)), sheet*.94);
		}
	}
	COLOR = c*mix(1., gloom, smoothstep(-.05, .5, dir.y)*.5 + .5);
}
