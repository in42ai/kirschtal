extends RefCounted
## Only the host chooses a target and applies collisions. Both cameras share the
## same resting pose, including when a guest takes over a bot's place.
enum { WATCH, CHASE, RETURN, NAP }
const HOME=Vector3(-.88,0,-.18)
const DURATION=10.
var arena
var at=HOME
var yaw=0.
var phase=WATCH
var rage=0.
var ends=0.
var bark_at=-20.
var cheer_at=-20.
var rest_y=0.
var next_hit={}
var runner
var head
var body

func _init(world):
	arena=world

func tick(dt):
	var now=arena.age
	if phase==NAP:
		if now>=ends: phase=WATCH
		return
	if phase==CHASE and now>=ends:
		phase=RETURN
		next_hit.clear()
	if phase==RETURN:
		_move(HOME,dt)
		if at.distance_to(HOME)<.32:
			at=HOME
			phase=NAP
			ends=now+5.
		return
	if phase==WATCH and arena.enemies.is_empty(): return
	var target=null
	var nearest=INF
	for e in arena.enemies.values():
		var d=at.distance_squared_to(e.at)
		if d<nearest and (phase==WATCH or not arena.airborne(e.kind)):
			target=e
			nearest=d
	if phase==WATCH:
		rage=minf(100.,rage+dt*(6. if nearest<144 else 1.))
		if rage>=100. or (nearest<81. and now-bark_at>=3.):
			arena.announce(["woof"])
		if rage>=100.:
			phase=CHASE
			ends=now+DURATION
			rage=0.
		return
	if not target:
		var turn=(DURATION+now-ends)*1.95
		_move(HOME+Vector3(sin(turn)*4.8,0.,cos(turn)*4.8),dt)
		return
	_move(target.at,dt)
	for uid in arena.enemies.keys():
		if not arena.enemies.has(uid) or next_hit.get(uid,0.)>now: continue
		var e=arena.enemies[uid]
		if arena.airborne(e.kind) or at.distance_squared_to(e.at)>3.4: continue
		next_hit[uid]=now+1.15
		arena.launch(uid,at,10.)
		arena._hit(uid,75+arena.wave*10,at)
		if now-bark_at>.85: arena.announce(["woof"])

func _move(goal,dt):
	var delta=goal-at
	if delta.x*delta.x+delta.z*delta.z>.01: yaw=atan2(delta.x,delta.z)
	var next=at.move_toward(Vector3(goal.x,at.y,goal.z),dt*12.)
	var floor_y=arena.terrain.height_at(next.x,next.z)
	if arena.bridge_at(next) and (goal.y>7. or at.y>7.): floor_y=maxf(floor_y,9.)
	if arena.terrain.voxels.in_water(next.x,next.z): floor_y=maxf(floor_y,arena.Water.LEVEL-.37)
	next.y=move_toward(at.y,maxf(floor_y,-3.),dt*17.)
	at=next

func _setup():
	body=arena.knoedel.get_node("Hund")
	rest_y=body.position.y
	head=body.get_node("Kopf")
	runner=arena.model("laufhund")
	arena.add_child(runner)
	runner.position=HOME
	var face=head.duplicate()
	face.name="Kopf"
	face.position=Vector3(0,.82,.59)
	runner.add_child(face)

func render(dt):
	if not body: _setup()
	var t=arena.age
	var active=phase==CHASE or phase==RETURN
	runner.visible=active
	body.visible=not active
	var bark=1.-smoothstep(.06,.41,t-bark_at)
	# Two happy hops are purely cosmetic, even mid-charge or mid-nap.
	var cheer=clampf((t-cheer_at)/1.44,0.,1.)
	var hop=sin(cheer*TAU)**2
	if active:
		var leap=sin(t*16.)
		runner.position=runner.position.lerp(at+Vector3.UP*(.20*absf(leap)+.42*bark+.32*hop),minf(1.,dt*24.))
		runner.rotation.y=lerp_angle(runner.rotation.y,yaw,minf(1.,dt*16.))
		var trunk=runner.get_node("Rumpf")
		trunk.rotation.x=leap*.13
		trunk.get_node("Schwanz").rotation.y=(.83+.39*hop)*sin(t*25.)
		for side in ["L","R"]:
			var kick=sin(t*16.+(.54 if side=="R" else 0.))*.93
			trunk.get_node("Vorne"+side).rotation.x=kick
			trunk.get_node("Hinten"+side).rotation.x=-kick
		runner.get_node("Kopf").rotation.x=-.24-bark*.34+leap*.075-.19*hop
		return
	runner.position=HOME+Vector3.UP*.42
	var target=null
	var best=24.*24.
	for e in arena.enemies.values():
		var d=e.at.distance_squared_to(HOME)
		if d<best:
			target=e.at-HOME
			best=d
	var asleep=cheer>=1. and (phase==NAP or (target==null and fmod(t,18.)>10.))
	var scratch=sin(t*23.)*.5+.5 if cheer>=1. and not asleep and target==null and fmod(t,18.)>5. and fmod(t,18.)<7. else 0.
	body.scale.y=1.+(.04 if phase==NAP else .018)*sin(t*(7. if phase==NAP else 2.4))
	body.position.y=rest_y+.29*hop
	body.rotation.z=.14*hop*sin(cheer*TAU)
	body.get_node("PfoteL").rotation.x=-1.16*hop
	body.get_node("PfoteR").rotation.x=-1.38*scratch-1.16*hop
	body.get_node("PfoteR").rotation.z=.62*scratch
	var look=clampf(atan2(target.x,target.z),-1.21,1.21) if target!=null else .23*sin(t*.76)
	head.rotation.y=lerp_angle(head.rotation.y,look,minf(dt*6.,1.))
	head.rotation.x=lerpf(head.rotation.x,(.38 if asleep else .058*sin(t*3.))-.37*bark-.38*hop,minf(dt*11.,1.))
	head.rotation.z=.21*scratch+.045*cos(t*1.41)
	var lid=.09 if asleep or fmod(t,4.1)<.135 else 1.
	for eye in ["AugeL","AugeR"]:
		var mesh=head.get_node(eye)
		mesh.scale.y=lerpf(mesh.scale.y,lid,minf(dt*29.,1.))

static func bark():
	var clip=AudioStreamWAV.new()
	clip.format=AudioStreamWAV.FORMAT_16_BITS
	clip.mix_rate=22050
	var bytes=PackedByteArray()
	bytes.resize(26000)
	var phase_angle=0.
	for i in 13000:
		var t=i/22050.
		var part=t if t<.31 else t-.31
		var envelope=smoothstep(.0,.014,part)*(1.-smoothstep(.065,.236,part))
		phase_angle+=TAU*(106.+(47. if t<.31 else 26.)*sin(minf(PI,part*21.))+7.*sin(t*167.))/22050.
		var sample=sin(phase_angle)+.65*sin(2.*phase_angle)+.52*sin(4.*phase_angle+.8*sin(t*107.))
		bytes.encode_s16(i*2,roundi(tanh(sample*1.6)*envelope*22000.))
	clip.data=bytes
	return clip
