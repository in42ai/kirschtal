extends RefCounted
## The host and spectators can track the flock without any scene nodes.

const RESPAWN=12.
const PLUMAGE=[
	["099aab","54ebcb","243966"],
	["db436d","ffad63","583568"],
	["5668d5","b1b8ff","352c6a"]
]

var arena
var burst=preload("res://burst.gd").new()
var positions={}
var away={}
var alert={}
var flock=[]
var steeple:Vector3

func _init(world):
	arena=world

func setup():
	for prop in arena.props.values():
		if prop.kind=="glockenturm":
			steeple=prop.at
			for part in prop.parts.values():
				steeple.y=maxf(steeple.y,(prop.body.transform*part.form.bounds).end.y)
	if arena.show_visuals:
		var plumage=Plumage.new()
		for colors in PLUMAGE:
			var parts=plumage.build(colors)
			for j in 2:
				var body=MeshInstance3D.new()
				body.mesh=parts[0]
				arena.add_child(body)
				for s in [-1,1]:
					var wing=MeshInstance3D.new()
					wing.name="FluegelL" if s<0 else "FluegelR"
					wing.mesh=parts[1 if s<0 else 2]
					wing.position=Vector3(s*.23,.04,.05)
					body.add_child(wing)
				flock.append(body)
	tick(0.)

func _flight(i,a,b):
	var at=Vector3((10.+3.3*i)*sin(a),6.+i*1.12+sin(b)*1.17,-6.-(8.+2.7*i)*cos(a))
	# The outer loops pass over the orchard and the church spire.
	at.y=maxf(at.y,arena.terrain.height_at(at.x,at.z)+minf(4.5+1.5*i,7.5))
	var distance=Vector2(at.x-steeple.x,at.z-steeple.z).length()
	at.y=lerpf(maxf(at.y,steeple.y+1.6),at.y,smoothstep(4.,16.,distance))
	return at

func scare(origin:Vector3,end:Vector3,radius:float):
	for i in positions:
		if alert.has(i): continue
		var point=positions[i]
		if point.distance_to(origin)>radius:
			if origin==end or point.distance_to(Geometry3D.get_closest_point_to_segment(point,origin,end))>3.: continue
		arena.announce(["flutter",i,arena.age])

# Climb sharply with fast wingbeats, then glide back onto the normal orbit.
func _rise(age):
	return 4.5*smoothstep(0.,.85,age)*(1.-smoothstep(1.,3.8,age))

func tick(_dt):
	for i in PLUMAGE.size()*2:
		if away.has(i):
			if arena.age<away[i]: continue
			away.erase(i)
			if arena.show_visuals: flock[i].show()
		# Opposing circuits with a slower rise and dip. Distinct wing beats
		# and short glides use match time, never the shared gameplay RNG.
		var speed=(1. if i%2==0 else -1.)*(.44-.046*i)
		var a=i*2.39+arena.age*speed
		var b=arena.age*(.69+.043*i)+i
		var since=arena.age-alert[i] if alert.has(i) else 4.
		if since>=3.8: alert.erase(i)
		var at=_flight(i,a,b)+Vector3.UP*_rise(since)
		positions[i]=at
		if not arena.show_visuals: continue
		var bird=flock[i]
		var direction=_flight(i,a+speed*.1,b+.1*(.69+.043*i))+Vector3.UP*_rise(since+.1)-at
		bird.position=at
		bird.basis=Basis.looking_at(direction).rotated(direction.normalized(),speed*.63)
		var stroke=.18+.86*sin(arena.age*(16.+i)+i)*smoothstep(-.9,.12,sin(b*2.))
		if since<1.: stroke=.4+sin(since*31.)
		bird.get_child(0).rotation.z=-stroke
		bird.get_child(1).rotation.z=stroke

func pop(index:int,at:Vector3,blood:bool):
	positions.erase(index)
	alert.erase(index)
	away[index]=arena.age+RESPAWN
	if not arena.show_visuals: return
	var bird=flock[index]
	bird.hide()
	burst.explode(arena,at,burst.fragments(bird.get_children()),true,blood,.5)

func defeat(at:Vector3,kind:int,blood:bool):
	if not arena.show_visuals: return
	burst.defeat(arena,at,kind,blood)

# Merge each painted part into a single draw. The two pivoting wings double as
# loose feathers when the bird bursts.
class Plumage:
	var sphere
	var material=StandardMaterial3D.new()
	var surface=SurfaceTool.new()
	var offset=0

	func _init():
		var ball=SphereMesh.new()
		ball.radius=1.
		ball.height=2.
		ball.radial_segments=10
		ball.rings=5
		sphere=ball.get_mesh_arrays()
		material.vertex_color_use_as_albedo=true
		material.roughness=.76

	func oval(center:Vector3,radii:Vector3,paint:String,yaw=0.):
		var turn=Basis(Vector3.UP,yaw)
		surface.set_color(Color(paint).srgb_to_linear())
		for v in sphere[Mesh.ARRAY_VERTEX]:
			surface.set_normal(turn*(v/radii).normalized())
			surface.add_vertex(center+turn*(v*radii))
		for k in sphere[Mesh.ARRAY_INDEX]: surface.add_index(k+offset)
		offset+=sphere[Mesh.ARRAY_VERTEX].size()

	func build(colors):
		var main=colors[0]
		var trim=colors[1]
		var tip=colors[2]
		offset=0
		surface.begin(Mesh.PRIMITIVE_TRIANGLES)
		oval(Vector3.ZERO,Vector3(.32,.3,.44),main)
		oval(Vector3(0,-.093,-.055),Vector3(.297,.248,.347),"ffdc90")
		oval(Vector3(0,.15,-.268),Vector3(.31,.297,.303),main)
		oval(Vector3(0,.093,-.39),Vector3(.265,.203,.208),"fff1cf")
		oval(Vector3(0,.113,-.605),Vector3(.11,.06,.147),"ff9b27")
		oval(Vector3(0,.06,-.588),Vector3(.093,.048,.118),"db5234")
		for s in [-1,1]:
			oval(Vector3(s*.162,.201,-.508),Vector3(.077,.098,.064),tip)
			oval(Vector3(s*.17,.239,-.562),Vector3.ONE*.023,"fffafa")
			oval(Vector3(s*.219,.104,-.503),Vector3(.044,.023,.022),"ff8671",-s*.53)
			oval(Vector3(s*.058,.434,-.225),Vector3(.055,.058,.151),trim,s*.36)
			oval(Vector3(s*.092,-.234,.137),Vector3(.065,.057,.118),"ff9623")
			oval(Vector3(s*.105,.049,.454),Vector3(.103,.057,.329),tip,s*.3)
			oval(Vector3(s*.087,.063,.425),Vector3(.094,.069,.214),trim,s*.3)
		surface.set_material(material)
		var parts=[surface.commit()]
		for s in [-1,1]:
			offset=0
			surface.begin(Mesh.PRIMITIVE_TRIANGLES)
			for k in 4:
				var yaw=-s*(.12+.22*k)
				oval(Vector3(s*(.408-.044*k),0,-.105+.116*k),Vector3(.384,.05,.101),tip,yaw)
				oval(Vector3(s*(.29-.028*k),.006,-.128+.104*k),Vector3(.285,.061,.092),trim,yaw)
			oval(Vector3(.17*s,.018,0),Vector3(.337,.091,.206),main,-s*.2)
			surface.set_material(material)
			parts.append(surface.commit())
		return parts
