shader_type spatial;
render_mode cull_disabled, specular_schlick_ggx;

uniform float map_size;
uniform sampler2D liquid : filter_linear, repeat_disable;
uniform sampler2D previous : filter_linear, repeat_disable;
uniform float blend_level = 1.;
uniform vec4 impacts[8];
uniform float clock;
varying vec2 p;
varying float thickness;
varying vec2 current;
varying vec3 swell;

// Interpolate between two complete solver steps. The latest bed stays put
// during the blend, even when a shovel changes its height by several metres.
vec2 column(vec2 uv) {
	vec2 cell = textureLod(liquid, uv, 0.).rg;
	cell.r = mix(textureLod(previous, uv, 0.).r,cell.r,blend_level);
	return cell;
}

// Accentuate the curved wetting front. Outer vertices dip under the ground
// so that even a low camera sees a closed rim instead of an exposed plane.
float surface(vec2 cell) {
	float edge = smoothstep(.0018,.024,cell.r);
	return cell.g + cell.r + mix(-.011,.033,edge);
}

void vertex() {
	vec2 uv = VERTEX.xz / map_size + INSTANCE_CUSTOM.xy;
	p = (uv - .5) * map_size;
	// Four bilinear taps smooth the square cells and supply both slopes.
	vec2 dx = vec2(.105,-.105)/map_size;
	vec2 nw = column(uv-dx.xx);
	vec2 ne = column(uv+dx);
	vec2 sw = column(uv-dx);
	vec2 se = column(uv+dx.xx);
	vec2 film = column(uv);
	// In a deep pool the bed and depth must be sampled at the very same
	// point. Otherwise the wall of an excavation protrudes through its water.
	float average = (nw.r+ne.r+sw.r+se.r)*.25;
	film.r = mix(average,film.r,smoothstep(.04,.16,average));
	thickness = film.r;
	VERTEX.y = surface(film);
	current = vec2(0.);
	swell = vec3(0.);
	if (thickness > .0001) {
		vec2 left = (nw+sw)*.5;
		vec2 right = (ne+se)*.5;
		vec2 back = (nw+ne)*.5;
		vec2 front = (sw+se)*.5;
		vec2 slope = vec2(surface(left)-surface(right),surface(back)-surface(front));
		NORMAL = normalize(vec3(slope.x,.21,slope.y));

		// Pressure gradient before the cosmetic rim lift gives the downhill
		// direction. Carry the crests along it instead of scrolling a decal.
		current = vec2(dot(left-right,vec2(1.)),dot(back-front,vec2(1.)))*9.;
		current /= max(1.,length(current)*.56);
		float edge = smoothstep(.002,.026,film.r);
		for(int i=0; i<impacts.length(); i++) {
			vec4 impact = impacts[i];
			float age = clock-impact.z;
			if (age > 1.65 || impact.w == 0.) continue;
			vec2 delta = p - impact.xy;
			float distance_from_hit = length(delta);
			float radius = distance_from_hit - age * 1.93;
			float weight = impact.w*(1.-smoothstep(.06,.91,abs(radius)))*(1.-smoothstep(.0,1.65,age));
			swell.xy += weight * delta/max(distance_from_hit,.1)*sin(radius*12.);
			swell.z += weight * cos(radius*12.);
		}
		swell = clamp(swell,vec3(-1.5),vec3(1.5));
		vec2 wave = vec2(sin(p.x*4.3-clock*1.72),cos(p.y*6.2+clock*1.95));
		float crest = dot(sin(p*8.-sign(current)*clock*9.),abs(current));
		VERTEX.y += edge * (min(.074,.015+film.r*.49)*swell.z
		             + .012*crest + .006*wave.x*wave.y);
	}
}

// Two overlapping phases follow the current without stretching indefinitely.
vec2 waves(vec2 pos) {
	float bend = sin(pos.x*3.1-pos.y*1.8+clock*.49) + .58*cos(pos.y*5.4+pos.x*2.7-clock*.41);
	float a = sin(pos.x*6.8 + 1.9*bend + clock*.63);
	float b = sin(pos.y*7.7 + a + clock*.61);
	return vec2(a,b) + .29*vec2(cos(pos.y*18.+bend*3.1),sin(pos.x*15.+a*2.));
}

void fragment() {
	if (thickness < .0022) discard;
	float speed = smoothstep(.03,1.1,length(current));
	float phase = fract(clock * 1.55);
	vec2 ripple = mix(waves(p - current * phase * .645),
					  waves(p - current * fract(phase+.5) * .645),abs(2.*phase-1.));
	vec2 bumps = ripple*(.052+.139*speed) + swell.xy*.43;
	NORMAL = normalize(NORMAL + mat3(VIEW_MATRIX)*vec3(bumps.x,0.,bumps.y));
	float fresnel = pow(1.0-clamp(dot(NORMAL, VIEW), 0., 1.), 3.);
	float rim = 1. - smoothstep(.007,.036,thickness);
	ALBEDO = mix(vec3(.382,.001,.006),vec3(.123,.0005,.007),smoothstep(.018,.28,thickness));
	ALBEDO *= 1.-.52*rim;
	// Narrow, moving highlights follow the curvature of the ruby surface.
	vec3 reflection = mat3(INV_VIEW_MATRIX) * reflect(-VIEW,NORMAL);
	float glitter = smoothstep(.94,.997,dot(reflection,normalize(vec3(.48,.79,-.4))));
	float band = 1.-smoothstep(.018,.083,abs(reflection.y-.44));
	float foam = smoothstep(.79,1.2,ripple.x*.59+ripple.y*.54);
	float flash = .43*glitter + .19*band + (.081+.12*speed)*foam + .30*smoothstep(.43,1.22,swell.z);
	EMISSION = vec3(.89,.34,.3) * flash + vec3(.18,.012,.018)*fresnel;
	ROUGHNESS = .18+.07*speed;
	SPECULAR = .11;
}
