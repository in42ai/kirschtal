extends Camera3D

signal command(slot:int,at:Vector3)
signal selected(slot:int)
signal hint(text:String)
signal diving(wet:bool)

var arena
var player
var ray_at=Vector3.ZERO
var aim=null
var overhead=false
var pointer=Vector2.ZERO
var yaw=0.
var pitch=-.16
var distance=36.
var focus=Vector3.ZERO
var active_stroke=false
var cursor
var border
var path_mesh
var clock=0.
var slot=8
var tower=-1
var hands=preload("res://avatar.gd").new()
var tap=false
var swipe=0.
var swipe_time=0
var held=0.
var error=""
var preview_time=0.
var ghost
var preview=Routes.new()
var last_path=[]
var warnings=[]
var foundation=false
var break_in=false
var detours=[]
var submerged=false
var deep:Environment
var bubbles

func watch(world,id):
	arena=world
	preview.set_lanes(arena.LANES)
	player=arena.roster[id]
	player.art.visible=false
	add_child(hands)
	hands.setup(arena,player)
	near=.07
	far=420
	yaw=atan2(player.at.x,player.at.z)
	cursor=arena.ball(arena,Vector3.ZERO,1.,Color(arena.MINT,.3))
	cursor.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	border=MeshInstance3D.new()
	var torus=TorusMesh.new()
	torus.inner_radius=.98
	torus.outer_radius=1.
	torus.rings=80
	border.mesh=torus
	border.material_override=arena.material(arena.HONEY)
	arena.add_child(border)
	path_mesh=ImmediateMesh.new()
	var trail=MeshInstance3D.new()
	trail.mesh=path_mesh
	trail.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var ink=arena.material(Color("e3573b"))
	ink.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	ink.no_depth_test=true
	ink.render_priority=1
	trail.material_override=ink
	arena.add_child(trail)
	cursor.visible=false
	border.visible=false
	deep=get_world_3d().environment.duplicate()
	deep.fog_light_color=Color("2d9aab")
	deep.fog_density=.12
	deep.fog_sky_affect=.85
	deep.ambient_light_color=Color("64ced7")
	deep.tonemap_exposure=.78
	bubbles=CPUParticles3D.new()
	bubbles.amount=54
	bubbles.lifetime=2.2
	bubbles.emitting=false
	bubbles.emission_shape=CPUParticles3D.EMISSION_SHAPE_BOX
	bubbles.emission_box_extents=Vector3(2,.65,2)
	bubbles.gravity=Vector3(0,1.3,0)
	bubbles.direction=Vector3.UP
	bubbles.initial_velocity_min=.5
	bubbles.initial_velocity_max=1.2
	bubbles.scale_amount_min=.45
	bubbles.scale_amount_max=1.7
	var bubble=SphereMesh.new()
	bubble.height=.055
	bubble.radius=.0275
	bubble.radial_segments=8
	bubble.rings=4
	bubble.material=arena.material(Color(.63,.98,1,.41))
	bubbles.mesh=bubble
	bubbles.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	arena.add_child(bubbles)
	current=true
	Input.mouse_mode=Input.MOUSE_MODE_CAPTURED
	update(0.)

func _exit_tree():
	Input.mouse_mode=Input.MOUSE_MODE_VISIBLE

func select(index):
	cancel_stroke()
	if slot==index: return
	slot=index
	player.slot=index
	tower=arena.TOWER_SLOTS.find(slot)
	if ghost: ghost.queue_free()
	ghost=null
	if tower>=0:
		ghost=arena.model(arena.TOWERS[tower])
		for part in ghost.find_children("*","MeshInstance3D",true,false):
			part.transparency=.38
			part.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		ghost.hide()
		arena.add_child(ghost)
	selected.emit(index)
	held=0

func hide_preview():
	cancel_stroke()
	for node in warnings: node.hide()
	path_mesh.clear_surfaces()
	bubbles.hide()

func toggle():
	cancel_stroke()
	swipe=0.
	overhead=not overhead
	player.art.visible=overhead
	Input.mouse_mode=Input.MOUSE_MODE_VISIBLE if overhead else Input.MOUSE_MODE_CAPTURED
	if overhead: pointer=get_viewport().get_mouse_position()
	focus=player.at
	path_mesh.clear_surfaces()
	last_path.clear()
	for node in warnings: node.queue_free()
	warnings.clear()
	break_in=false
	preview_time=0.

func center_bowl():
	cancel_stroke()
	focus=Vector3.ZERO

func _scroll(steps):
	if overhead:
		distance=clampf(distance+steps*4.,12.,arena.Terrain.SIZE*.75)
	else:
		select(posmod(slot+int(steps),arena.TOOLS.size()))

func handle(event):
	# Keep the preview, held strokes and keyboard actions on the same viewport
	# coordinate as the click, including when the window is not frontmost.
	if overhead and event is InputEventMouse: pointer=event.position
	if event is InputEventPanGesture:
		if absf(event.delta.y)<=absf(event.delta.x): return
		if overhead:
			_scroll(event.delta.y/40.)
		else:
			var now=Time.get_ticks_msec()
			if now-swipe_time>200 or swipe*event.delta.y<0: swipe=0.
			swipe_time=now
			swipe+=event.delta.y
			if absf(swipe)>=48.:
				_scroll(signf(swipe))
				swipe=fmod(swipe,48.)
		return
	if event is InputEventMagnifyGesture and overhead:
		distance=clampf(distance/event.factor,12.,arena.Terrain.SIZE*.75)
		return
	if event is InputEventMouseMotion and not overhead:
		yaw-=event.relative.x*.0026
		pitch=clampf(pitch-event.relative.y*.0026,-1.47,1.3)
	if not event.is_pressed() or event.is_echo(): return
	if event is InputEventKey:
		if overhead and event.physical_keycode in [KEY_B,KEY_R,KEY_X,KEY_F]: _aim(pointer)
		match event.physical_keycode:
			KEY_V,KEY_TAB: toggle()
			KEY_1,KEY_2,KEY_3,KEY_4,KEY_5,KEY_6,KEY_7,KEY_8,KEY_9:
				var index=event.physical_keycode-KEY_1
				select(10+index if event.shift_pressed and index<6 else index)
			KEY_0: select(9)
			KEY_E: command.emit(9,player.at)
			KEY_R: _use(10)
			KEY_X: _use(11)
			KEY_SPACE:
				if overhead: center_bowl()
				else: player.jump=true
			KEY_F: _use(8)
			KEY_B: _use(12)
	if event is InputEventMouseButton:
		match event.button_index:
			MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN:
				swipe=0.
				_scroll(1 if event.button_index==MOUSE_BUTTON_WHEEL_DOWN else -1)
			MOUSE_BUTTON_LEFT:
				if slot in [8,9]:
					_press(false)
					return
				if overhead: _aim(pointer)
				active_stroke=true
				_use(_action())
				held=.28
			MOUSE_BUTTON_MIDDLE:
				if overhead: _aim(pointer)
				_use(8)
			MOUSE_BUTTON_RIGHT:
				if slot==8: _press(true)
				elif slot==1 or slot==2: select(3-slot)
				else: select(0)

func _press(fill):
	if overhead and get_viewport().gui_get_hovered_control()!=null: return
	player.fill=fill
	active_stroke=true
	tap=true

func _action():
	return arena.TOWER_ACTIONS[tower] if tower>=0 else slot

func _use(index):
	if overhead and get_viewport().gui_get_hovered_control()!=null: return
	if aim!=null:
		if index==_action() and error: hint.emit(error)
		else: command.emit(index,ray_at)

func update(dt):
	clock+=dt
	var x=float(Input.is_physical_key_pressed(KEY_D))-float(Input.is_physical_key_pressed(KEY_A))
	var z=float(Input.is_physical_key_pressed(KEY_S))-float(Input.is_physical_key_pressed(KEY_W))
	var move=Vector3(x,0,z).limit_length(1.)
	if overhead:
		yaw+=dt*1.65*(float(Input.is_physical_key_pressed(KEY_Q))-float(Input.is_physical_key_pressed(KEY_C)))
		focus+=move.rotated(Vector3.UP,yaw)*distance*.8*dt
		var edge=arena.Terrain.HALF_SIZE-4
		focus.x=clampf(focus.x,-edge,edge)
		focus.z=clampf(focus.z,-edge,edge)
		focus.y=lerpf(focus.y,arena.terrain.height_at(focus.x,focus.z),minf(dt*3,1))
		transform=Transform3D(Basis(Vector3.UP,yaw)*Basis(Vector3.RIGHT,-1.26),focus)
		position+=transform.basis.z*distance
		fov=53
		player.move=Vector3.ZERO
	else:
		transform=Transform3D(Basis(Vector3.UP,yaw)*Basis(Vector3.RIGHT,pitch),player.body.position+Vector3.UP*1.56)
		player.move=move.rotated(Vector3.UP,yaw)
		player.move.y=float(Input.is_physical_key_pressed(KEY_SPACE))-float(Input.is_physical_key_pressed(KEY_SHIFT))
		player.yaw=yaw
		fov=78
	var wet=position.y<arena.Water.LEVEL and arena.terrain.voxels.in_water(position.x,position.z)
	if wet!=submerged:
		submerged=wet
		diving.emit(wet)
		environment=deep if wet else null
		bubbles.visible=wet
		bubbles.emitting=wet
	if wet:
		deep.ambient_light_energy=lerpf(.42,.27,arena.weather.night)
		bubbles.position=position-transform.basis.z-Vector3.UP*1.35
	_aim(pointer if overhead else get_viewport().get_visible_rect().size*.5)
	held-=dt
	var button=MOUSE_BUTTON_RIGHT if slot==8 and player.fill else MOUSE_BUTTON_LEFT
	if not tap and not Input.is_mouse_button_pressed(button): active_stroke=false
	tap=false
	player.trigger=Vector3.ZERO
	if slot in [8,9] and active_stroke and player.down<=0:
		if overhead:
			if aim!=null:
				player.trigger=(player.at+arena.fruit.EYE).direction_to(ray_at)
				player.yaw=atan2(-player.trigger.x,-player.trigger.z)
		else:
			player.trigger=-transform.basis.z
	hands.update(dt,slot,overhead,player.shooting)
	if held<=0 and slot<3 and active_stroke:
		_use(slot)
		held=.26 if slot else .38
	preview_time-=dt
	if overhead and preview_time<=0:
		preview_time=.16
		_paths()

func _clear_aim():
	for p in arena.cover:
		if is_instance_valid(p): p.visible=true
	arena.cover.clear()
	aim=null
	error=""
	foundation=false

func cancel_stroke():
	_clear_aim()
	player.trigger=Vector3.ZERO
	tap=false
	active_stroke=false
	cursor.hide()
	border.hide()
	if ghost: ghost.hide()

func _aim(pixel):
	if overhead and get_viewport().gui_get_hovered_control()!=null:
		cancel_stroke()
		return
	_clear_aim()
	var ray=project_ray_normal(pixel)
	var start=project_ray_origin(pixel)
	var reach=arena.Terrain.SIZE*1.6 if overhead else arena.fruit.RANGE
	var target=start+ray*reach
	var world=arena.get_world_3d().direct_space_state
	var query=PhysicsRayQueryParameters3D.create(start,target,1)
	var hit=world.intersect_ray(query)
	if overhead and (slot in [1,2] or tower>=0) and not Input.is_key_pressed(KEY_SHIFT):
		var skip=[]
		while hit and hit.collider.has_meta("uid") and skip.size()<5:
			var id=hit.collider.get_meta("uid")
			if not arena.props.has(id): break
			var prop=arena.props[id]
			if prop.tower>=0: break
			prop.art.visible=false
			arena.cover.append(prop.art)
			skip.append(hit.collider.get_rid())
			query.exclude=skip
			hit=world.intersect_ray(query)
	var length=reach if overhead else 20.
	if hit:
		ray_at=arena.to_local(hit.position)
		length=minf(length,start.distance_to(hit.position))
		aim=hit.collider
	if slot==0:
		for e in arena.enemies.values():
			var center=e.at+Vector3.UP
			var relative=arena.to_global(center)-start
			var d=relative.dot(ray)
			if d>0 and d<length and (relative-d*ray).length()<.97 and player.at.distance_to(center)<=20.:
				length=d
				ray_at=center
				aim=e
	if slot in [8,9] and overhead:
		var picked=arena.fruit.target(arena.to_local(start),ray,length)
		if picked:
			ray_at=picked.center
			aim=picked
	if aim!=null and (slot in [1,2,7] or tower>=0):
		error=arena.can_build(multiplayer.get_unique_id(),_action(),ray_at)
	if slot==1 and aim!=null:
		if arena.props.has(arena.bridge_id) and (ray_at.distance_to(Vector3(9,9,-30))<arena.DIG or ray_at.distance_to(Vector3(-9,9,-30))<arena.DIG):
			foundation=true
		for p in arena.props.values():
			if p.at.distance_squared_to(ray_at)<arena.DIG*arena.DIG: foundation=true
	if ghost:
		ghost.visible=aim!=null and error==""
		ghost.position=ray_at
	cursor.visible=aim!=null and slot>0 and (slot not in [8,9] or overhead)
	border.visible=cursor.visible and tower>=0
	if cursor.visible:
		cursor.position=ray_at
		var radius={1:arena.DIG,2:arena.MOUND,7:.76,8:.35,9:.44}.get(slot,1.1)
		cursor.scale=Vector3.ONE*radius
		cursor.material_override.albedo_color=Color(arena.MINT if error=="" else arena.CHERRY,.42)
		if border.visible:
			var r=arena.REACH[tower]
			border.position=ray_at+Vector3.UP*.15
			border.scale=Vector3(r,4,r)

func _paths():
	var predict=aim!=null and (slot in [1,2] or tower>=0) and error==""
	var key=[arena.last_rebuild,arena.wave,slot,ray_at.snapped(Vector3.ONE*.2) if predict else null]
	if key==last_path: return
	last_path=key
	var field=arena.routes
	if predict:
		var boxes=arena.boxes.duplicate()
		if slot<=2:
			preview.set_brush(ray_at,arena.DIG if slot==1 else arena.MOUND,slot==2)
		else:
			boxes.append(ray_at+Vector3.UP*1.3)
			boxes.append(Vector3(1.,1.3,1.))
		preview.set_bridge_sections(arena.bridge_sections)
		preview.set_walkways(arena.raiders.walkways)
		preview.rebuild(arena.terrain.voxels,boxes,arena.props.has(arena.bridge_id))
		field=preview
	path_mesh.clear_surfaces()
	for node in warnings: node.queue_free()
	warnings.clear()
	break_in=false
	detours.clear()
	for index in arena.gate_count():
		var gate=arena.ENTRY[(arena.lane+index)%3]
		var start=arena.ground(gate.x,gate.y)
		var points=field.path(start)
		# The route graph has metre-long steps. Compare only complete routes.
		var current=arena.routes.path(start) if predict else points
		if points[-1].length()<=1. and current[-1].length()<=1.:
			detours.append(Vector2i(current.size()-1,points.size()-1))
		if points[-1].length()>1.:
			var spot=arena.ball(arena,points[-1]+Vector3.UP,.77,arena.CHERRY)
			spot.material_override.no_depth_test=true
			warnings.append(spot)
			break_in=true
		if points.size()<2: continue
		path_mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
		for j in range(1,points.size(),2):
			var a=points[j-1]+Vector3.UP*.12
			var b=points[j]+Vector3.UP*.12
			var right=a.direction_to(b).cross(Vector3.UP)*.31
			for v in [a-right,a+right,b,b,a+right,a-right]:
				path_mesh.surface_add_vertex(v)
		path_mesh.surface_end()
