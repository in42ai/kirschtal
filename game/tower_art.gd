extends RefCounted

const WINDUP=.12
# art/towers.py and art/specials.py, converted to Y up and +Z forward. The same scale applies
# to the model and its launch point, including on a headless host.
const MUZZLES=[
	Vector3(0,1.83,1.05), # Mill hub
	Vector3(0,2.45,0),    # Jam bubble
	Vector3(0,2.99,0),    # Whisk tip
	Vector3(0,2.137,1.024), # Kettle spout
	Vector3(0,1.763,.91), # Hive entrance
	Vector3(0,2.073,1.065), # Frost nozzle
	Vector3(0,2.073,1.11), # Pepper nozzle
	Vector3(0,2.035,.36), # Glove cuff
	Vector3(0,2.131,.812), # Fan axle
	Vector3(0,2.381,-.424), # Sling
]

# The gauge on every foundation leans back by GAUGE_TILT in art/towers.py.
const DIAL=Vector3(0,.4794,.8776)
const SPINDLE=1.091
const CROWN=3.23
const BEES=5
const FLAMES=9
const TINY=.001 # A scale of zero has no inverse.
# How long the machine still shakes after a shot, and how long new parts take to settle.
const SETTLE=.7
const ARRIVAL=.8
# What a muzzle and a flying shot spill: node in geschosse.glb or wirkung.glb, count, size, speed, fall.
const SPILL=[["Flocke",5,.75,1.8,-.6],["Tropfen",9,.8,3.2,11.],["Flocke",6,.85,2.4,-.6],["Perle",14,.9,3.6,8.],
	["Honig",7,.7,2.6,9.],["Schneeflocke",14,1.1,4.6,2.],["Funke",42,1.7,12.,-4.],["Stern",7,1.,4.2,5.],["Blatt",12,1.2,9.,2.],["Mus",6,.8,2.6,9.]]
const TRAIL=[["Splitter",5,.8,.3,1.],["Tropfen",7,.75,.4,7.],["Flocke",6,.55,.3,0.],["Perle",10,.8,.6,-1.5],
	["Honig",4,.5,.3,6.],["Schneeflocke",10,.9,.7,1.5],["Funke",16,1.9,.7,-1.5],["Flocke",5,.5,.4,-.3],["Blatt",6,1.,1.2,1.],["Mus",4,.7,.4,5.]]
# Kinds that spill forwards instead of upwards.
const AHEAD=[0,3,5,6,7,8]
# How big the middle of an impact swells.
const PUNCH={2:2.6,3:6.5,5:2.2,6:2.3,7:3.1,8:1.7}
# What stays on a thief: ice, fire, and stars around the head of whoever slipped.
const COATS={5:"Frost",6:"Glut",9:"Dusel"}
static var _bits={}

# Rebuild from the current tier, also used for previews and late joins.
static func evolve(arena,p):
	p.art.scale=Vector3.ONE*[1.,1.16,1.18,1.22,1.26][p.level-1]
	if not arena.show_visuals: return
	for child in p.art.get_children(): child.free()
	for key in ["shot_time","gear","home","fresh","heat"]: p.erase(key)
	p.art.add_child(arena.model(p.kind))
	p.rotor=p.art.find_child("Rotor",true,false)
	arena.weather.illuminate(p)
	if p.level<2: return
	var parts=arena.model("ausbau")
	_mount(parts,"Panzer",p.art)
	if p.level>=4: _mount(parts,"Triebwerk",p.art)
	if p.level==5: _mount(parts,"Krone",p.art)
	if p.branch==1 and p.base==0:
		p.rotor.get_node("Muehlrad").hide()
		_mount(parts,"Trommel",p.rotor)
	if p.branch==1 and p.base==3:
		p.rotor.get_node("Schaum").hide()
		_mount(parts,"Granate",p.rotor)
	parts.free()

static func _mount(parts,name,parent):
	var part=parts.get_node(name)
	part.owner=null
	part.reparent(parent,false)

static func _yaw(tower,aim:Vector3) -> float:
	var direction=aim-tower.at
	return atan2(direction.x,direction.z)

static func muzzle(tower,aim:Vector3) -> Vector3:
	var tip=MUZZLES[tower.tower]
	if tower.branch==1:
		if tower.base==0: tip.z=1.52
		if tower.base==3: tip.z=1.51
	return tower.at+tip.rotated(Vector3.UP,_yaw(tower,aim))*tower.art.scale.x

static func fire(tower,aim:Vector3):
	tower.aim_from=tower.rotor.rotation.y
	tower.aim_to=_yaw(tower,aim)
	tower.shot_time=0.
	# A shot leaves from the rest pose, so new parts stop bouncing.
	if tower.get("fresh",ARRIVAL)<ARRIVAL: _arrive(tower,ARRIVAL)
	tower.fresh=ARRIVAL

# Look up every moving part once per model. Whatever a tower does not have stays still.
static func _assemble(tower):
	tower.gear={}
	tower.home={}
	for node in tower.art.find_children("*","MeshInstance3D",true,false):
		var key=String(node.name)
		tower.gear[key]=node
		tower.home[key]=node.position
		if key in ["Feuer","Nadel","Dampf","Qualm"]:
			node.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if tower.has("shot_time"): return
	tower.fresh=0.
	_flourish(tower)

static func idle(tower,dt,age):
	if not tower.has("gear"): _assemble(tower)
	var gear=tower.gear
	var home=tower.home
	var rotor=tower.rotor
	var clock=age+tower.at.x*1.7+tower.at.z*.9 # Neighbours keep out of step.
	var wind=0. # Taking a breath. Back to zero at the moment of release.
	var kick=0.
	var swing=0. # Shaking off the recoil
	var spin=0.
	var press=0.
	var t=-1.
	var loaded=1.
	var calm=1.
	if tower.has("shot_time"):
		var before=tower.shot_time
		tower.shot_time+=dt
		rotor.rotation.y=lerp_angle(tower.aim_from,tower.aim_to,smoothstep(0.,WINDUP,tower.shot_time))
		# A quick kick, then a slower return before the next shot.
		t=tower.shot_time-WINDUP
		wind=sin(PI*minf(tower.shot_time/WINDUP,1.))
		kick=smoothstep(0.,.05,t)-smoothstep(.05,.25,t)
		calm=smoothstep(0.,.12,absf(t))
		press=smoothstep(-WINDUP,0.,t)*(1.-smoothstep(.05,.5,t))
		if t>=0.:
			loaded=smoothstep(.15,.25,t)
			swing=exp(-5.5*t)*sin(22.*t)
			spin=exp(-4.*t)
			if before<WINDUP: _spill(tower)
		if t>=SETTLE: tower.erase("shot_time")
	var bob=.06*sin(2.24*age+tower.at.x)*calm
	if tower.fresh<ARRIVAL: _arrive(tower,dt)
	_stove(gear,home,clock,press,kick)
	if tower.level==5:
		var crown=gear.Krone
		crown.rotate_y(dt*(1.9+5.*kick))
		if tower.fresh>=ARRIVAL: crown.position.y=CROWN+.085*sin(3.*age)+.16*kick
		crown.rotation.z=.07*sin(1.7*clock)
	match tower.tower:
		0:
			var turn=2.2-7.*wind+17.*kick+7.*spin
			if tower.branch==1:
				var drum=gear.Trommel
				drum.rotate_z(dt*(1.+17.*kick))
				drum.position.z=.83-.13*kick
			else:
				gear.Muehlrad.rotate_z(dt*turn)
				gear.Muehlrad.position.z=home.Muehlrad.z-.11*kick+.02*swing
			gear.Kurbel.rotate_x(dt*turn*.7)
			rotor.rotation.x=-.05*wind-.1*kick+.045*swing
			# Everything loose on the mill jumps.
			var hop=sin(PI*clampf(t/.32,0.,1.))
			var flap=sin(PI*clampf(t/.5,0.,1.))
			if tower.branch==1:
				# Shots follow too fast for single jumps: the cherries rattle, the sparrow hovers.
				tower.heat=move_toward(tower.get("heat",0.),1. if tower.has("shot_time") else 0.,dt*3.)
				hop=.35*tower.heat*absf(sin(clock*24.))
				flap=tower.heat*(.8+.12*sin(clock*31.))
			gear.Vorrat.position.y=home.Vorrat.y+.13*hop
			gear.Vorrat.rotation.y=.12*swing
			var peck=smoothstep(.55,.9,sin(clock*1.1))*absf(sin(clock*9.))
			gear.Spatz.position.y=home.Spatz.y+.42*flap
			gear.Spatz.rotation=Vector3(.6*peck,.9*signf(sin(clock*.7))*smoothstep(0.,.25,absf(sin(clock*.7))),0.)
		1:
			rotor.rotation.z=(.02*sin(clock*3.1)+.09*swing)*calm
			rotor.scale=Vector3(1.+.035*wind+.05*kick,1.-.06*wind-.12*kick+.05*swing,1.+.035*wind+.05*kick)
			gear.Gelee.scale.y=1.+.05*sin(clock*2.3)+.2*swing
			gear.Loeffel.rotation.y=clock*.8+.3*sin(clock*1.6)
			gear.Loeffel.position.y=home.Loeffel.y+.12*kick
			for i in 2: _bubble(gear["Blubb%d"%(i+1)],fposmod(clock*(.43+.13*i)+i*.4,1.))
			# The next dollop rises out of the pan until it hangs at the muzzle.
			var blob=gear.Blase
			loaded=1. if t<0. else smoothstep(.12,SETTLE,t)
			var wobble=.045*sin(clock*5.)*calm
			blob.position.y=home.Blase.y-.42*(1.-loaded)
			blob.scale=Vector3(1.+wobble-.12*wind,1.-wobble+.2*wind,1.+wobble-.12*wind)*maxf(TINY,loaded)
		2:
			gear.Quirl.rotate_y(dt*(3.2+24.*kick+15.*spin))
			gear.Quirl.scale=Vector3(1.+.07*spin*calm,1.+.1*kick-.05*wind,1.+.07*spin*calm)
			gear.Zahnrad.rotate_x(dt*(1.3+10.*kick+6.*spin))
			rotor.position.y=SPINDLE-.1*wind+.1*kick
			rotor.rotation.x=-.12*wind+.2*kick-.07*swing
		3:
			rotor.rotation.x=.05*wind-.27*kick+.1*swing
			rotor.scale=Vector3(1.+.07*wind,1.-.07*wind+.06*kick-.04*swing,1.+.07*wind)
			var lid=gear.Deckel
			var boil=smoothstep(-.2,.7,sin(clock*.9))
			lid.position.y=home.Deckel.y+.03*boil*absf(sin(clock*13.))+.3*sin(PI*clampf(t/.3,0.,1.))
			lid.rotation=Vector3(.045*boil*sin(clock*13.),0.,.04*boil*cos(clock*17.)+.3*kick)
			gear.Schaum.scale=Vector3.ONE*(maxf(.35,loaded)+.09*sin(clock*4.)*calm+.45*wind)
			if tower.branch==1:
				gear.Granate.position.z=.93-.16*kick
		4:
			# Anger rises inside before the swarm bursts out.
			var fuss=.025*sin(clock*47.)*(wind+.5*spin)*calm
			rotor.rotation.z=fuss
			rotor.scale=Vector3(1.+.05*wind+.06*kick,1.-.05*wind-.07*kick+.04*swing,1.+.05*wind+.06*kick)
			gear.Wache.rotate_y(dt*(1.7+9.*kick+4.*spin))
			gear.Wache.position.y=home.Wache.y+.08*sin(clock*3.1)
			gear.Wache.scale=Vector3.ONE*(1.-.1*wind+.16*spin*calm)
			gear.Spatz.position.y=home.Spatz.y+.3*sin(PI*clampf(t/.5,0.,1.))
			gear.Spatz.rotation.y=.9*signf(sin(clock*.9))*smoothstep(0.,.25,absf(sin(clock*.9)))
		5:
			gear.Rohr.position.z=-.29*kick
			gear.Rohr.rotation.x=bob-.13*kick+.05*swing
			gear.Rohr.scale=Vector3(1.+.05*wind,1.+.05*wind,1.-.08*wind)
			# The gunner ducks, hops and then checks whether he hit anything.
			var gunner=gear.Pinguin
			gunner.position.y=home.Pinguin.y+.3*sin(PI*clampf(t/.42,0.,1.))
			gunner.scale=Vector3(1.+.12*wind,1.-.2*wind+.02*sin(clock*2.6),1.+.12*wind)
			gunner.rotation=Vector3(-.4*kick,.6*sin(clock*.8)*smoothstep(-.2,.3,sin(clock*.37)),.09*sin(clock*2.6)+.3*swing)
		6:
			gear.Rohr.position.z=-.2*kick
			gear.Rohr.rotation.x=bob+.09*wind-.16*kick+.05*swing
			var chest=.13*wind+.012*sin(clock*2.4)*calm
			gear.Rohr.scale=Vector3(1.+chest,1.+chest,1.-.5*chest+.07*kick)
			gear.Lider.visible=kick>.25 or fposmod(clock,3.1)<.13
			var lick=.2*sin(clock*13.)+.12*sin(clock*21.)
			gear.Zunge.scale=Vector3(1.-.3*lick,1.+lick-.6*wind+.9*spin*calm,1.)
		7:
			# The fist itself is the projectile. The spring brings it back.
			loaded=1. if t<0. else smoothstep(.46,.52,t)
			var jolt=exp(-13.*(t-.49))*sin(34.*(t-.49)) if t>.49 else 0.
			gear.Faust.position.z=home.Faust.z-.2*wind+.3*jolt+.02*sin(clock*2.2)*calm
			gear.Faust.scale=Vector3.ONE*maxf(TINY,loaded)
			gear.Feder.scale=Vector3(1.,1.,maxf(TINY,loaded*(1.-.42*wind+.6*jolt)))
			gear.Zahnrad.rotate_x(dt*(.7-16.*wind+14.*spin))
			gear.Glocke.rotation.x=.9*exp(-5.*maxf(0.,t))*sin(31.*t) if t>=0. else 0.
			var coach=gear.Kueken
			coach.position.y=home.Kueken.y+.22*sin(PI*clampf(t/.36,0.,1.))+.025*absf(sin(clock*5.))
			coach.rotation=Vector3(.35*kick,.35*sin(clock*1.3),.1*sin(clock*5.))
			rotor.rotation.x=.05*wind-.13*kick+.05*swing
		8:
			var turn=(4.+29.*kick+13.*spin+6.*wind)*dt
			gear.Fluegel.rotate_z(-turn)
			gear.Laufrad.rotate_z(-turn*.8)
			# At full blast the wheel takes its runner along for part of the way up.
			var climb=.12*sin(clock*1.9)+1.15*spin*calm*smoothstep(0.,.2,t)
			var runner=gear.Hamster
			runner.position=home.Hamster+Vector3(-sin(climb),1.-cos(climb),0.)*.436+Vector3.UP*.022*absf(sin(clock*15.))
			runner.rotation.z=-climb+.1*sin(clock*15.)
			rotor.rotation.x=.05*wind-.13*kick+.05*swing
		9:
			# The spoon is pulled down a little further, then hurled over the axle.
			loaded=1. if t<0. else smoothstep(.5,.66,t)
			var hurl=smoothstep(0.,.07,t)-smoothstep(.16,.5,t)
			gear.Schleuder.rotation.x=-.16*wind+1.5*hurl+.12*swing
			gear.Frucht.scale=Vector3.ONE*maxf(TINY,loaded)
			var boss=gear.Affe
			boss.position.y=home.Affe.y+.2*sin(PI*clampf(t/.34,0.,1.))
			boss.scale=Vector3(1.+.1*wind,1.-.2*wind+.02*sin(clock*2.3),1.+.1*wind)
			boss.rotation=Vector3(.3*wind+.05*sin(clock*6.)*smoothstep(.1,.4,sin(clock*.7)),.3*sin(clock*.8),.12*swing)
			rotor.rotation.x=-.05*wind+.08*hurl

# Fire, gauge and smoke of plinth(), wheels and smoke of the engine.
static func _stove(gear,home,clock,press,kick):
	if gear.has("Feuer"):
		var lick=.16*sin(clock*11.)+.1*sin(clock*17.3)
		gear.Feuer.scale=Vector3(1.-.3*lick,1.+lick+.5*press,1.)
		gear.Feuer.rotation.y=.12*sin(clock*7.1)
	if gear.has("Nadel"):
		var tick=.16*sin(clock*.9)+.05*signf(sin(clock*8.))
		gear.Nadel.basis=Basis(DIAL,1.1+tick-2.9*press)
	if gear.has("Dampf"): _puff(gear.Dampf,home.Dampf,clock*.42,.75,1.+.6*kick)
	if gear.has("Schwungrad"):
		gear.Schwungrad.rotation.x=fposmod(clock*5.5,TAU)
		# One cloud serves both chimneys in turn.
		var side=home.Qualm
		if fposmod(floorf(clock*1.1),2.)>0.: side.x=-side.x
		_puff(gear.Qualm,side,clock*1.1,.85,1.1+.5*kick)

static func _puff(cloud,from,phase,rise,size):
	var u=fposmod(phase,1.)
	cloud.position=from+Vector3(.28*u*u,rise*u,.12*u*sin(phase))
	cloud.scale=Vector3.ONE*maxf(TINY,size*(.45+1.1*u)*smoothstep(0.,.18,u)*(1.-smoothstep(.55,1.,u)))
	cloud.rotation.y=floorf(phase)*2.4+u

# Swell slowly, stretch, burst.
static func _bubble(dome,u):
	var size=smoothstep(0.,.8,u)
	var burst=smoothstep(.88,.97,u)
	var wide=maxf(TINY,(size+.35*burst)*(1.-smoothstep(.95,1.,u)))
	dome.scale=Vector3(wide,maxf(TINY,size*(1.+.25*size)*(1.-burst)),wide)

# New parts drop into place: the whole machine at levels 1 and 3, otherwise the fitting.
static func _arrive(tower,dt):
	tower.fresh=minf(tower.fresh+dt,ARRIVAL)
	var t=tower.fresh
	var rest=exp(-6.5*t)*cos(17.*t) if t<ARRIVAL else 0. # 1, past 0, settled
	var gear=tower.gear
	var rotor=tower.rotor
	var whole=tower.level in [1,3]
	rotor.position.y=SPINDLE+absf(rest)*(.8 if whole else .16)
	rotor.scale=Vector3(1.-.2*rest,1.+.25*rest,1.-.2*rest) if whole else Vector3.ONE
	if whole:
		gear.Sockel.scale=Vector3(1.+.3*rest,1.-.75*rest,1.+.3*rest)
	elif tower.level==2:
		gear.Panzer.scale=Vector3(1.+.7*rest,1.+.2*rest,1.+.7*rest)
	elif tower.level==4:
		gear.Triebwerk.scale=Vector3(1.+.5*rest,1.-.6*rest,1.+.5*rest)
	else:
		gear.Krone.position.y=CROWN+2.2*absf(rest)
		gear.Krone.scale=Vector3.ONE*(1.+.5*rest)

# A smashed tower goes out.
static func quench(tower):
	for key in ["Feuer","Dampf","Qualm","Zunge"]:
		var part=tower.art.find_child(key,true,false)
		if part: part.hide()

static func _bit(name) -> Mesh:
	if _bits.is_empty():
		for scene in [preload("res://models/geschosse.glb"),preload("res://models/wirkung.glb")]:
			var all=scene.instantiate()
			for part in all.get_children(): _bits[String(part.name)]=part.mesh
			all.free()
	return _bits[name]

static func _spray(name,amount,size,speed,fall,life,spread=180.,direction=Vector3.UP) -> CPUParticles3D:
	var bits=CPUParticles3D.new()
	bits.mesh=_bit(name)
	bits.amount=amount
	bits.one_shot=true
	bits.explosiveness=.95
	bits.lifetime=life
	bits.direction=direction
	bits.spread=spread
	bits.gravity=Vector3.DOWN*fall
	bits.initial_velocity_min=speed*.45
	bits.initial_velocity_max=speed
	bits.angular_velocity_min=-320.
	bits.angular_velocity_max=320.
	bits.angle_max=360.
	# A spin would override pointing where they fly.
	bits.particle_flag_rotate_y=name not in ["Honig","Funke"]
	# Drops point where they fly.
	bits.particle_flag_align_y=name in ["Tropfen","Honig","Funke"]
	bits.scale_amount_min=size*.55
	bits.scale_amount_max=size*1.25
	bits.scale_amount_curve=Curve.new()
	for point in [Vector2(0.,.35),Vector2(.18,1.),Vector2(.6,.85),Vector2(1.,0.)]: bits.scale_amount_curve.add_point(point)
	bits.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return bits

# One emitter per tower, restarted by every shot.
static func _spill(tower):
	if not tower.gear.has("Spritzer"):
		var kind=tower.tower
		var bit=SPILL[kind]
		var ahead=kind in AHEAD
		var bits=_spray(bit[0],bit[1],bit[2],bit[3],bit[4],.42,(15. if kind==6 else 34.) if ahead else 58.,Vector3(0,.25,1) if ahead else Vector3.UP)
		bits.position=MUZZLES[kind]-Vector3.UP*SPINDLE
		if tower.branch==1 and kind in [0,3]: bits.position.z=1.52
		tower.rotor.add_child(bits)
		tower.gear.Spritzer=bits
	tower.gear.Spritzer.restart()

static func _flourish(tower):
	var dust=_spray("Flocke",16,1.7,3.4,-.3,.7,8.,Vector3.RIGHT)
	dust.emission_shape=CPUParticles3D.EMISSION_SHAPE_RING
	dust.emission_ring_axis=Vector3.UP
	dust.emission_ring_radius=1.15
	dust.emission_ring_inner_radius=1.
	dust.emission_ring_height=.1
	dust.spread=180.
	dust.flatness=1.
	dust.position.y=.18
	var sprays=[dust]
	if tower.level>1:
		sprays.append(_spray("Schraube",10,1.1,6.,13.,.9,50.))
		sprays.append(_spray("Stern",22 if tower.level==5 else 12,1.3,5.6,5.,1.,65.))
		for i in [1,2]: sprays[i].position.y=2.4 if tower.level==5 else 1.2
	for bits in sprays:
		tower.art.add_child(bits)
		bits.finished.connect(bits.queue_free)
		bits.restart()

# Where a shot lands.
static func impact(arena,s,end:Vector3):
	var hit=_instance(arena,"hit_"+arena.TOWERS[s.kind],s.kind,_build_hit)
	hit.position=end
	arena.add_child(hit)
	for bits in hit.get_children():
		if bits is CPUParticles3D: bits.restart()
	var life=hit.create_tween().set_parallel()
	if PUNCH.has(s.kind):
		var core=hit.get_node("Kern")
		core.scale=Vector3.ONE*.3
		if s.kind==7: _face_viewer(core,hit)
		elif s.kind==8:
			core.rotation.y=_heading(end-s.origin)
			life.tween_property(core,"position",Vector3(s.aim.x-s.origin.x,0,s.aim.z-s.origin.z).normalized()*1.8,.42)
		else:
			core.rotation.y=end.x*3.
			life.tween_property(core,"rotation:y",end.x*3.+4.,.42)
		life.tween_property(core,"scale",Vector3.ONE*PUNCH[s.kind],.16).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		life.tween_property(core,"scale",Vector3.ONE*TINY,.26).set_delay(.16).set_trans(Tween.TRANS_SINE)
	match s.kind:
		1:
			var splat=hit.get_node("Fladen")
			var ground=arena._walk_floor(s.aim)
			splat.visible=is_finite(ground)
			if splat.visible:
				splat.position=Vector3(s.aim.x,ground+.04,s.aim.z)-end
				splat.rotation.y=end.x*5.
				splat.scale=Vector3(.2,1.,.2)
				life.tween_property(splat,"scale",Vector3(1.45,1.,1.45),.24).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
				life.tween_property(splat,"scale",Vector3(1.1,TINY,1.1),.6).set_delay(1.3)
		4: life.tween_method(_pester.bind(hit,arena,s.target),0.,1.,1.2)
		7:
			var fist=projectile(arena,7)
			fist.create_tween().tween_method(_reel_in.bind(fist,s.origin,end),1.,0.,.16)
			fist.get_tree().create_timer(.16).timeout.connect(fist.queue_free)
		9: _peels(arena,s.aim)
	life.chain().tween_callback(hit.queue_free).set_delay(.7 if s.kind!=1 else .05)

static func _heading(direction:Vector3) -> float:
	return atan2(direction.x,direction.z)

# A comic burst is flat, so it turns towards whoever watches.
static func _face_viewer(core,hit):
	var eye=hit.get_viewport().get_camera_3d()
	if eye and eye.global_position.distance_to(hit.global_position)>.1:
		var view=(eye.global_position-hit.global_position).normalized()
		core.basis=Basis.looking_at(view,Vector3.UP if absf(view.y)<.98 else Vector3.BACK,true)

# The swarm stays with its victim for a while, wherever that runs.
static func _pester(u,hit,arena,uid):
	if arena.enemies.has(uid): hit.position=arena.enemies[uid].at+Vector3.UP*1.1
	for i in BEES:
		var bee=hit.get_child(i)
		var angle=i*TAU/BEES+u*(13.+i)
		var reach=.75+.2*sin(u*17.+i*2.)+1.6*smoothstep(.8,1.,u)
		bee.position=Vector3(cos(angle)*reach,.55*sin(u*11.+i*1.9)+1.5*smoothstep(.8,1.,u),sin(angle)*reach)
		bee.rotation.y=-angle
		bee.scale=Vector3.ONE*maxf(TINY,1.-smoothstep(.85,1.,u))
		_beat(bee,u*70.+i)

static func _reel_in(t,fist,origin,end):
	fist.position=origin.lerp(end,t)
	animate_projectile(fist,7,origin,end,t,0.)

static func _build_hit(hit,_arena,kind):
	match kind:
		0:
			hit.add_child(_spray("Splitter",7,1.3,4.6,12.,.5))
			hit.add_child(_spray("Flocke",3,.7,1.2,-.5,.35))
			hit.add_child(_spray("Stern",3,.75,2.4,2.,.3))
		1:
			hit.add_child(_spray("Tropfen",18,1.25,5.2,14.,.7,75.))
			_add_bit(hit,"Fladen")
		2:
			hit.add_child(_spray("Flocke",12,1.15,3.6,1.5,.5))
			_add_bit(hit,"Wirbel").name="Kern"
		3:
			hit.add_child(_spray("Flocke",20,3.2,5.2,-1.,.75))
			hit.add_child(_spray("Perle",34,1.9,10.,15.,1.,70.))
			hit.add_child(_spray("Stern",9,1.9,7.,6.,.55))
			_add_bit(hit,"Flocke").name="Kern"
		4:
			for j in BEES: _add_bee(hit)
			hit.add_child(_spray("Honig",9,.9,3.6,12.,.5))
			hit.add_child(_spray("Stern",4,.7,3.,3.,.35))
		5:
			hit.add_child(_spray("Kristall",18,1.7,5.6,13.,.65,80.))
			hit.add_child(_spray("Schneeflocke",16,1.5,3.2,1.2,.8))
			_add_bit(hit,"Flocke").name="Kern"
		6:
			hit.add_child(_spray("Funke",34,2.4,6.4,-2.,.6,85.))
			hit.add_child(_spray("Flocke",6,1.3,2.2,-2.5,.8))
			_add_bit(hit,"Flamme").name="Kern"
		7:
			hit.add_child(_spray("Stern",11,1.5,6.4,7.,.6))
			hit.add_child(_spray("Flocke",8,1.2,4.2,-.4,.45))
			_add_bit(hit,"Wumms").name="Kern"
		8:
			hit.add_child(_spray("Blatt",18,1.9,6.,1.5,.8))
			hit.add_child(_spray("Flocke",9,1.1,4.6,-.5,.6))
			_add_bit(hit,"Boe").name="Kern"
		9:
			hit.add_child(_spray("Mus",14,1.3,4.6,13.,.6,80.))
			hit.add_child(_spray("Stern",5,.9,3.6,4.,.45))

static func _add_bee(parent):
	var bee=_add_bit(parent,"Biene")
	for side in [1,-1]:
		var wing=_add_bit(bee,"Schwinge")
		wing.position=Vector3(.03*side,.1,.024)
		wing.scale.x=side

static func _beat(bee,phase):
	for i in 2: bee.get_child(i).rotation.z=(1-2*i)*(.25+.75*sin(phase))

static func _add_bit(parent,name):
	var part=MeshInstance3D.new()
	part.mesh=_bit(name)
	part.name=name
	parent.add_child(part)
	return part

static func projectile(arena,kind:int) -> Node3D:
	var shot=_instance(arena,"shot_"+arena.TOWERS[kind],kind,_build)
	arena.add_child(shot)
	return shot

# Share the meshes and materials across both a volley and the group it hits.
static func _instance(arena,key,kind,builder) -> Node3D:
	if not arena.cached_models.has(key):
		var model=Node3D.new()
		model.name=key
		builder.call(model,arena,kind)
		for part in model.find_children("*","GeometryInstance3D",true,false):
			part.owner=model
			part.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var scene=PackedScene.new()
		scene.pack(model)
		arena.cached_models[key]=scene
		model.free()
	return arena.cached_models[key].instantiate()

static func _build(shot,arena,kind):
	match kind:
		0,1,2,3,5: _add_bit(shot,["Kern","Klecks","Wirbel","Flasche","","Eisbrocken"][kind])
		4:
			for i in 3: _add_bee(shot)
		6:
			_add_bit(shot,"Schote")
			for i in 3: # A tail of fire
				var flame=_add_bit(shot,"Flamme")
				flame.position=Vector3(.1*(i-1),.04*(i%2),-.42)
				flame.rotation.x=-PI*.5
		7,9:
			# Reuse the actual launched model, including its painted details.
			var tower=arena.model(arena.TOWERS[kind])
			var part=MeshInstance3D.new()
			part.mesh=tower.find_child("Faust" if kind==7 else "Frucht",true,false).mesh
			shot.add_child(part)
			tower.free()
			if kind==7: _add_bit(shot,"Spirale")
		8:
			for i in 2: _add_bit(shot,"Boe").position.z=-.9*i
	var bit=TRAIL[kind]
	var crumbs=_spray(bit[0],bit[1],bit[2],bit[3],bit[4],.3)
	crumbs.one_shot=false
	crumbs.explosiveness=0.
	shot.add_child(crumbs)

static func animate_projectile(shot,kind,origin,end,t,age):
	var dir=origin.direction_to(end)
	shot.basis=Basis.from_euler(Vector3(-asin(dir.y),atan2(dir.x,dir.z),0))
	match kind:
		0: # Drilling through the air, point first
			shot.rotate_object_local(Vector3.RIGHT,PI*.5)
			shot.rotate_object_local(Vector3.UP,age*19.)
		1: # A wobbling lump with its tail behind
			var wobble=.2*sin(age*21.)*(1.-.5*t)
			shot.rotate_object_local(Vector3.RIGHT,PI*.5*smoothstep(0.,.3,t))
			shot.scale=Vector3(1.-wobble,1.+wobble,1.-wobble)*(.85+.3*t)
		2:
			shot.rotation=Vector3(.35*sin(age*9.),age*17.,0.)
			shot.scale=Vector3.ONE*(.7+.7*t)
		3: # Shaken, tumbling end over end, about to go off
			shot.rotate_object_local(Vector3.RIGHT,t*TAU*2.)
			shot.scale=Vector3.ONE*(1.+.14*t*sin(age*34.))
		4:
			for i in 3:
				var bee=shot.get_child(i)
				var angle=i*TAU/3.+t*9.
				var spread=.09+.46*sin(t*PI)
				bee.position=Vector3(cos(angle)*spread,sin(angle)*spread,.2*sin(t*15.+i))
				bee.rotation.z=.4*sin(t*12.+i*2.)
				_beat(bee,age*63.+i)
		5:
			shot.rotate_object_local(Vector3.BACK,t*TAU*1.5)
			shot.scale=Vector3.ONE*(.75+.5*smoothstep(0.,.3,t))
		6:
			shot.rotate_object_local(Vector3.BACK,t*TAU*1.5)
			for i in 3:
				var lick=sin(age*37.+i*2.1)
				shot.get_child(i+1).scale=Vector3(1.-.2*lick,1.1+.35*lick,1.-.2*lick)
		7:
			var back=origin-shot.position
			var coil=shot.get_child(1)
			coil.visible=back.length()>.05
			if coil.visible: coil.basis=shot.basis.inverse()*Basis.looking_at(back)*Basis.from_scale(Vector3(1.,1.,back.length()))
			shot.get_child(0).scale=Vector3(1.,1.,1.+.25*sin(PI*t))
		8:
			shot.rotate_object_local(Vector3.BACK,-age*9.)
			shot.scale=Vector3.ONE*(.6+1.1*t)
		9: shot.rotate_object_local(Vector3.RIGHT,t*TAU*2.)

# The skins hop out of the bunch, slap down and lie in wait.
static func _peels(arena,at):
	for i in 4:
		var point=at+Vector3.RIGHT.rotated(Vector3.UP,i*TAU/4.+at.x)*(.7+.3*i)
		var ground=arena._walk_floor(point)
		if not is_finite(ground): continue
		var peel=_add_bit(arena,"Schale")
		var tween=peel.create_tween()
		tween.tween_method(_drop.bind(peel,at+Vector3.UP,Vector3(point.x,ground+.02,point.z)),0.,1.,.3+.05*i)
		tween.tween_property(peel,"scale",Vector3(1.3,.5,1.3),.06)
		tween.tween_property(peel,"scale",Vector3.ONE,.14)
		tween.tween_property(peel,"scale",Vector3.ONE*TINY,.4).set_delay(.8)
		tween.tween_callback(peel.queue_free)

static func _drop(t,peel,from,to):
	peel.position=from.lerp(to,t)+Vector3.UP*3.2*t*(1.-t)
	peel.rotation=Vector3(TAU*(1.-t),to.x*3.,0.)

static func coat(arena,e,kind,remaining):
	var key=COATS[kind]
	var effect=e.node.get_node_or_null(key)
	if remaining<=0.:
		if effect:
			e.node.remove_child(effect)
			effect.queue_free()
			if kind==5: _shatter(arena,e)
		return
	if not effect:
		effect=_instance(arena,key,kind,_build_coat)
		effect.set_meta("born",arena.age)
		e.node.add_child(effect)
	var fresh=clampf((arena.age-effect.get_meta("born"))/.2,0.,1.)
	var size=(1.7 if arena.big_enemy(e.kind) else (.5 if e.kind==arena.Thieves.SMALL else 1.))*smoothstep(0.,.18 if kind!=5 else .03,remaining)
	var pop=1.+.35*sin(PI*fresh)*(1.-fresh)
	effect.scale=Vector3(pop,fresh*pop,pop)*maxf(TINY,size)
	match kind:
		5: effect.rotation.z=.025*sin(arena.age*70.)*smoothstep(.4,0.,remaining) # About to crack
		6:
			for i in FLAMES:
				var flame=effect.get_child(i)
				var pulse=arena.age*17.+i*2.7+e.uid
				flame.scale=Vector3.ONE*(1.05-.22*(i%3))*Vector3(1.-.12*sin(pulse),1.+.35*sin(pulse),1.)
				flame.rotation.z=.2*sin(pulse*.7)
		9: effect.rotation.y=arena.age*5.

static func _shatter(arena,e):
	var burst=_instance(arena,"hit_frost",5,_build_shatter)
	burst.position=e.at+Vector3.UP
	arena.add_child(burst)
	for bits in burst.get_children(): bits.restart()
	burst.create_tween().tween_callback(burst.queue_free).set_delay(1.)

static func _build_shatter(burst,_arena,_kind):
	for bit in [["Kristall",26,2.6,5.,14.,.8],["Schneeflocke",8,1.3,2.4,1.,.8]]:
		var bits=_spray(bit[0],bit[1],bit[2],bit[3],bit[4],bit[5],110.)
		bits.emission_shape=CPUParticles3D.EMISSION_SHAPE_SPHERE
		bits.emission_sphere_radius=.7
		burst.add_child(bits)

static func _build_coat(effect,_arena,kind):
	match kind:
		5:
			var glass=StandardMaterial3D.new()
			glass.vertex_color_use_as_albedo=true
			glass.albedo_color=Color(1,1,1,.5)
			glass.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
			glass.roughness=.08
			glass.rim_enabled=true
			glass.rim=.8
			_add_bit(effect,"Eisblock").material_override=glass
			_add_bit(effect,"Reif")
		6:
			for i in FLAMES:
				var flame=_add_bit(effect,"Flamme")
				flame.rotation.y=i*2.4
				flame.position=Vector3.RIGHT.rotated(Vector3.UP,flame.rotation.y)*(.72-.2*(i%3))+Vector3.UP*(.35+.62*(i%3))
			var sparks=_spray("Funke",12,1.7,2.6,-2.,.6,16.)
			sparks.one_shot=false
			sparks.explosiveness=0.
			sparks.position.y=.7
			sparks.emission_shape=CPUParticles3D.EMISSION_SHAPE_SPHERE
			sparks.emission_sphere_radius=.6
			effect.add_child(sparks)
		9:
			for i in 4:
				var star=_add_bit(effect,"Stern")
				star.position=Vector3.RIGHT.rotated(Vector3.UP,i*TAU/4.)*.52+Vector3.UP*(1.95+.08*(i%2))
				star.rotation.y=i*TAU/4.
				star.scale=Vector3.ONE*1.15
