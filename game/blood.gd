extends RefCounted
## Local only. One fluid column per 25 cm of ground. All depths are in metres.

const SIDE=512
const TILE=32
const STEP=1./15.
const FILM=.006
const NEIGHBORS=[Vector2i.RIGHT,Vector2i.DOWN,Vector2i.LEFT,Vector2i.UP]

var arena
var depth={}
var bed={}
var awake={}
var flux={}
var shoes={}
var tiles={}
var pools=MultiMeshInstance3D.new()
var image=Image.create(SIDE,SIDE,false,Image.FORMAT_RGBAH)
var texture:ImageTexture
var mat=ShaderMaterial.new()
var impacts=PackedVector4Array()
var next_impact=0
var clock=0.
var dirty=false
var elapsed=0.
var rng=RandomNumberGenerator.new()

func _init(world):
	arena=world
	rng.seed=world.seed_value
	texture=ImageTexture.create_from_image(image)
	arena.terrain.set_blood(texture)
	arena.terrain.changed.connect(_reshape)
	var plane=PlaneMesh.new()
	plane.size=Vector2.ONE*(TILE*.25)
	plane.subdivide_width=TILE*2-1
	plane.subdivide_depth=TILE*2-1
	impacts.resize(8)
	mat.shader=preload("res://blood.gdshader")
	mat.set_shader_parameter("liquid",texture)
	plane.material=mat
	var mm=MultiMesh.new()
	mm.transform_format=MultiMesh.TRANSFORM_3D
	mm.use_custom_data=true
	mm.mesh=plane
	mm.instance_count=(SIDE/TILE)*(SIDE/TILE)
	mm.visible_instance_count=0
	pools.multimesh=mm
	pools.custom_aabb=AABB(Vector3(-64,-11,-64),Vector3(128,52,128))
	pools.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	arena.add_child(pools)

func dispose():
	arena.terrain.changed.disconnect(_reshape)
	arena.terrain.set_blood(null)
	pools.hide()
	pools.queue_free()

func _cell(at:Vector3):
	return Vector2i(floori(at.x*4)+256,floori(at.z*4)+256)

func _floor(p:Vector2i,near_y:float)->float:
	if bed.has(p): return bed[p]
	if p.x<0 or p.x>=SIDE or p.y<0 or p.y>=SIDE: return INF
	var x=p.x*.25-63.875
	var z=p.y*.25-63.875
	var h=arena.terrain.floor_at(x,near_y+.7,z)
	if h< -10.: return INF
	if h<arena.Water.LEVEL and arena.terrain.voxels.in_water(x,z): h=arena.Water.LEVEL
	bed[p]=h
	return h

func _set_depth(p:Vector2i,d:float):
	depth[p]=d
	var flowing=d>FILM+.0001
	if not flowing: flux.erase(p)
	var f:Vector4=flux.get(p,Vector4.ZERO)
	var velocity=Vector2(f.x-f.z,f.y-f.w)*(.25/STEP)/maxf(.04,d)
	# Depth-weighted surface elevation keeps a level pool flat across steep banks.
	image.set_pixelv(p,Color(d,(bed[p]+d)*d,velocity.x,velocity.y))
	dirty=true
	if not flowing: return
	awake[p]=true
	var tile=p/TILE
	if tiles.has(tile): return
	var center=(Vector2(tile)+Vector2(.5,.5))*(TILE*.25)-Vector2(64,64)
	var mm=pools.multimesh
	mm.set_instance_transform(tiles.size(),Transform3D(Basis(),Vector3(center.x,0,center.y)))
	mm.set_instance_custom_data(tiles.size(),Color(center.x/128.+.5,center.y/128.+.5,0))
	tiles[tile]=true
	mm.visible_instance_count=tiles.size()

func _ripple(x:float,z:float,strength:float):
	impacts[next_impact]=Vector4(x,z,clock,strength)
	next_impact=(next_impact+1)%impacts.size()
	mat.set_shader_parameter("impacts",impacts)

func smear(at:Vector3):
	var p=_cell(at)
	if depth.get(p,0.)<FILM and absf(_floor(p,at.y)-at.y)<.6:
		_set_depth(p,FILM)

func spill(at:Vector3,amount:float):
	_ripple(at.x,at.z,sqrt(amount))
	var center=_cell(at)
	var radius=3.4*pow(amount,.31)
	var weight={}
	var total=0.
	for x in range(-ceili(radius),ceili(radius)+1):
		for z in range(-ceili(radius),ceili(radius)+1):
			var p=center+Vector2i(x,z)
			var w=(1.-Vector2(x,z).length()/radius)*rng.randf_range(.62,1.35)
			if w<=0. or not is_finite(_floor(p,at.y)): continue
			weight[p]=w
			total+=w
	for i in ceili(13*sqrt(amount)):
		var p=center+Vector2i(Vector2.RIGHT.rotated(rng.randf()*TAU)*rng.randf_range(radius,2.4*radius))
		if weight.has(p) or not is_finite(_floor(p,at.y)): continue
		weight[p]=.018
		total+=.018
	for p in weight:
		_set_depth(p,depth.get(p,0.)+amount*3.6*weight[p]/total)

func _flow(p:Vector2i,changes:Dictionary):
	var d:float=depth[p]
	if d<=FILM+.0001: return
	var level:float=bed[p]+d
	# Outflow through the four edges carries momentum. Thin films lose speed faster.
	var f:Vector4=flux.get(p,Vector4.ZERO)
	f*=lerpf(.28,.78,smoothstep(FILM,.086,d))
	var total=0.
	var drag=.0004+.000028*(hash(p)%11)
	for i in 4:
		var q=p+NEIGHBORS[i]
		var drop:float=level-_floor(q,bed[p])-depth.get(q,0.)
		f[i]+=.145*drop
		if f[i]<drag: f[i]=0.
		total+=f[i]
	if total==0.:
		if flux.erase(p):
			image.set_pixelv(p,Color(d,(bed[p]+d)*d,0,0))
			dirty=true
		return
	f*=minf(1.,(d-FILM)*.93/total)
	flux[p]=f
	for i in 4:
		if f[i]<=0.: continue
		var q=p+NEIGHBORS[i]
		changes[q]=changes.get(q,0.)+f[i]
		changes[p]=changes.get(p,0.)-f[i]

func _reshape(center:Vector3,radius:float):
	var origin=_cell(center)
	var r=ceili((radius+.5)*4)
	for x in range(maxi(0,origin.x-r),mini(SIDE,origin.x+r+1)):
		for z in range(maxi(0,origin.y-r),mini(SIDE,origin.y+r+1)):
			var p=Vector2i(x,z)
			var old=bed.get(p)
			if not bed.erase(p) or not depth.has(p): continue
			_floor(p,maxf(old,center.y+radius))
			_set_depth(p,depth[p])

func _step(id:int,at:Vector3,walking:Dictionary):
	var shoe=shoes.get(id,{"at":at,"side":.14,"carry":0.})
	walking[id]=shoe
	var move=Vector2(at.x-shoe.at.x,at.z-shoe.at.z)
	if move.length()<.4: return
	shoe.at=at
	if move.length()>1.8:
		shoe.carry=0.
		return
	var dir=move.normalized()
	shoe.side*=-1.
	var foot=Vector2(at.x,at.z)+dir.orthogonal()*shoe.side
	var p=_cell(Vector3(foot.x,at.y,foot.y))
	if shoe.carry==0. and not depth.has(p): return
	if absf(_floor(p,at.y)-at.y)>.37: return
	var d=depth.get(p,0.)
	if d>.017: _ripple(foot.x,foot.y,.48)
	var picked=minf(.046,d*.71)
	var imprint=shoe.carry*.31
	shoe.carry+=picked-imprint
	_set_depth(p,d-picked+imprint)
	var toe=p+Vector2i(dir.round())
	if imprint>0. and absf(_floor(toe,at.y)-at.y)<.45:
		_set_depth(p,depth[p]-imprint*.36)
		_set_depth(toe,depth.get(toe,0.)+imprint*.36)
	if shoe.carry<.0005:
		_set_depth(p,depth[p]+shoe.carry)
		shoe.carry=0.

func tick(dt:float):
	if depth.is_empty(): return
	clock+=dt
	mat.set_shader_parameter("clock",clock)
	elapsed+=dt
	if elapsed<STEP: return
	elapsed=fmod(elapsed,STEP)
	var walking={}
	for player in arena.roster.values():
		if player.down<=0: _step(player.body.get_instance_id(),player.body.position,walking)
	for enemy in arena.enemies.values():
		if enemy.kind!=2: _step(enemy.node.get_instance_id(),enemy.at,walking)
	shoes=walking
	# Bound the work per update. Equilibrated cells stay in the texture and sleep.
	var work=[]
	for p in awake:
		work.append(p)
		if work.size()==384: break
	# All edges read the same snapshot before any transfers are applied.
	var changes={}
	for p in work:
		awake.erase(p)
		_flow(p,changes)
	for p in changes:
		_set_depth(p,depth.get(p,0.)+changes[p])
		if changes[p]<-.001:
			for offset in NEIGHBORS:
				var q=p+offset
				if depth.get(q,0.)>FILM: awake[q]=true
	if dirty:
		texture.update(image)
		dirty=false
