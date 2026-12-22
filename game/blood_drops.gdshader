shader_type spatial;
render_mode specular_schlick_ggx;

uniform float age = 0.;
uniform float gravity;
uniform float scale_factor;
uniform vec2 small_melt;
uniform vec2 large_melt;
varying float tint;
varying float melt;
varying float shade;

void vertex() {
	float size = float(INSTANCE_ID % 32) / 31.;
	float radius = (.024 + .035 * size) * scale_factor;
	tint = fract(float(INSTANCE_ID) * .618034);
	// The instance's local Y axis is perpendicular to the landing surface.
	vec3 up = vec3(MODEL_MATRIX[0].y, MODEL_MATRIX[1].y, MODEL_MATRIX[2].y);
	vec3 velocity = INSTANCE_CUSTOM.xyz;
	float hit = INSTANCE_CUSTOM.w;
	// A wall intercept hands the mesh to a hanging drop at contact time.
	bool sticks = hit < -1.;
	if (sticks) hit = -1.-hit;
	float t = hit < 0. ? age : min(age,hit);
	vec3 center = velocity*t - up*(.5*gravity*t*t);
	float contact = hit < 0. ? -1. : age-hit;
	vec2 timing = mix(small_melt,large_melt,size);
	melt = smoothstep(timing.x,timing.y,contact);

	// Stretch along the flight path, squash on contact, then relax briefly
	// before the crown sinks into a wide, uneven puddle.
	float thump = smoothstep(-.045,.025,contact)*(1.-smoothstep(.025,.16,contact));
	vec3 speed = velocity - up*gravity*t;
	float stretch = (1.-smoothstep(-.065,0.,contact)) * min(.9,dot(speed,speed)*.013);
	vec3 axis = speed*inversesqrt(max(.001,dot(speed,speed)));
	VERTEX += axis*dot(axis,VERTEX)*stretch;
	NORMAL -= axis*dot(axis,NORMAL)*stretch/(1.+stretch);
	float width = 1.+.27*thump+1.25*melt;
	float height = (1.-.39*thump)*(1.-.94*melt);
	vec3 shape = vec3(width,height,width*(.77+.39*tint));
	// Offset the crown and lobes so the blobs do not read as marbles.
	vec2 lean = vec2(tint-.5,fract(tint*19.)-.5);
	VERTEX.xz *= 1. - VERTEX.y*(.15+.22*melt) + (.17+.15*melt)*dot(lean,VERTEX.xz);
	VERTEX.xz += lean * (.39+.28*melt) * VERTEX.y;
	shade = 1.-.41*smoothstep(.17,.79,-VERTEX.y)*smoothstep(-.06,0.,contact);
	VERTEX *= shape;
	VERTEX.y += height*smoothstep(-.06,0.,contact);
	NORMAL = normalize(NORMAL/shape);
	float sink = smoothstep(.83,1.,melt);
	if (sticks) sink = smoothstep(-.01,.04,contact);
	VERTEX = center + radius*(VERTEX*(1.-sink) - vec3(0.,sink*.25,0.));
}

void fragment() {
	vec3 red = mix(vec3(.23,.0006,.009),vec3(.83,.006,.022),tint);
	ALBEDO = shade * mix(red,vec3(.38,.001,.006),melt);
	float rim = pow(1.-clamp(dot(NORMAL,VIEW),0.,1.),3.);
	vec3 reflection = mat3(INV_VIEW_MATRIX) * reflect(-VIEW,NORMAL);
	float glint = smoothstep(.92,.995,dot(reflection,normalize(vec3(.48,.79,-.4))));
	EMISSION = vec3(.16,.008,.02)*rim + vec3(.53,.23,.20)*glint;
	ROUGHNESS = .23;
	SPECULAR = .22;
}
