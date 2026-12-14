extends Node3D
## Cosmetic collisions only. The arena and the authoritative game ignore layer 8.

const LIMIT=4096
const LAYER=8
const STRIDE=8

class Piece extends RigidBody3D:
	var rest=0
	var marks=3
	var last_mark:Vector3
	var art=MeshInstance3D.new()
	var bounds:AABB

var arena
var bodies=Node3D.new()
var shapes={}
var material=PhysicsMaterial.new()
var sphere=SphereShape3D.new()
var column=BoxShape3D.new()
var query=PhysicsShapeQueryParameters3D.new()
var changes=[]
var feet={}
var phase=0

func _ready():
	arena=get_parent()
	add_child(bodies)
	material.bounce=.14
	material.friction=.85
	query.collision_mask=LAYER
	arena.terrain.changed.connect(disturb)

func _exit_tree():
	arena.terrain.changed.disconnect(disturb)

func toss(mesh:Mesh,at:Vector3,velocity:Vector3):
	if bodies.get_child_count()>=LIMIT: _retire(bodies.get_child(0))
	var piece=Piece.new()
	piece.collision_layer=LAYER
	piece.collision_mask=1|LAYER
	piece.continuous_cd=true
	piece.physics_material_override=material
	piece.linear_damp=.36
	piece.angular_damp=1.1
	piece.position=at
	piece.last_mark=at
	piece.linear_velocity=velocity
	piece.angular_velocity=velocity.cross(Vector3.UP)*3.
	if not shapes.has(mesh):
		var shape=BoxShape3D.new()
		shape.size=mesh.get_aabb().size
		shapes[mesh]=shape
	var collision=CollisionShape3D.new()
	collision.shape=shapes[mesh]
	piece.bounds=AABB(-collision.shape.size*.5,collision.shape.size)
	piece.add_child(collision)
	piece.art.mesh=mesh
	piece.art.position=-mesh.get_aabb().get_center()
	piece.art.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	piece.add_child(piece.art)
	bodies.add_child(piece)

func _retire(piece:Piece):
	# Release the collider immediately, then shrink the mesh around its centre.
	var pose=piece.transform
	disturb(pose.origin,piece.bounds.size.length()*.5)
	var art=piece.art
	art.reparent(self)
	piece.free()
	var tween=art.create_tween().set_parallel().set_trans(Tween.TRANS_SINE)
	tween.tween_property(art,"scale",Vector3.ONE*.01,1.3)
	tween.tween_property(art,"position",pose.origin,1.3)
	tween.chain().tween_callback(art.queue_free)

# Changes can arrive as network events. Perform the spatial queries on a physics tick.
func disturb(at:Vector3,radius:float):
	changes.append([at,radius,false])

func blast(at:Vector3,radius:float):
	changes.append([at,radius+2.,true])

func _near(at:Vector3,shape:Shape3D):
	query.shape=shape
	query.transform=Transform3D(Basis(),to_global(at))
	return get_world_3d().direct_space_state.intersect_shape(query,LIMIT)

func _wake(piece:Piece):
	piece.rest=0
	piece.freeze=false
	piece.sleeping=false

func _disturb(at:Vector3,radius:float,blast_wave:bool):
	# Release the whole stack above a lost support, including its upper layers.
	var width=(radius+.6)*2.
	column.size=Vector3(width,width+40.,width)
	for hit in _near(at+Vector3.UP*20.,column):
		var piece:Piece=hit.collider
		_wake(piece)
		var delta=piece.position-at
		if not blast_wave or delta.length()>=radius: continue
		var power=1.-delta.length()/radius
		delta.y=0
		piece.apply_central_impulse((delta.normalized()*.76+Vector3.UP)*(2.+power*6.))
		piece.angular_velocity+=delta.cross(Vector3.UP)*3.

func _kick(player):
	var at:Vector3=player.at
	var move:Vector3=at-feet.get(player.body,at)
	feet[player.body]=at
	move.y=0
	if player.down>0 or move.length()<.05 or move.length()>1.4: return
	var center=at+Vector3.UP*.19+move.normalized()*.16
	sphere.radius=.43
	for hit in _near(center,sphere):
		var piece:Piece=hit.collider
		if piece.linear_velocity.length_squared()>4.: continue
		if piece.freeze: disturb(piece.position,.5)
		_wake(piece)
		var push=move.normalized()*3.2+Vector3.UP*1.65
		piece.apply_central_impulse(push)
		piece.angular_velocity+=push.cross(Vector3.UP)*2.

func _mark(piece:Piece):
	var at=piece.position
	if piece.marks==0 or not arena.pools or at.distance_squared_to(piece.last_mark)<.12: return
	at.y=(piece.transform*piece.bounds).position.y
	var floor_y=arena.terrain.floor_at(at.x,at.y+.22,at.z)
	if absf(floor_y-at.y)>.16: return
	piece.marks-=1
	piece.last_mark=piece.position
	arena.pools.smear(Vector3(at.x,floor_y,at.z))

func _physics_process(_dt):
	for change in changes: _disturb(change[0],change[1],change[2])
	changes.clear()
	if phase%4==0:
		for player in arena.roster.values(): _kick(player)
	# Sample a different eighth every tick. Frozen bodies retain their collider.
	for i in range(bodies.get_child_count()-1-phase,-1,-STRIDE):
		var piece:Piece=bodies.get_child(i)
		if piece.freeze: continue
		var at=piece.position
		if at.y< -13. or absf(at.x)>65. or absf(at.z)>65.:
			piece.free()
			continue
		if piece.sleeping or piece.linear_velocity.length()<.23 and piece.angular_velocity.length()<.72:
			piece.rest+=1
			if piece.rest>=4: piece.freeze=true
		else:
			piece.rest=0
			_mark(piece)
	phase=(phase+1)%STRIDE
