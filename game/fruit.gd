extends RefCounted

# Worn weapon ID, as stored in the fitting room. Zero is everyone's starting gun.
const MINIGUN=5
const MELON=6
const LEMON=7
const BERRY=8
const GUNS={
	0:{"rate":15.,"power":9,"color":Color("ff9938")},
	MINIGUN:{"rate":20.,"power":8,"color":Color("caff45")},
	MELON:{"rate":2.,"power":14,"color":Color("ff4659")},
	LEMON:{"rate":3.,"power":35,"color":Color("fff053")},
	BERRY:{"rate":10.,"power":12,"color":Color("ff569e")},
}
const EGG_COOLDOWN=2.
const EGG_RANGE=32.
const GRAVITY=26.
const EYE=Vector3.UP*1.56
const RANGE=70.
const RADIUS=.36
const BRUSH=.86
var arena
var eggs={}
var serial=0

func _init(world):
	arena=world

# The map cursor and the host both pick the nearest target before solid scenery.
func target(origin:Vector3,ray:Vector3,limit:float,pierced:Array=[]):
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
				if id in pierced: continue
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
	if p.slot!=0 or p.down>0 or ray==Vector3.ZERO: return
	if p.alt:
		if arena.age+.00001<p.next_egg: return
		p.next_egg=arena.age+EGG_COOLDOWN
		p.until=arena.age+.16
		p.impact=false
		_throw(id,p,ray)
	else:
		if arena.age+.00001<p.next_seed: return
		p.next_seed=arena.age+1./GUNS[p.worn.z].rate
		p.until=arena.age+.11
		_seed(id,p,ray)
	p.shooting=true

func _solid(origin:Vector3,end:Vector3):
	var query=PhysicsRayQueryParameters3D.create(arena.to_global(origin),arena.to_global(end),1)
	return arena.get_world_3d().direct_space_state.intersect_ray(query)

func _throw(id,p,ray):
	# A map click specifies the landing point, so a low wall can be lobbed over.
	# In first person aim at the surface or actor under the crosshair.
	var origin=p.at+EYE
	var distance=minf(p.aim_distance,EGG_RANGE)
	if distance==0.:
		var hit=_solid(origin,origin+ray*EGG_RANGE)
		var limit=origin.distance_to(arena.to_local(hit.position)) if hit else EGG_RANGE
		var picked=target(origin,ray,limit)
		if picked: distance=origin.distance_to(picked.center)
		elif hit: distance=limit
		else: distance=20.
	var time=.62+distance*.029
	# Aim the bottom of the egg at the cursor. Integrate with the same gravity in tick.
	var velocity=(ray*distance+Vector3.UP*RADIUS)/time+Vector3.UP*(.5*GRAVITY*time)
	serial+=1
	arena.announce(["egg",serial,origin,velocity,id])
	# Keep the shooter's roster entry even when a bot takes over in flight.
	eggs[serial].shooter=p
	arena.wildlife.scare(p.at,p.at)

func _spread(ray:Vector3,pulse:int):
	# A central seed and six on a rotating ring. Gameplay and remote visuals
	# derive the same pattern without advancing the map's random stream.
	var axes=Basis.looking_at(ray,Vector3.UP if absf(ray.y)<.999 else Vector3.RIGHT)
	var rays=[ray]
	for i in 6:
		var angle=i*TAU/6.+pulse*.39
		rays.append((ray+axes*Vector3(.153*cos(angle),.12*sin(angle),0.)).normalized())
	return rays

func _seed(id,p,ray):
	p.impact=false
	p.pulse=(p.pulse+1)%256
	var rays=_spread(ray,p.pulse) if p.worn.z==MELON else [ray]
	var traces=[]
	for direction in rays:
		traces.append(_pellet(id,p,direction))
	p.trace=traces[0]
	arena.wildlife.scare(p.at+EYE,p.trace)
	spray(p,traces)

func _pellet(id,p,ray):
	var origin=p.at+EYE
	var end=origin+ray*RANGE
	var hit=_solid(origin,end)
	if hit: end=arena.to_local(hit.position)
	var limit=origin.distance_to(end)
	var power=GUNS[p.worn.z].power+4*p.perks[0]
	var pierced=[]
	var impact=false
	for i in (3 if p.worn.z==LEMON else 1):
		var picked=target(origin,ray,limit,pierced)
		if not picked: break
		impact=true
		end=picked.at
		if picked.animal:
			arena.wildlife.hit(picked.id,p)
			break
		if picked.bird:
			arena.announce(["pop",picked.id,picked.center])
			break
		pierced.append(picked.id)
	for uid in pierced:
		var e=arena.enemies[uid]
		if p.worn.z==BERRY: e.slow=maxf(e.slow,1.3)
		arena._hit(uid,power,origin,-1,p)
	if impact: p.impact=true
	elif hit:
		var uid=hit.collider.get_meta("uid",-1)
		if uid in arena.props:
			if arena.props[uid].tower<0: arena._damage(uid,10,end)
		elif hit.collider.get_parent()==arena.terrain and arena.age>=p.next_edit:
			p.next_edit=arena.age+.25
			if not arena.can_build(id,1,end,BRUSH): arena.sculpt(p,end,BRUSH,false)
	return end

func spray(p,traces=[]):
	if not arena.show_visuals: return
	if p.body==arena.roster[arena.multiplayer.get_unique_id()].body: arena.sound.emit("kern")
	var start=arena.Avatar.fire(p,false)
	if traces.is_empty():
		var origin=p.at+EYE
		var delta=p.trace-origin
		if p.worn.z==MELON and delta.length_squared()>.0001:
			traces=[]
			for ray in _spread(delta.normalized(),p.pulse):
				traces.append(origin+ray*delta.length())
		else: traces=[p.trace]
	for end in traces: _tracer(start,end,p.worn.z)

func _tracer(start,end,gun):
	var dir=start.direction_to(end)
	if dir==Vector3.ZERO: return
	var axes=Basis.looking_at(dir,Vector3.UP if absf(dir.y)<.999 else Vector3.RIGHT)
	# Grow the shot out of the muzzle. Even a point-blank tracer must end
	# in front of the gun and the first-person camera.
	var distance=start.distance_to(end)
	var size=Vector3(1.,.86,2.7 if gun==LEMON else 1.5)
	var pip=arena.ball(arena,start,.065 if gun==BERRY else .046,GUNS[gun].color)
	pip.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	pip.basis=axes.scaled_local(size*.05)
	pip.material_override.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	var length=minf(.113,.2*distance/size.z)
	var tail=arena.ball(pip,Vector3.BACK*length,.021,Color(pip.material_override.albedo_color,.52))
	tail.scale.z=length/.021
	tail.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var t=pip.create_tween()
	t.tween_property(pip,"position",end,clampf(distance/72.,.075,.24))
	t.parallel().tween_property(pip,"scale",size,.06)
	t.tween_property(pip,"scale",Vector3.ONE*2.7,.04)
	t.parallel().tween_property(tail,"scale",Vector3.ZERO,.04)
	t.tween_callback(pip.queue_free)

func spawn(id,at,velocity,shooter=null):
	var body=CharacterBody3D.new()
	body.collision_layer=0
	body.collision_mask=1
	if arena.is_host:
		var shape=CollisionShape3D.new()
		shape.shape=SphereShape3D.new()
		shape.shape.radius=RADIUS
		body.add_child(shape)
	body.position=at
	body.velocity=velocity
	arena.add_child(body)
	var art=null
	if arena.show_visuals:
		art=arena.model("bowlingei")
		art.scale=Vector3.ONE*(RADIUS*2.)
		body.add_child(art)
		if shooter!=null:
			var start=arena.Avatar.fire(arena.roster[shooter],true)
			art.position=start-at
			art.scale*=.055
			var t=art.create_tween().set_parallel()
			t.tween_property(art,"position",Vector3.ZERO,.12)
			t.tween_property(art,"scale",Vector3.ONE*(RADIUS*2.),.21).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
		arena.sound.emit("plopp")
	eggs[id]={"body":body,"art":art,"target":at,"fuse":3.4}

func tick(dt):
	for id in eggs.keys():
		var egg=eggs[id]
		var body=egg.body
		var prev=body.position
		if arena.is_host:
			var motion=body.velocity*dt-Vector3.UP*(.5*GRAVITY*dt*dt)
			body.velocity.y-=GRAVITY*dt
			var contact=body.move_and_collide(motion)
			egg.fuse-=dt
			if contact or _contact(prev,body.position) or egg.fuse<=0 or maxf(absf(body.position.x),absf(body.position.z))>arena.Terrain.HALF_SIZE-2:
				_explode(id,body.position)
				continue
		else:
			body.position=prev.lerp(egg.target,minf(21.*dt,1.))
		if egg.art: egg.art.rotate_x(dt*5.2)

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
			arena._hit(uid,roundi(130.-d*23.),at,-1,shooter)
	var wild=arena.wildlife
	for uid in wild.positions.keys():
		if at.distance_to(wild.positions[uid])<4.2: wild.hit(uid,shooter)
	wild.scare(at,at,15.)

func splat(id,at):
	eggs[id].body.queue_free()
	eggs.erase(id)
	if arena.show_visuals: arena.birds.burst.egg(arena,at)
