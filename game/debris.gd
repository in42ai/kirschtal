extends RefCounted
## Only the host runs Jolt. Replicas follow the moving bodies until a reliable
## landing turns them into identical, destructible obstacles or diggable earth.

const Dust=preload("res://dust.gd")
var arena
var moving={}
var impacts=[]
var restoring=false

func _init(world):
	arena=world

func _piece(uid,pose,kind,size):
	var body=RigidBody3D.new()
	body.transform=pose
	body.set_meta("uid",uid)
	body.collision_layer=4
	body.collision_mask=5 if arena.is_host else 0
	body.freeze=not arena.is_host
	body.mass=clampf(size.x*size.y*size.z*12.,1.,90.)
	body.angular_damp=.36
	body.linear_damp=.19
	body.continuous_cd=true
	var art=Node3D.new()
	body.add_child(art)
	var piece={"body":body,"art":art,"material":kind,"size":size,"start":arena.age,
		"target":pose,"rest":0.,"speed":0.,"hit":{}}
	moving[uid]=piece
	if arena.is_host:
		body.contact_monitor=true
		body.max_contacts_reported=6
		body.body_entered.connect(_contact.bind(uid))
	return piece

func _launch(uid,piece,push):
	arena.next_uid=maxi(arena.next_uid,uid+1)
	var body=piece.body
	arena.add_child(body)
	if arena.is_host:
		var roll=Vector3.UP.cross(push).normalized()
		body.linear_velocity=push
		body.angular_velocity=roll*(1.9 if piece.material=="log" else 2.8)
	if arena.show_visuals and not restoring:
		Dust.burst(arena,body.position,"wood" if piece.material=="log" else piece.material,clampf(piece.size.length()*.6,.5,3.))

func _take(p,keys,uid,at):
	var first=keys[0][0]
	var kind={"W":"stone","S":"wood","D":"roof","B":"log","A":"leaf","R":"stone","K":"stone"}[first]
	var bounds=p.parts[keys[0]].form.bounds
	for key in keys:
		if key[0]=="B": bounds=bounds.merge(p.parts[key].form.bounds)
	var offset=bounds.get_center()
	var piece=_piece(uid,p.body.transform.translated_local(offset),kind,bounds.size)
	piece.source=p.body.get_meta("uid")
	# Keep the keys of the original meshes while the piece exists. A late
	# joiner can detach exactly those parts, even after the building is gone.
	piece.elements=keys
	# A tree is drawn with its own lean and size, measured from the foot.
	piece.art.transform=Transform3D(p.art.basis,p.art.basis*offset-offset)
	# The original architectural meshes overlap at joints and eaves. Let a
	# broken section clear its own frame before enabling contact with it.
	if arena.is_host:
		piece.body.add_collision_exception_with(p.body)
		piece.clearing=true
	for key in keys:
		var part=p.parts[key]
		p.parts.erase(key)
		if arena.show_visuals:
			part.visual.reparent(piece.art,false)
			part.visual.position-=offset
		if kind=="log" and key[0]=="A":
			part.collider.disabled=true
			part.collider.queue_free()
			continue
		part.collider.reparent(piece.body,false)
		part.collider.position-=offset
		if kind=="log":
			var trunk=CylinderShape3D.new()
			trunk.radius=clampf(minf(part.form.bounds.size.x,part.form.bounds.size.z)*.46,.11,.44)
			trunk.height=part.form.bounds.size.y
			part.collider.shape=trunk
	var center=piece.body.position
	var direction=center-at
	if first=="W":
		direction=p.body.basis*{"N":Vector3.FORWARD,"S":Vector3.BACK,"E":Vector3.RIGHT,"W":Vector3.LEFT}[keys[0][2]]
	elif first=="D" or first=="S": direction=center-p.at
	direction.y=0
	if direction.length_squared()<.04:
		direction=Vector3.RIGHT.rotated(Vector3.UP,uid*2.4)
	if kind=="log":
		var slope=Vector3(arena.terrain.height_at(center.x-.6,center.z)-arena.terrain.height_at(center.x+.6,center.z),0,
			arena.terrain.height_at(center.x,center.z-.6)-arena.terrain.height_at(center.x,center.z+.6))
		if slope.length()>.12: direction=slope
	var speed=1.5 if kind=="log" else (6.2 if center.distance_to(at)<2.5 else 1.2)
	_launch(uid,piece,direction.normalized()*speed+Vector3.UP*(.4 if kind=="log" else 1.2))

func fracture(id,keys,base,at):
	var p=arena.props[id]
	if arena.show_visuals: arena.Structure.expose(p)
	var tree=[]
	for key in keys:
		if key[0]=="B": tree.append(key)
	for key in keys:
		if key[0]=="B": continue
		if key[0]=="A" and not tree.is_empty(): tree.append(key)
		else:
			_take(p,[key],base,at)
			base+=1
	if not tree.is_empty(): _take(p,tree,base,at)
	if p.parts.is_empty(): arena.erase(id)
	arena.routes_dirty=true

func soil(pieces,base):
	for bounds in pieces:
		var size=bounds.size
		var piece=_piece(base,Transform3D(Basis(),bounds.get_center()),"earth",size)
		var rock=SphereShape3D.new()
		rock.radius=clampf(pow(size.x*size.y*size.z,.3333)*.4,.15,1.)
		var shape=CollisionShape3D.new()
		shape.shape=rock
		piece.body.add_child(shape)
		if arena.show_visuals: Dust.clod(piece.art,size,base)
		_launch(base,piece,Vector3(.28,-.45,0).rotated(Vector3.UP,base*2.4))
		base+=1

func _loosen(uid,center,extent,visual,kind,push,origin):
	var piece=_piece(uid,Transform3D(Basis(),center),kind,extent*2.)
	piece.origin=origin
	if visual:
		visual.reparent(piece.art,false)
		visual.position=Vector3.DOWN*extent.y
	var hit=CollisionShape3D.new()
	hit.shape=BoxShape3D.new()
	hit.shape.size=extent*1.8
	piece.body.add_child(hit)
	_launch(uid,piece,push)

func smash(uid,base,at):
	var p=arena.props[uid]
	var center=p.at+Vector3.UP*p.extent.y
	var kind="stone" if p.kind=="stein" else "wood"
	var push=Vector3(1.,.6,0.).rotated(Vector3.UP,base*2.4)+at.direction_to(center)*1.8
	var origin={"source":uid,"base":base,"kind":p.kind,"at":p.at,"height":p.extent.y*2.,"level":p.get("level",1)}
	if p.tower>=0:
		origin.tower_base=p.base
		origin.branch=p.branch
		# Detach the moving mechanism at its spindle, keeping the enamel base.
		var scale=p.art.scale.x
		if arena.show_visuals: arena.TowerArt.quench(p)
		if p.rotor: p.rotor.scale=p.art.scale
		_loosen(base+1,p.at+Vector3.UP*1.99*scale,Vector3(.88,.9,.88)*scale,p.rotor,kind,push+Vector3.UP*2.,origin)
		_loosen(base,p.at+Vector3.UP*.545*scale,Vector3(1.,.545,1.)*scale,p.art,kind,-push*.45,origin)
	else:
		_loosen(base,center,p.extent,p.art,kind,push,origin)
	arena.erase(uid)

func _contact(other,uid):
	if not moving.has(uid) or not other.has_meta("uid"): return
	var piece=moving[uid]
	var id=other.get_meta("uid")
	if id==piece.get("source",-1) or piece.speed<3.5 or piece.hit.has(id) or not arena.props.has(id): return
	piece.hit[id]=true
	# Physics callbacks run while Jolt is flushing its contact list.
	impacts.append([id,piece.body.position,clampi(int(piece.body.mass*piece.speed*.35),25,135)])

func land(uid,pose,keep):
	var piece=moving[uid]
	moving.erase(uid)
	var body=piece.body
	body.freeze=true
	body.transform=pose
	if arena.show_visuals and not restoring: Dust.burst(arena,pose.origin,"wood" if piece.material=="log" else piece.material,1.)
	if not keep:
		body.collision_layer=0
		body.queue_free()
		return
	body.collision_layer=1
	body.collision_mask=0
	if arena.is_host: body.contact_monitor=false
	var bounds=pose*AABB(-piece.size*.5,piece.size)
	var extent=bounds.size*.5
	arena.props[uid]={"kind":"schutt","body":body,"art":piece.art,"at":pose.origin-Vector3.UP*extent.y,
		"extent":extent,"tower":-1,"hp":piece.get("hp",60),"maxhp":60,"owner":0,"piece":piece}
	arena.routes_dirty=true

func disturb(center,radius):
	# A pile can rest on another piece, a wall or a beam about to disappear.
	for id in arena.props.keys():
		var p=arena.props[id]
		if p.kind=="schutt" and p.body.position.distance_to(center)<radius+p.extent.length():
			arena.announce(["wake",id])

func wake(uid):
	var p=arena.props[uid]
	arena.props.erase(uid)
	arena.routes_dirty=true
	var piece=p.piece
	moving[uid]=piece
	piece.start=arena.age
	piece.hp=p.hp
	piece.rest=0.
	piece.target=p.body.transform
	p.body.collision_layer=4
	if arena.is_host:
		p.body.collision_mask=5
		p.body.contact_monitor=true
		p.body.freeze=false
		p.body.sleeping=false

func _deposit(piece,pos):
	var y=arena.terrain.floor_at(pos.x,pos.y+.2,pos.z)
	if not is_finite(y): return
	var size=piece.size
	var volume=size.x*size.y*size.z
	var radius=pow(volume*3./(2.*PI),1./3.)
	var mound=Vector3(pos.x,y,pos.z)
	if Vector2(pos.x,pos.z).length()<3.+radius: return
	for gate in arena.ENTRY:
		if Vector2(pos.x,pos.z).distance_to(gate)<radius+2.: return
	for p in arena.roster.values():
		if (p.at+Vector3.UP*.65).distance_to(mound)<radius+.55: return
	# A sloped floor can take more than a hemisphere. Limit the diggable
	# deposit to the volume actually lost from the ceiling.
	var amount=arena.terrain.preview_edit(mound,radius,true)
	while amount>volume:
		radius*=.9
		if radius<.25: return
		amount=arena.terrain.preview_edit(mound,radius,true)
	if amount>0: arena.announce(["earth",mound,radius,true])

func tick(dt):
	if not arena.is_host:
		for piece in moving.values():
			piece.body.transform=piece.body.transform.interpolate_with(piece.target,minf(18*dt,1.))
		return
	for hit in impacts:
		if arena.props.has(hit[0]): arena._damage(hit[0],hit[2],hit[1])
	impacts.clear()
	for uid in moving.keys():
		var piece=moving[uid]
		var body=piece.body
		var pos=body.position
		var elapsed=arena.age-piece.start
		if piece.has("clearing") and elapsed>.45:
			piece.erase("clearing")
			if arena.props.has(piece.source):
				body.remove_collision_exception_with(arena.props[piece.source].body)
		piece.speed=body.linear_velocity.length()+body.angular_velocity.length()*piece.size.y*.32
		if piece.speed>3.5 and elapsed>.12:
			var inverse=body.transform.affine_inverse()
			for id in arena.enemies.keys():
				var e=arena.enemies[id]
				if piece.hit.has(-id-1): continue
				var offset=(inverse*(e.at+Vector3.UP*.7)).abs()-piece.size*.5
				if offset.x<.42 and offset.y<.72 and offset.z<.42:
					piece.hit[-id-1]=true
					arena._hit(id,clampf(piece.speed*piece.body.mass,20.,180.),pos)
		piece.rest=piece.rest+dt if piece.speed<.24 else 0.
		var gone=pos.y< -11 or maxf(absf(pos.x),absf(pos.z))>arena.Terrain.HALF_SIZE-1
		var landed=body.sleeping or piece.rest>=.52
		if piece.material=="earth" and elapsed>.45 and body.get_contact_count()>0:
			landed=landed or pos.y-arena.terrain.floor_at(pos.x,pos.y+.2,pos.z)<piece.size.length()*.55
		if not gone and not landed and elapsed<9.: continue
		var keep=not gone and piece.material not in ["earth","leaf"]
		for p in arena.roster.values():
			if (p.at+Vector3.UP*.85).distance_to(pos)<piece.size.length()*.5+.5: keep=false
		arena.announce(["land",uid,body.transform,keep])
		if piece.material=="earth" and not gone: _deposit(piece,pos)
