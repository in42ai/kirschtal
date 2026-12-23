shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
#include "res://terrain/land.gdshaderinc"

uniform float map_size;
// Metres to the edge of cart tracks, paving and footpaths, negative on them, from valley.gd.
uniform sampler2D paths : hint_default_white, filter_linear, repeat_disable;
uniform sampler2D water_mask : hint_default_black, filter_linear, repeat_disable;
uniform sampler2D liquid : hint_default_black, filter_linear, repeat_disable;
// Painted by art/ground.py: turf, chiselled rock, cobblestones, crumbly earth.
uniform sampler2D paint : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool stained = false;
uniform float rain = 0.;

varying vec3 ground;
varying vec3 slope;

void vertex() {
	ground = VERTEX;
	slope = NORMAL;
}

void fragment() {
	vec2 p = ground.xz;
	vec3 n = normalize(slope);
	// Walls are painted from the side they face, so nothing smears down a cliff.
	vec2 side = n.xz*n.xz;
	side = side*side + .0001;
	side /= side.x + side.y;
	float steep = 1. - smoothstep(.55, .82, n.y);
	float near = 1. - smoothstep(.012, .05, length(fwidth(ground)));

	float turf = texture(paint, p*.42).r;
	float sward = texture(paint, vec2(p.x*.6 + p.y*.8, p.y*.6 - p.x*.8)*.095).r;
	float broad = noise_at(p*.085);
	float lumps = noise_at(p*1.25 + broad);
	float height = turf;

	// Meadow: combed tufts over a slow drift of greens.
	vec3 meadow = turf_color(p)*(.50 + .62*turf + .42*sward);
	// Blossom is only painted where the real flowers have faded out.
	float far = smoothstep(26., 44., -VERTEX.z);
	if (far > 0.) {
		vec2 cell = floor(p*2.6);
		vec2 spot = fract(p*2.6) - .3 - .4*vec2(hash21(cell + 3.), hash21(cell + 9.));
		float field = noise_at(p*.13 + 201.);
		float bloom = step(hash21(cell), .26*smoothstep(.55, .85, noise_at(p*.17)))*(1. - smoothstep(.13, .22, length(spot)));
		vec3 petal = field < .4 ? vec3(.86,.84,.72) : (field < .6 ? vec3(.80,.10,.055) : vec3(.42,.36,.86));
		meadow = mix(meadow, petal, bloom*far*.8);
	}

	// Rock: big chiselled facets, small ones on top, warm bands and moss on the ledges.
	vec3 stone = vec3(0.);
	float facet = .5;
	if (n.y < .93 || COLOR.g > .4) {
		vec2 u = vec2(p.y, -ground.y*.9);
		vec2 v = vec2(p.x + 3.7, -ground.y*.9);
		facet = texture(paint, u*.115).g*side.x + texture(paint, v*.115).g*side.y;
		float chips = texture(paint, u*.41).g*side.x + texture(paint, v*.41).g*side.y;
		facet = .68*facet + .32*chips;
		float band = noise_at(vec2((p.x + p.y)*.09, ground.y*1.05 + .7*lumps));
		stone = mix(vec3(.135,.105,.135), vec3(.52,.44,.33), smoothstep(.22, .74, facet));
		stone = mix(stone, stone*vec3(1.28,1.0,.72), .7*smoothstep(.45, .8, band));
		float moss = smoothstep(.56, .74, .55*facet + .35*n.y + .3*noise_at(p*.6 + ground.y*.5));
		stone = mix(stone, vec3(.15,.225,.04)*(.7 + .7*turf), .75*moss);
	}
	float cover = n.y - .665 + .20*(turf - .5) + .16*(broad - .5) - .22*(facet - .5);
	float grass = smoothstep(-.035, .045, cover);
	stone *= 1. - .45*smoothstep(-.16, -.02, cover);
	vec3 natural = mix(stone, meadow, grass);
	height = mix(facet*2.6, turf*.28, grass);

	// Footpaths, cart tracks and the paving of the village, frayed by the turf along their edges.
	vec3 road = texture(paths, p/map_size + .5).rgb;
	float puddle = 0.;
	float gravel = texture(paint, p*.36).a;
	if (min(road.r, min(road.g, road.b)) < .9) {
		float fray = .55*(noise_at(p*1.1) - .5) + .75*(turf - .5) + .3*(noise_at(p*3.7) - .5);
		if (road.b < .9) {
			float w = 1. - smoothstep(-.25, .12, road.b + fray);
			vec3 sand = mix(vec3(.50,.315,.135), vec3(.74,.53,.27), .2 + .4*lumps + .5*(gravel - .3));
			sand *= 1. - .22*smoothstep(-.6, 0., road.b + fray);
			natural = mix(natural, sand, w*.92);
			height = mix(height, gravel*.3, w);
			grass *= 1. - w;
		}
		if (road.r < .9) {
			float d = road.r + 3.2; // From the centre line, two carts can pass each other.
			float w = 1. - smoothstep(-.18, .12, road.r + fray);
			float wheel = d + .09*(lumps - .5);
			float rut = exp(-pow((wheel - .76)/.17, 2.)) + exp(-pow((wheel - 2.16)/.17, 2.));
			vec3 clay = mix(vec3(.36,.195,.082), vec3(.70,.455,.215), .25 + .35*lumps + .55*(gravel - .3));
			clay = mix(clay, vec3(.74,.62,.45), .7*smoothstep(.80, .92, gravel));
			clay *= 1. - .34*rut;
			clay *= 1. + .16*(exp(-pow((d - 1.1)/.13, 2.)) + exp(-pow((d - 2.5)/.13, 2.)));
			clay *= 1. - .30*smoothstep(-.5, 0., road.r + fray);
			// Tufts of green where no wheel ever rolls.
			float middle = min(d, abs(d - 1.46) + .06);
			float strip = (1. - smoothstep(.10, .30, middle + .9*(turf - .5)))*smoothstep(.42, .62, noise_at(p*.55 + 9.));
			w *= 1. - .85*strip;
			natural = mix(natural, clay, w);
			height = mix(height, gravel*.3 - rut*.5, w);
			puddle = w*smoothstep(.45, .8, rut + .5*(noise_at(p*.8) - .5));
		}
		if (road.g < .9) {
			float w = 1. - smoothstep(-.14, .12, road.g + .8*fray);
			float dome = texture(paint, p*.46).b;
			vec3 paving = mix(vec3(.30,.225,.20), vec3(.66,.555,.42), smoothstep(.3, .95, dome));
			paving *= mix(vec3(.90,.92,1.10), vec3(1.10,1.,.88), noise_at(p*1.9));
			// Two courses of red sandstone run round the bowl.
			float round_course = min(abs(length(p) - 8.5), abs(length(p) - 22.5));
			paving *= mix(vec3(1.), vec3(1.02,.60,.52), 1. - smoothstep(.38, .5, round_course + .3*(lumps - .5)));
			vec3 joint = mix(vec3(.105,.070,.060), vec3(.13,.195,.035), smoothstep(.35, .7, noise_at(p*.9) + .28*smoothstep(-1., -.2, road.g)));
			paving = mix(joint, paving, smoothstep(.10, .42, dome));
			natural = mix(natural, paving, w);
			height = mix(height, dome*1.5, w);
			puddle = mix(puddle, smoothstep(.62, .8, noise_at(p*.7 + 5.))*(1. - .8*dome), w);
			grass *= 1. - w;
		}
		grass *= 1. - puddle;
	}

	// Surface Nets stores disturbance and depth below the original sod.
	float disturbed = smoothstep(.10, .80, COLOR.r + .12*(turf - .5));
	float depth = COLOR.g*4.;
	if (disturbed > 0.) {
		float across = side.x > side.y ? p.y : p.x;
		vec2 wall = vec2(across, -ground.y);
		float crumbs = mix(gravel, texture(paint, wall*.36).a, steep);
		// Every half metre another layer: from above they read as contour lines.
		float layer = depth*2. + .55*(noise_at(vec2(across*.7, depth*.6)) - .5) + .25*(lumps - .5);
		float hue = hash21(vec2(floor(layer), 4.));
		float seam = 1. - smoothstep(.0, .16, abs(fract(layer) - .5) - .36);
		vec3 soil = mix(vec3(.40,.105,.045), vec3(.62,.235,.088), hue);
		soil = mix(soil, vec3(.30,.105,.070), smoothstep(1.4, 3.6, depth));
		soil = mix(vec3(.135,.062,.036), soil, smoothstep(.10, .42, depth + .22*(lumps - .5)));
		soil *= .62 + .72*crumbs;
		soil *= 1. - .30*(1. - seam)*step(.4, depth);
		soil = mix(soil, vec3(.60,.42,.30), .75*smoothstep(.82, .93, crumbs));
		// Boulders show through at the bottom of deep pits.
		soil = mix(soil, stone, smoothstep(2.7, 3.7, depth + 1.2*(facet - .5)));
		soil *= mix(1.05, .74, smoothstep(.2, 4., depth));
		// Far down the warm rock turns to cold slate.
		soil = mix(soil, soil*vec3(.52,.62,.92), smoothstep(-6., -17., ground.y));
		// Pale roots dangle from the sod.
		float vein = abs(noise_at(vec2(across*3.1 + .9*noise_at(wall*2.1), depth*.8)) - .5);
		float fine = abs(noise_at(vec2(across*8.1 + .9*noise_at(wall*4.), depth*1.6 + 7.)) - .5);
		float root = max((1. - smoothstep(.006, .019, vein))*(1. - smoothstep(.55, 1.25, depth)),
			(1. - smoothstep(.008, .026, fine))*(1. - smoothstep(.25, .7, depth)));
		soil = mix(soil, vec3(.52,.335,.19), .8*root*steep*near);
		// Heaped earth never lay below the grass: loose, lighter and already greening.
		float heap = 1. - smoothstep(.0, .06, depth);
		vec3 loam = mix(vec3(.27,.125,.058), vec3(.52,.265,.120), .3 + .7*(crumbs - .2))*(.8 + .4*lumps);
		loam = mix(loam, meadow*.9, .85*smoothstep(.52, .70, noise_at(p*1.7 + ground.y) + .5*(turf - .5)));
		soil = mix(soil, loam, heap);
		// A fringe of sod hangs over the edge.
		float fringe = depth + .34*(noise_at(vec2(across*8.5, 3.)) - .5) + .22*(noise_at(vec2(across*2.3, 8.)) - .5);
		float lip = (1. - smoothstep(.17, .24, fringe))*steep*(1. - heap);
		soil *= 1. - .45*(1. - smoothstep(.2, .5, fringe))*steep*(1. - heap);
		soil = mix(soil, meadow*mix(1.25, .7, smoothstep(.0, .22, fringe)), lip);
		// Bedrock: slabs from black to pale blue, nothing like the soil above them.
		float bed = smoothstep(.3, .6, COLOR.b + .25*(facet - .5));
		if (bed > 0.) {
			vec2 q = p*.8;
			vec2 slab = floor(q);
			vec2 within = fract(q);
			float size = 1.;
			if (hash21(slab + 31.) > .35) {
				within = fract(within*2.);
				slab += floor(fract(q)*2.)*.5;
				size = .5;
			}
			float tone = hash21(slab + .13);
			vec2 border = min(within, 1. - within)*size;
			float joint = smoothstep(.0, .035, min(border.x, border.y) + .05*(texture(paint, p*.41).g - .62));
			float chisel = texture(paint, p*.23 + slab*.37).g;
			vec3 basalt = mix(vec3(.020,.018,.042), vec3(.085,.092,.165), floor(tone*4.)/3.);
			basalt = mix(basalt, vec3(.185,.215,.35), step(.88, tone));
			basalt *= (.55 + .9*chisel)*mix(.3, 1., joint);
			soil = mix(soil, basalt, bed);
			crumbs = mix(crumbs, tone*1.6 + chisel*2.2 + joint*1.4, bed);
		}
		natural = mix(natural, soil, disturbed);
		height = mix(height, crumbs*.55 + root*.7*(1. - heap) + lip*1.3, disturbed);
		grass *= 1. - disturbed;
		puddle *= 1. - disturbed;
	}
	ALBEDO = natural;

	if (ground.y < -.5) {
		// Pebbles and pale sand along the shore, then the bed with dancing light.
		float sand = smoothstep(.56, .86, -ground.y + .22*(lumps - .5))*(1. - disturbed);
		vec3 beach = mix(vec3(.40,.31,.17), vec3(.74,.62,.40), .35 + .5*gravel);
		beach = mix(beach, vec3(.50,.47,.50), smoothstep(.80, .9, gravel));
		float submerged = texture(water_mask, p/map_size + .5).r;
		beach *= 1. - .38*smoothstep(.8, .98, -ground.y)*submerged;
		ALBEDO = mix(ALBEDO, beach, sand);
		grass *= 1. - sand;
		float wet = submerged*smoothstep(.85, 1.17, -ground.y);
		if (wet > 0.) {
			float weed = smoothstep(.52, .7, noise_at(p*.42 + 2.))*smoothstep(1.6, 2.6, -ground.y);
			vec3 bed = mix(ALBEDO*vec3(.62,.86,.72), vec3(.045,.150,.075)*(.6 + .8*turf), weed);
			float light = sin(p.x*3.1 + sin(p.y*2.7 + TIME) + TIME*.6)
			            + cos(p.y*3.8 + 1.3*sin(p.x*1.6 - TIME*.45));
			float caustic = 1. - smoothstep(0., .24, abs(light + .22));
			ALBEDO = mix(ALBEDO, bed + caustic*vec3(.12,.20,.14)*exp(ground.y*.22 + .3), wet);
		}
	}

	// Painted relief, taken from screen derivatives like the models do.
	vec3 dx = dFdx(VERTEX);
	vec3 dy = dFdy(VERTEX);
	vec3 rx = cross(dy, NORMAL);
	vec3 ry = cross(NORMAL, dx);
	float det = dot(dx, rx);
	vec3 relief = sign(det)*(dFdx(height)*rx + dFdy(height)*ry)*.034*near;
	NORMAL = normalize(abs(det)*NORMAL - relief);

	ALBEDO *= cloud_light(p, TIME);
	ROUGHNESS = .95;
	SPECULAR = .06;
	if (rain > .01 && ground.y > -1.) {
		float open = smoothstep(.5, .8, n.y);
		puddle = smoothstep(.25, .6, puddle)*smoothstep(.2, .8, rain);
		vec2 uv = p*1.6;
		vec2 cell = floor(uv);
		float phase = fract(hash21(cell) + TIME*2.7);
		vec2 hit = vec2(hash21(cell + 1.), hash21(cell + 3.))*.44 + .28;
		float from_ring = abs(length(fract(uv) - hit) - phase*.28);
		float ripple = (1. - smoothstep(0., .032, from_ring))*(1. - phase)*near*open;
		ALBEDO *= 1. - rain*mix(.36, .14, grass);
		ALBEDO = mix(ALBEDO, ALBEDO*.68, puddle);
		ALBEDO += vec3(.30,.36,.46)*ripple*rain*mix(.35, 1., max(grass*.7, puddle));
		ROUGHNESS = mix(mix(.95, .42, rain), .06, puddle);
		SPECULAR = mix(.06, .5, rain*mix(.35 - .28*grass, 1., puddle));
		NORMAL = normalize(mix(NORMAL, (VIEW_MATRIX*vec4(0,1,0,0)).xyz, puddle*.9));
	}
	if (stained) {
		vec2 layer = texture(liquid, p/map_size + .5).rg;
		if (layer.r > .00015 && abs(ground.y - layer.g) < .54) {
			float edge = .0006 + .0007*turf + .0011*lumps;
			float cover_jam = smoothstep(edge*.52, edge*1.6, layer.r);
			float pool = smoothstep(.002, .012, layer.r);
			vec3 pigment = ALBEDO*vec3(.56,.064,.094) + vec3(.073,.0,.005);
			pigment = mix(pigment, vec3(.092,.001,.008), pool);
			ALBEDO = mix(ALBEDO, pigment*(.74 + .42*turf), cover_jam);
			ROUGHNESS = mix(ROUGHNESS, .21, cover_jam);
			SPECULAR = mix(SPECULAR, .5, cover_jam);
		}
	}
}
