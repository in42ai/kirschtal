extends RefCounted

const APPLE=8
const EGG=9
const EYE=Vector3.UP*1.56
const RANGE=70.
const RADIUS=.44
const BRUSH=.86
var arena
var eggs={}
var serial=0

func _init(world):
	arena=world

# The map cursor and the host both pick the nearest target before solid scenery.
func target(origin:Vector3,ray:Vector3,limit:float):
	var best=null
	var wild=arena.wildlife
	for group in [arena.enemies,arena.birds.positions,wild.positions,wild.heads]:
		var bird=is_same(group,arena.birds.positions)
		var head=is_same(group,wild.heads)
		var animal=head or is_same(group,wild.positions)
		for id in group:
			var center:Vector3
			var r=.67
			if animal:
				var stats=wild.SPECIES[wild.kinds[id]]
				center=group[id]
				r=stats.head.w if head else stats.body.w
			elif bird:
				center=group[id]
			else:
				var boss=arena.big_enemy(group[id].kind)
				center=group[id].at+Vector3.UP*(1.55 if boss else .94)
				r=1.6 if boss else .94
			var offset=center-origin
			var along=offset.dot(ray)
			if along<=0 or along>limit+r: continue
			var span=r*r-(offset-ray*along).length_squared()
			if span<0: continue
			var distance=maxf(.01,along-sqrt(span))
			if distance>=limit: continue
			limit=distance
			best={"id":id,"bird":bird,"animal":animal,"center":center,"at":origin+ray*limit}
	return best

func fire(id,p):
	p.shooting=arena.age<p.until
	var ray=p.trigger if p.trigger!=Vector3.ZERO else p.tap
	p.tap=Vector3.ZERO
	if p.down>0 or ray==Vector3.ZERO: return
	if p.slot==EGG and arena.age>=p.next_egg:
		var dir=Vector3(ray.x,0,ray.z).normalized()
		if dir==Vector3.ZERO: return
		p.next_egg=arena.age+.65
		p.until=arena.age+.16
		p.shooting=true
		serial+=1
		arena.announce(["egg",serial,p.at+Vector3.UP*.62,dir])
		# The host keeps the player's slot even if an AI takes over in flight.
		eggs[serial].shooter=p
		arena.wildlife.scare(p.at,p.at)
	elif p.slot==APPLE and arena.age+.00001>=p.next_seed:
		p.next_seed=arena.age+1./15.
		p.until=arena.age+.11
		p.shooting=true
		_seed(id,p,ray)

func _seed(id,p,ray):
	var origin=p.at+EYE
	var end=origin+ray*RANGE
	var query=PhysicsRayQueryParameters3D.create(arena.to_global(origin),arena.to_global(end),1)
	var hit=arena.get_world_3d().direct_space_state.intersect_ray(query)
	if hit: end=arena.to_local(hit.position)
	var picked=target(origin,ray,origin.distance_to(end))
	p.impact=picked!=null and not p.fill
	if picked:
		end=picked.at
		if not p.fill:
			if picked.animal: arena.wildlife.hit(picked.id,p)
			elif picked.bird: arena.announce(["pop",picked.id,picked.center])
			else: arena._hit(picked.id,9+4*p.perks[0],origin)
	elif hit:
		var uid=hit.collider.get_meta("uid",-1)
		if uid in arena.props:
			if not p.fill and arena.props[uid].tower<0: arena._damage(uid,10,end)
		elif hit.collider.get_parent()==arena.terrain and arena.age>=p.next_edit:
			p.next_edit=arena.age+.25
			_sculpt(id,p,end)
	if not p.fill: arena.wildlife.scare(origin,end)
	p.trace=end
	p.pulse=(p.pulse+1)%256
	spray(p)

func _sculpt(id,p,at):
	var reason=arena.can_build(id,2 if p.fill else 1,at,BRUSH)
	if reason:
		if p.fill and arena.age>=p.next_hint:
			arena.notice.emit(id,reason)
			p.next_hint=arena.age+1.
		return
	arena.sculpt(p,at,BRUSH,p.fill)

func spray(p):
	if not arena.show_visuals: return
	if p.body==arena.roster[arena.multiplayer.get_unique_id()].body: arena.sound.emit("kern")
	var dir=(p.at+EYE).direction_to(p.trace)
	if dir==Vector3.ZERO: return
	var axes=Basis.looking_at(dir,Vector3.UP if absf(dir.y)<.999 else Vector3.RIGHT)
	var start=p.at+EYE+axes*Vector3(.36,-.245,-.82)
	var pip=arena.ball(arena,start,.058,arena.MINT if p.fill else arena.HONEY)
	pip.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	pip.basis=axes.scaled_local(Vector3(1.,.86,2.1))
	pip.material_override.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	var tail=arena.ball(pip,Vector3(0,0,.16),.037,Color(pip.material_override.albedo_color,.6))
	tail.material_override.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	tail.scale.z=7.
	tail.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var t=pip.create_tween()
	t.tween_property(pip,"position",p.trace,clampf(start.distance_to(p.trace)/72.,.075,.24))
	t.tween_property(pip,"scale",Vector3.ONE*2.7,.04)
	t.parallel().tween_property(tail,"scale",Vector3.ZERO,.04)
	t.tween_callback(pip.queue_free)

func spawn(id,at,dir):
	var body=CharacterBody3D.new()
	body.collision_layer=0
	body.collision_mask=1
	if arena.is_host:
		var shape=CollisionShape3D.new()
		shape.shape=SphereShape3D.new()
		shape.shape.radius=RADIUS
		body.add_child(shape)
	body.position=at
	body.velocity=dir*21.
	arena.add_child(body)
	var art=null
	if arena.show_visuals:
		art=arena.model("bowlingei")
		art.scale=Vector3.ONE*(RADIUS*2.)
		body.add_child(art)
		arena.sound.emit("plopp")
	eggs[id]={"body":body,"art":art,"target":at,"fuse":2.8}

func tick(dt):
	for id in eggs.keys():
		var egg=eggs[id]
		var body=egg.body
		var prev=body.position
		if arena.is_host:
			body.velocity.y-=26.*dt
			var motion=body.velocity*dt
			for i in 3:
				var contact=body.move_and_collide(motion)
				if not contact: break
				var normal=contact.get_normal()
				if normal.y<.53:
					body.velocity=body.velocity.bounce(normal)*.76
					break
				body.velocity=body.velocity.slide(normal)
				motion=contact.get_remainder().slide(normal)
				if motion.length_squared()<.000001: break
			egg.fuse-=dt
			if egg.fuse<=0 or _contact(prev,body.position) or maxf(absf(body.position.x),absf(body.position.z))>arena.Terrain.HALF_SIZE-2:
				_explode(id,body.position)
				continue
		else:
			body.position=prev.lerp(egg.target,minf(21.*dt,1.))
		if egg.art:
			var roll=Vector3.UP.cross(body.position-prev)
			if roll.length_squared()>.000001: egg.art.rotate(roll.normalized(),roll.length()/RADIUS)

func _contact(start,end):
	for e in arena.enemies.values():
		var center=e.at+Vector3.UP*.77
		var closest=Geometry3D.get_closest_point_to_segment(center,start,end)
		if center.distance_squared_to(closest)<1.32: return true
	var wild=arena.wildlife
	for id in wild.positions:
		var center=wild.positions[id]
		var closest=Geometry3D.get_closest_point_to_segment(center,start,end)
		if center.distance_to(closest)<RADIUS+wild.SPECIES[wild.kinds[id]].body.w: return true
	return false

func _explode(id,at):
	var shooter=eggs[id].get("shooter")
	arena.announce(["splat",id,at])
	# Trace the resulting droplets against the freshly excavated surface.
	arena._crater(at,1.22)
	for uid in arena.enemies.keys():
		var d=at.distance_to(arena.enemies[uid].at+Vector3.UP*.77)
		if d<4.2:
			arena.launch(uid,at,11.-d)
			arena._hit(uid,roundi(130.-d*23.),at)
	var wild=arena.wildlife
	for uid in wild.positions.keys():
		if at.distance_to(wild.positions[uid])<4.2: wild.hit(uid,shooter)
	wild.scare(at,at,15.)

func splat(id,at):
	eggs[id].body.queue_free()
	eggs.erase(id)
	if arena.show_visuals: arena.birds.burst.egg(arena,at)
