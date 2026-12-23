extends Node3D
## The last picture of a match, behind the result panel. The match clock stands still,
## so the scene keeps its own time and lends it to Knödel.
const BOWL=Vector3(.926,.06,.064)
const PETALS=90
const SPILLED=17
const TINTS=[Color("e32543"),Color("fff4d6"),Color("ffb93d"),Color("2f8577"),Color("ff8a92")]
var arena
var guard
var won=false
var clock=0.
var scene
var spoon
var wreath
var shards=[]
var tear
var cherries:MultiMeshInstance3D
var petals:MultiMeshInstance3D

func setup(world,victory):
	arena=world
	guard=world.guard
	won=victory
	guard.phase=guard.WATCH
	guard.bark_at=-20.
	guard.cheer_at=-20.
	guard.ending=1 if won else -1
	guard.render(0.)
	if won: _celebrate()
	else: _smash()
	_process(0.)

func _swarm(mesh,count,tinted):
	var mm=MultiMesh.new()
	mm.transform_format=MultiMesh.TRANSFORM_3D
	mm.use_colors=tinted
	mm.mesh=mesh
	mm.instance_count=count
	var swarm=MultiMeshInstance3D.new()
	swarm.multimesh=mm
	add_child(swarm)
	return swarm

func _celebrate():
	scene=arena.model("sieg")
	add_child(scene)
	spoon=scene.get_node("Loeffel")
	wreath=scene.get_node("Kranz")
	var medal=scene.get_node("Orden")
	scene.remove_child(medal)
	guard.body.add_child(medal)
	medal.position=Vector3.ZERO
	var petal=scene.get_node("Blatt")
	petal.hide()
	petals=_swarm(petal.mesh,PETALS,true)
	for i in PETALS: petals.multimesh.set_instance_color(i,TINTS[i%TINTS.size()].srgb_to_linear())
	cherries=_swarm(guard.treat.mesh,7,false)

func _smash():
	arena.knoedel.get_node("Schale").hide()
	scene=arena.model("scherben")
	add_child(scene)
	for i in 8: shards.append([scene.get_node("Scherbe%d"%i),scene.get_node("Scherbe%d"%i).position])
	tear=scene.get_node("Traene")
	var cherry=scene.get_node("Kirsche")
	cherry.hide()
	cherries=_swarm(cherry.mesh,SPILLED,false)

func _process(dt):
	clock+=dt
	guard.after=clock
	if won and fmod(clock,2.6)<dt: guard.cheer_at=arena.age+clock
	guard.render(dt)
	if won: _ceremony()
	else: _wreck()

func _ceremony():
	# Sceptre, conductor's baton and cutlery in one.
	var paw=guard.body.transform*guard.arms[1].transform*guard.PAW
	var rise=smoothstep(0.,.5,clock)
	spoon.position=paw
	spoon.rotation=Vector3(.12+.1*sin(clock*8.7),0.,-.16+.13*sin(clock*4.35))
	spoon.scale=Vector3.ONE*maxf(.01,.86*rise)
	var land=clampf(clock/.55,0.,1.)
	wreath.scale=Vector3.ONE*(1.+.5*(1.-land)**2+.06*sin(land*PI*3.)*(1.-land))
	wreath.position.y=.06+1.9*(1.-land)**2
	for i in 7:
		# The bowl joins in.
		var beat=clock*1.15+i*.143*2.
		var u=fmod(beat,1.)
		var a=i*2.4+floorf(beat)*1.7
		var r=.12+.4*fmod(i*.37,1.)
		var at=BOWL+Vector3(cos(a)*r,1.02+4.*u*(1.-u)*(.75+.12*(i%4)),sin(a)*r)
		cherries.multimesh.set_instance_transform(i,Transform3D(Basis.from_euler(Vector3(u*6.,a,u*3.)),at))
	for i in PETALS:
		var fall=.5+.22*fmod(i*.618,1.)
		var y=4.6-fmod(clock*fall+i*.317,1.)*4.6
		var a=i*2.39996
		var r=.5+2.7*sqrt(fmod(i*.7549,1.))
		var drift=Vector3(.3*sin(clock*1.3+i),0.,.24*cos(clock*1.1+i*1.7))
		var spin=Basis.from_euler(Vector3(clock*(3.+i%4)+i,clock*1.7+i,sin(clock*2.+i)))
		petals.multimesh.set_instance_transform(i,Transform3D(spin.scaled(Vector3.ONE*1.6*smoothstep(0.,.4,y)),Vector3(cos(a)*r,y,sin(a)*r)+drift))

# Up, down, one bounce: height above the ground for something thrown at time zero.
static func _throw(t,from,speed,floor_y):
	var fall=(speed+sqrt(speed*speed+19.6*(from-floor_y)))/9.8
	if t<fall: return Vector2(from+speed*t-4.9*t*t,t/fall)
	var back=(t-fall)/.34
	return Vector2(floor_y+(.42*back*(1.-back) if back<1. else 0.),1.)

func _wreck():
	var t=maxf(0.,clock-.12)
	for i in shards.size():
		var node=shards[i][0]
		var from=shards[i][1]
		var out=Vector3(from.x-BOWL.x,0.,from.z-BOWL.z).normalized()
		var path=_throw(t,from.y,2.6+.5*(i%3),.1)
		node.position=from+out*(.55+.16*(i%4))*path.y
		node.position.y=path.x
		# Tumbles over outwards, then rocks on its curved back until it lies still.
		var rest=smoothstep(.95,1.,path.y)
		var angle=path.y*(PI*.5+(TAU if i%3==1 else 0.))+.3*rest*exp(-1.7*t)*sin(t*9.+i)
		node.basis=Basis(out.cross(Vector3.DOWN).normalized(),angle)
	for i in SPILLED:
		var a=i*2.39996
		var out=Vector3(cos(a),0.,sin(a))
		var path=_throw(t,.95+.03*(i%6),2.2+.32*(i%5),.17)
		var roll=.75+.5*fmod(i*.618,1.)+.45*(1.-exp(-1.4*maxf(0.,t-.8)))
		var from=.15+.5*sqrt(i/float(SPILLED))
		var at=BOWL+out*lerpf(from,.3+roll,path.y)
		if i==0:
			# One of them rolls all the way to his feet. It is the last one.
			at=(BOWL+Vector3(-.1,0.,.6)).lerp(Vector3(-.45,0.,1.42),smoothstep(.2,2.6,t))
		at.y=path.x
		cherries.multimesh.set_instance_transform(i,Transform3D(Basis(out.cross(Vector3.DOWN).normalized(),(at-BOWL).length()*7.),at))
	var u=fmod(clock,2.42)/2.42
	tear.visible=clock>2.4 and u<.42
	if tear.visible:
		var eye=guard.head.global_transform*Vector3(.25,.42,.6)
		var drop=u/.42
		tear.global_position=eye+Vector3(0.,-1.5*drop*drop-.1*drop,.12*drop)
		tear.scale=Vector3.ONE*smoothstep(0.,.25,drop)*2.
