shader_type spatial;
render_mode cull_disabled, specular_schlick_ggx;

uniform sampler2D liquid : filter_linear, repeat_disable;
uniform vec4 impacts[8];
uniform float clock;
varying vec2 uv;
varying vec3 swell;

float level(vec2 at, float center) {
	vec2 film = textureLod(liquid, at, 0.).rg;
	return mix(center, film.g/max(film.r,.00001),smoothstep(.003,.012,film.r));
}

void vertex() {
	uv = VERTEX.xz / 128.0 + INSTANCE_CUSTOM.xy;
	vec2 film = textureLod(liquid, uv, 0.0).rg;
	VERTEX.y = film.g / max(film.r, 0.00001);
	swell = vec3(0.);
	if (film.r > .002) {
		vec2 p = (uv - .5) * 128.;
		for(int i=0; i<impacts.length(); i++) {
			vec4 impact = impacts[i];
			float age = clock-impact.z;
			if (age > 1.34 || impact.w == 0.) continue;
			vec2 delta = p - impact.xy;
			float distance_from_hit = length(delta);
			float front = distance_from_hit - age * 1.88;
			float weight = impact.w*(1.-smoothstep(.04,.78,abs(front)))*(1.-smoothstep(.0,1.34,age));
			swell.xy += weight * delta/max(distance_from_hit,.1)*sin(front*13.);
			swell.z += weight * cos(front*13.);
		}
		swell = clamp(swell,vec3(-1.5),vec3(1.5));
		VERTEX.y += min(film.r*.45,.036)*swell.z;
		vec2 dx = vec2(1./512.,0.);
		float x = level(uv-dx,VERTEX.y)-level(uv+dx,VERTEX.y);
		float z = level(uv-dx.yx,VERTEX.y)-level(uv+dx.yx,VERTEX.y);
		NORMAL = normalize(vec3(x,.5,z));
	}
}

// Two overlapping phases follow the current without stretching indefinitely.
vec2 waves(vec2 p) {
	float bend = sin(p.x*3.1-p.y*1.8+clock*.49) + .58*cos(p.y*5.4+p.x*2.7-clock*.41);
	float a = sin(p.x*6.8 + 1.9*bend + clock*.63);
	float b = sin(p.y*7.7 + a + clock*.61);
	return vec2(a,b) + .35*vec2(cos(p.y*18.+bend*3.1),sin(p.x*15.+a*2.));
}

void fragment() {
	vec4 film = texture(liquid, uv);
	float d = film.r;
	if (d < .011) discard;
	vec2 p = uv * 128.;
	vec2 velocity = film.ba / max(1.,length(film.ba)*.48);
	float speed = smoothstep(.015,1.05,length(velocity));
	float phase = fract(clock * 1.55);
	vec2 ripple = mix(waves(p - velocity * phase * .645),
					  waves(p - velocity * fract(phase+.5) * .645),abs(2.*phase-1.));
	vec2 bumps = ripple*(.05+.125*speed) + swell.xy*.3;
	NORMAL = normalize(NORMAL + mat3(VIEW_MATRIX)*vec3(bumps.x,0.,bumps.y));
	float fresnel = pow(1.0-clamp(dot(NORMAL, VIEW), 0., 1.), 3.);
	float rim = 1. - smoothstep(.011,.059,d);
	ALBEDO = mix(vec3(.214,.002,.006),vec3(.068,.001,.005),smoothstep(.015,.38,d));
	ALBEDO += vec3(.064,.002,.0)*rim + vec3(.21,.066,.079)*fresnel;
	float crest = smoothstep(.86,1.28,ripple.x*.59+ripple.y*.54);
	float fringe = 1. - smoothstep(.0,.012,abs(d - .025 - .007*ripple.x));
	EMISSION = vec3(.43,.178,.14) * (crest*(.33+.94*speed) + fringe*speed*.84 + .59*smoothstep(.32,1.18,swell.z));
	ROUGHNESS = .18+.09*speed;
	SPECULAR = .54;
}
