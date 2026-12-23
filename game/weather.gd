extends RefCounted
## Local ambience follows the same match clock on either side of the valley.
const Waves=preload("res://waves.gd")
const SHOWERS=188.
const STRIKES=[115.,125.,138.]

const DAYLIGHT=1.75
const SUN_HEIGHT=33.
# Afternoon, evening, night and rain.
const PALETTE={
	"zenith":[Color("2f74cf"),Color("5a4aa6"),Color("0c1238"),Color("4d5f86")],
	"horizon":[Color("ffe3b4"),Color("ff9a55"),Color("3c3a78"),Color("98a3bf")],
	"haze":[Color("cfd0b4"),Color("b8706e"),Color("241f4c"),Color("7f8aa0")],
	"cloud_lit":[Color("fff4e2"),Color("ffc08a"),Color("6a6fb4"),Color("b4bdd2")],
	"cloud_dark":[Color("8d86c9"),Color("a5588f"),Color("1b1e4a"),Color("5b6587")],
	"mist":[Color("d9cfc6"),Color("eb9a86"),Color("2b2c62"),Color("8c9abb")],
	"ambient":[Color("a9a8ea"),Color("b08fd2"),Color("5a68bd"),Color("a9b7de")],
	"sun":[Color("ffd49a"),Color("ff9a4e"),Color("9db4ff"),Color("c9d6f6")],
}

var arena
var rain=0.
var fog=0.
var rainbow=0.
var storm=0.
var dusk=0.
var night=0.
var phase=0.
var sun
var env
var streaks
var flies
var bow
var lightning
var lanterns=[]
var glass=StandardMaterial3D.new()
var light_level=-1.
var last_sky=-1.
var shower
var thunder

func _init(world):
	arena=world

func setup():
	if not arena.show_visuals: return
	sun=arena.get_parent().get_node_or_null("Sonne")
	if not sun: return # Standalone render scenes supply their own lights.
	env=arena.get_world_3d().environment
	arena.tree_exiting.connect(_daylight)
	var rng=RandomNumberGenerator.new()
	rng.seed=arena.seed_value+514
	streaks=_swarm(true,rng)
	flies=_swarm(false,rng)
	bow=_bow()
	lightning=_bolt(rng)
	_lights()
	shower=_noise(rng,true)
	thunder=_noise(rng,false)
	_daylight()

func _daylight():
	paint(env,sun)

func _period(t:float,start:float,end:float,fade:float)->float:
	return smoothstep(start,start+fade,t)*(1.-smoothstep(end-fade,end,t))

func tick(dt:float):
	var t=fmod(arena.age,SHOWERS)
	rain=_period(t,24,49,6)+_period(t,103,148,8)
	storm=_period(t,103,148,8)
	fog=_period(t,72,97,9)
	rainbow=_period(t,47,65,4)+_period(t,146,166,6)
	# The sixth wave of each cycle brings its own storm, even after an early start.
	if Waves.storm(arena.wave):
		storm=1.
		rain=1.
		fog=0.
		rainbow=0.
		t=111.+fmod(arena.age,32.)
	var wave=maxi(0,arena.wave-1)%10
	var target=[0.,0.,0.,.26,.5,1.,1.,1.,1.,.52][wave]
	# A spectator joining at night should see the moon from the first frame.
	phase=target if last_sky<0. and not arena.is_host else move_toward(phase,target,dt*.061)
	dusk=1.-absf(phase*2.-1.)
	night=maxf(0.,phase*2.-1.)
	if not sun: return
	arena.terrain._material.set_shader_parameter("rain",rain)
	arena.water.skin.set_shader_parameter("rain",rain)
	var flash=0.
	for when in STRIKES:
		var age=t-when
		if age>=0. and age<.5:
			flash=maxf(1.-age*7.,1.-absf(age-.28)*6.)
		if age>=.54 and age-dt<.54: thunder.play()
	if arena.age-last_sky>=.23 or last_sky<0. or flash>0.:
		last_sky=arena.age
		paint(env,sun,phase,rain,fog,storm,flash,arena.age)
	lightning.visible=flash>.15
	bow.visible=rainbow>0. and night<.98
	if bow.visible: bow.transparency=1.-rainbow*(1.-night)
	var camera=arena.get_viewport().get_camera_3d()
	if camera:
		var pos=arena.to_local(camera.global_position)
		var focus=pos
		if camera.global_basis.z.y>.75:
			focus-=camera.global_basis.z*maxf(0.,pos.y/camera.global_basis.z.y)
		streaks.material_override.set_shader_parameter("center",focus)
		streaks.visible=rain>0. and pos.y>=arena.Water.LEVEL
	if rain>0.:
		streaks.material_override.set_shader_parameter("clock",arena.age)
		streaks.material_override.set_shader_parameter("strength",rain)
		shower.volume_db=linear_to_db(rain*.12)
		if not shower.playing: shower.play()
	elif shower.playing: shower.stop()
	var glow=clampf(dusk*.62+night+.36*storm,0.,1.)
	flies.visible=glow>.12
	if flies.visible:
		flies.material_override.set_shader_parameter("clock",arena.age)
		flies.material_override.set_shader_parameter("strength",glow*(1.-rain))
	arena.air.calm((1.-rain)*(1.-night)*(1.-.6*fog))
	if absf(light_level-glow)>.008 or glow==0. and light_level>0.:
		light_level=glow
		glass.emission_energy_multiplier=glow*4.8
		for lamp in lanterns:
			lamp.visible=glow>.01
			lamp.light_energy=glow*3.1

static func air()->Environment:
	var air=Environment.new()
	air.background_mode=Environment.BG_SKY
	air.sky=Sky.new()
	air.sky.radiance_size=Sky.RADIANCE_SIZE_128
	air.sky.process_mode=Sky.PROCESS_MODE_INCREMENTAL
	air.sky.sky_material=ShaderMaterial.new()
	air.sky.sky_material.shader=preload("res://sky.gdshader")
	air.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	air.tonemap_mode=Environment.TONE_MAPPER_FILMIC
	air.tonemap_white=1.6
	air.fog_enabled=true
	# Haze starts beyond the pitch, so the view from above stays clear.
	air.fog_mode=Environment.FOG_MODE_DEPTH
	air.fog_aerial_perspective=.3
	air.fog_sun_scatter=.1
	air.glow_enabled=true
	air.glow_intensity=.55
	air.glow_strength=.9
	air.glow_bloom=.02
	air.glow_hdr_threshold=1.05
	air.glow_blend_mode=Environment.GLOW_BLEND_MODE_SCREEN
	air.adjustment_enabled=true
	air.adjustment_contrast=1.07
	air.adjustment_saturation=1.1
	return air

static func _mix(name:String,dusk:float,night:float,clouds:float)->Color:
	var c=PALETTE[name]
	return c[0].lerp(c[1],dusk).lerp(c[2],night).lerp(c[3].lerp(c[3]*Color(.42,.43,.62),night),clouds)

## All light and colour of a moment. The menu shows the plain afternoon.
static func paint(air:Environment,sun:DirectionalLight3D,phase=0.,rain=0.,fog=0.,storm=0.,flash=0.,clock=0.):
	var dusk=1.-absf(phase*2.-1.)
	var night=maxf(0.,phase*2.-1.)
	var clouds=rain*.8
	var sky=air.sky.sky_material
	for name in ["zenith","horizon","haze","cloud_lit","cloud_dark"]:
		sky.set_shader_parameter(name,_mix(name,dusk,night,clouds))
	sky.set_shader_parameter("gloom",1.-.42*storm)
	sky.set_shader_parameter("cover",lerpf(.42,.95,maxf(rain,fog*.4))-.16*night*(1.-rain))
	sky.set_shader_parameter("night",night*(1.-clouds))
	sky.set_shader_parameter("drift",clock*.0035)
	air.fog_light_color=_mix("mist",dusk,night,clouds)
	var mist=maxf(fog,.45*rain)
	air.fog_depth_begin=lerpf(38.,2.,mist)
	air.fog_depth_end=lerpf(1250.,105.,mist)
	air.fog_depth_curve=lerpf(.8,.7,mist)
	air.fog_density=lerpf(.82,.74,mist)
	air.fog_sky_affect=.06+.5*fog
	air.ambient_light_color=_mix("ambient",dusk,night,clouds)
	air.ambient_light_energy=.62-.06*dusk-.06*night+.10*rain-.14*storm+.5*flash
	air.tonemap_exposure=1.+.12*night
	# The sun sinks behind the village, then the moon climbs over the orchard.
	var moon=smoothstep(.64,1.,phase)
	var sinking=smoothstep(.52,.64,phase)
	if phase<.64: sun.rotation_degrees=Vector3(-SUN_HEIGHT+dusk*13.+sinking*9.,-62.-dusk*32.,0.)
	else: sun.rotation_degrees=Vector3(-26.-14.*moon,38.,0.)
	var strength=lerpf(DAYLIGHT,1.8,dusk)*(1.-sinking) if phase<.64 else .62*moon
	sun.light_energy=strength*(1.-rain*.52-storm*.2-fog*.25)+flash*1.6
	sun.light_color=_mix("sun",dusk,night,rain*.55).lerp(Color("ebedff"),flash)
	RenderingServer.global_shader_parameter_set("cloud_shade",(1.-rain)*(1.-fog)*(1.-.75*night))
	RenderingServer.global_shader_parameter_set("wind",1.+.5*rain+1.1*storm)

func _swarm(drops:bool,rng):
	var mm=MultiMesh.new()
	mm.transform_format=MultiMesh.TRANSFORM_3D
	mm.use_custom_data=true
	if drops:
		var streak=BoxMesh.new()
		streak.size=Vector3(.019,.54,.019)
		mm.mesh=streak
	else:
		mm.mesh=QuadMesh.new()
		mm.mesh.size=Vector2.ONE*.34
	mm.instance_count=4500 if drops else 358
	for i in mm.instance_count:
		var pos=Vector3.ZERO
		if not drops:
			var spot=arena.Map.LAMPS[i%arena.Map.LAMPS.size()]+Vector2(rng.randf_range(-6.,6.),rng.randf_range(-6.,6.))
			pos=arena.ground(spot.x,spot.y)+Vector3.UP*rng.randf_range(.8,2.6)
		mm.set_instance_transform(i,Transform3D(Basis(),pos))
		mm.set_instance_custom_data(i,Color(rng.randf(),rng.randf(),rng.randf()))
	var swarm=MultiMeshInstance3D.new()
	swarm.multimesh=mm
	swarm.material_override=ShaderMaterial.new()
	swarm.material_override.shader=preload("res://weather.gdshader")
	swarm.material_override.set_shader_parameter("rain",drops)
	swarm.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var width=arena.Terrain.SIZE
	swarm.custom_aabb=AABB(Vector3(-width*.5,-12,-width*.5),Vector3(width,80,width))
	swarm.hide()
	arena.add_child(swarm)
	return swarm

func _lights():
	glass.albedo_color=Color("ffc65d")
	glass.emission_enabled=true
	glass.emission=Color("ffab27")
	glass.emission_energy_multiplier=0.
	for xz in arena.Map.LAMPS:
		var lamp=arena.model("laterne")
		lamp.position=arena.ground(xz.x,xz.y)
		lamp.get_node("Glas").material_override=glass
		arena.add_child(lamp)
		_lamp(lamp,Vector3(.5,2.,0.))
	arena.terrain.changed.connect(_resettle)
	arena.terrain.restored.connect(_resettle)

func _resettle(at:Vector3=Vector3.ZERO,radius:float=INF):
	for light in lanterns:
		var lamp=light.get_parent()
		var p=lamp.position
		if p.distance_to(at)>radius+1.: continue
		var h=arena.terrain.height_at(p.x,p.z)
		lamp.visible=h>=arena.Water.LEVEL
		if lamp.visible: lamp.position.y=h

func _lamp(node:Node3D,center:Vector3):
	var source=OmniLight3D.new()
	source.position=center
	source.light_color=Color("ffab4a")
	source.omni_range=6.7
	source.distance_fade_enabled=true
	source.distance_fade_begin=42.
	source.distance_fade_length=22.
	source.hide()
	node.add_child(source)
	lanterns.append(source)

func illuminate(prop):
	if not sun: return
	# A rotating mechanism retains a stationary pair of brass position lights.
	for side in [-1,1]:
		var orb=arena.ball(prop.art,Vector3(side*.66,1.,.65),.14,Color.WHITE)
		orb.material_override=glass

func _bow():
	var bands=ImmediateMesh.new()
	var paint=StandardMaterial3D.new()
	paint.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
	paint.vertex_color_use_as_albedo=true
	paint.cull_mode=BaseMaterial3D.CULL_DISABLED
	var colors=["ff5261","ff9938","ffe461","72dd71","3ed6eb","5d7cff","bd80ef"]
	for j in colors.size():
		bands.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP,paint)
		for i in 81:
			var angle=i*PI/80.
			for delta in [0.,1.]:
				var r=49.-(j+delta)*.81
				var tint=Color(colors[j]).srgb_to_linear()
				tint.a=sin(angle)*.49
				bands.surface_set_color(tint)
				bands.surface_add_vertex(Vector3(r*cos(angle),r*sin(angle),0))
		bands.surface_end()
	var arc=MeshInstance3D.new()
	arc.position=Vector3(0,17,-68)
	arc.mesh=bands
	arc.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	arc.hide()
	arena.add_child(arc)
	return arc

func _bolt(rng):
	var rod=ImmediateMesh.new()
	var paint=StandardMaterial3D.new()
	paint.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.albedo_color=Color(2.,2.,3.)
	paint.cull_mode=BaseMaterial3D.CULL_DISABLED
	rod.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP,paint)
	for i in 19:
		var p=Vector3(rng.randf_range(-3.,3.),91-i*4,0)
		rod.surface_add_vertex(p)
		rod.surface_add_vertex(p+Vector3.RIGHT*.48)
	rod.surface_end()
	var bolt=MeshInstance3D.new()
	bolt.position=Vector3(-21,0,-62)
	bolt.mesh=rod
	bolt.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	bolt.hide()
	arena.add_child(bolt)
	return bolt

# Synthesise a soft rush of rain with single drops, and a low, rolling thunderclap.
func _noise(rng,raining:bool):
	var data=PackedByteArray()
	var rate=11025
	var n=rate*(2 if raining else 3)
	data.resize(n*2)
	var gust=0.
	var roll=0.
	var hum=0.
	var drop=0.
	var pitch=0.
	for i in n:
		var t=float(i)/rate
		var sample=rng.randf_range(-1.,1.)
		gust=lerpf(gust,sample,.31)
		var wave=0.
		if raining:
			roll=lerpf(roll,gust,.3)
			if rng.randf()<.006:
				drop=rng.randf_range(.05,.3)
				pitch=rng.randf_range(.35,.95)
			drop*=.985
			hum=lerpf(hum,roll,.06)
			wave=(roll-hum)*1.3+drop*sin(i*pitch)
		else:
			roll=lerpf(roll,gust,.033)
			wave=(roll*3.+gust*.52*exp(-7.*t))*exp(-1.35*t)*(.78+.18*sin(9.*t))
		data.encode_s16(i*2,clampi(roundi(wave*32767.),-32767,32767))
	var clip=AudioStreamWAV.new()
	clip.format=AudioStreamWAV.FORMAT_16_BITS
	clip.mix_rate=rate
	clip.data=data
	if raining:
		clip.loop_mode=AudioStreamWAV.LOOP_FORWARD
		clip.loop_end=n
	var speaker=AudioStreamPlayer.new()
	speaker.bus="Weather"
	speaker.stream=clip
	if not raining: speaker.volume_db=-10.
	arena.add_child(speaker)
	return speaker
