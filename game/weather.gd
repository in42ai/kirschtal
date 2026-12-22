extends RefCounted
## Local ambience follows the same match clock on either side of the valley.
const Waves=preload("res://waves.gd")
const SHOWERS=188.
const STRIKES=[115.,125.,138.]
const LAMPS=[Vector2(3,-11),Vector2(-4,-15),Vector2(-9,-3),Vector2(-15,1),
	Vector2(-21,-5),Vector2(-27,-9),Vector2(-37,-6),Vector2(-44,-8),
	Vector2(9,4),Vector2(16,8),Vector2(22,4),Vector2(36,8),Vector2(42,25)]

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
	night=0.
	dusk=0.
	rain=0.
	fog=0.
	storm=0.
	_sky()
	_sun(0.)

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
	var flash=0.
	for when in STRIKES:
		var age=t-when
		if age>=0. and age<.5:
			flash=maxf(1.-age*7.,1.-absf(age-.28)*6.)
		if age>=.54 and age-dt<.54: thunder.play()
	if arena.age-last_sky>=.23 or last_sky<0.:
		last_sky=arena.age
		_sky()
	_sun(flash)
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
		shower.volume_db=linear_to_db(rain*.22)
		if not shower.playing: shower.play()
	elif shower.playing: shower.stop()
	var glow=clampf(dusk*.62+night+.36*storm,0.,1.)
	flies.visible=glow>.12
	if flies.visible:
		flies.material_override.set_shader_parameter("clock",arena.age)
		flies.material_override.set_shader_parameter("strength",glow*(1.-rain))
	if absf(light_level-glow)>.008 or glow==0. and light_level>0.:
		light_level=glow
		glass.emission_energy_multiplier=glow*4.8
		for lamp in lanterns:
			lamp.visible=glow>.01
			lamp.light_energy=glow*3.1

func _sky():
	var sky=env.sky.sky_material
	var clouds=rain*.75
	sky.sky_top_color=Color("397ec9").lerp(Color("67539f"),dusk).lerp(Color("111638"),night).lerp(Color("394969"),clouds)
	sky.sky_horizon_color=Color("ffebc4").lerp(Color("ff9751"),dusk).lerp(Color("554777"),night).lerp(Color("7f8eab"),clouds)
	sky.ground_horizon_color=Color("c4d2bc").lerp(Color("563e78"),night).lerp(Color("87909c"),clouds)
	sky.ground_bottom_color=Color("749569").lerp(Color("242446"),night)
	env.fog_light_color=Color("c4deed").lerp(Color("f4ac9a"),dusk).lerp(Color("3c3763"),night).lerp(Color("879bc1"),clouds)
	env.fog_density=.00115+.012*fog+.0026*rain+.001*night
	env.fog_sky_affect=.1+.44*fog
	env.ambient_light_color=Color("fff1dc").lerp(Color("f8c7c4"),dusk).lerp(Color("91abfa"),night).lerp(Color("c2d4fd"),clouds)
	env.ambient_light_energy=.42-.09*night

func _sun(flash:float):
	sun.rotation_degrees=Vector3(-43.+dusk*18.,-45.+night*94.,0.)
	sun.light_energy=(1.22-.26*dusk-.63*night)*(1.-rain*.43-storm*.15)+flash*1.1
	sun.light_color=Color("ffe6c0").lerp(Color("ffaf6a"),dusk).lerp(Color("819bed"),night).lerp(Color("cadbff"),rain*.53)
	sun.light_color=sun.light_color.lerp(Color("ebedff"),flash)

func _swarm(drops:bool,rng):
	var mm=MultiMesh.new()
	mm.transform_format=MultiMesh.TRANSFORM_3D
	mm.use_custom_data=true
	if drops:
		var streak=BoxMesh.new()
		streak.size=Vector3(.019,.54,.019)
		mm.mesh=streak
	else:
		var glow=SphereMesh.new()
		glow.radius=.043
		glow.height=.086
		glow.rings=2
		glow.radial_segments=5
		mm.mesh=glow
	mm.instance_count=4500 if drops else 358
	for i in mm.instance_count:
		var pos=Vector3.ZERO
		if not drops:
			var spot=LAMPS[i%LAMPS.size()]+Vector2(rng.randf_range(-6.,6.),rng.randf_range(-6.,6.))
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
	for xz in LAMPS:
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

# Synthesise a seamless rain hiss and a low, rolling thunderclap on the
# effects bus. Both obey the existing volume and mute controls.
func _noise(rng,raining:bool):
	var data=PackedByteArray()
	var rate=11025
	var n=rate*(2 if raining else 3)
	data.resize(n*2)
	var gust=0.
	var roll=0.
	for i in n:
		var t=float(i)/rate
		var sample=rng.randf_range(-1.,1.)
		gust=lerpf(gust,sample,.31)
		roll=lerpf(roll,gust,.033)
		var wave=gust*.8
		if not raining:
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
	speaker.bus="Effects"
	speaker.stream=clip
	if not raining: speaker.volume_db=-6.
	arena.add_child(speaker)
	return speaker
