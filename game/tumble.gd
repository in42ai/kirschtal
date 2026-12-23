extends Node3D
## A visual Jolt puppet. The host resolves displacement and damage independently.
## Detached limbs keep their model pivots as the anchors of three ball joints.

var torso:RigidBody3D
var gear:MeshInstance3D
var offset:Vector3
var kind:int

func _piece(thief,part:MeshInstance3D,velocity:Vector3,spin:Vector3):
	var body=RigidBody3D.new()
	body.collision_layer=0
	body.collision_mask=1
	body.gravity_scale=1.84
	body.linear_velocity=velocity
	body.angular_velocity=spin
	var frame=global_transform.affine_inverse()*part.global_transform
	var bounds=part.get_aabb()
	if part==thief.body and thief.head: bounds=bounds.merge(thief.head.transform*thief.head.get_aabb())
	var center=bounds.get_center()
	body.transform=Transform3D(frame.basis.orthonormalized(),frame*center)
	var mesh=MeshInstance3D.new()
	mesh.mesh=part.mesh
	mesh.scale=frame.basis.get_scale()
	mesh.position=-center*mesh.scale
	body.add_child(mesh)
	thief.mimic.hand_over(part,mesh)
	# Keep the boots, hat and any cargo on their original pivots. The
	# articulated parts get separate colliders and must not be copied here.
	for item in part.get_children():
		if not item is MeshInstance3D or not item.visible: continue
		if item in [thief.left,thief.right,thief.arm]: continue
		var accessory=item.duplicate()
		mesh.add_child(accessory)
		thief.mimic.hand_over(item,accessory)
		if item==thief.gear: gear=accessory
		elif thief.gear and item.is_ancestor_of(thief.gear): gear=accessory.get_node(item.get_path_to(thief.gear))
	var hit=CollisionShape3D.new()
	hit.shape=BoxShape3D.new()
	hit.shape.size=(bounds.size*mesh.scale*.77).max(Vector3.ONE*.065)
	body.add_child(hit)
	add_child(body)
	return body

func start(thief,e):
	kind=e.kind
	var spin=Vector3.UP.cross(e.flight)*1.8+Vector3.UP*2.7
	torso=_piece(thief,thief.body,e.flight,spin)
	torso.mass=2.
	offset=torso.position-thief.position
	for part in [thief.left,thief.right,thief.arm]:
		var at=to_local(part.global_position)
		var limb=_piece(thief,part,e.flight+spin.cross(at-torso.position),spin*2.)
		var joint=PinJoint3D.new()
		joint.position=at
		add_child(joint)
		joint.node_a=joint.get_path_to(torso)
		joint.node_b=joint.get_path_to(limb)

# Pull the torso towards authoritative samples, leaving the limbs free to spin.
func follow(at:Vector3,dt:float):
	var error=at+offset-torso.position
	torso.linear_velocity+=error.limit_length(1.)*minf(2.,66.*dt)

func finish():
	var tween=create_tween()
	tween.tween_interval(.47)
	tween.tween_callback(_shed)

func _shed():
	var arena=get_parent()
	arena.birds.burst.shed(arena,kind,torso.position,arena.blood)
	queue_free()
