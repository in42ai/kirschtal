extends RefCounted
## Local only. One fluid column per 25 cm of ground. All depths are in metres.

const Terrain=preload("res://terrain/terrain.gd")
const SIDE=Terrain.SIZE*4
const TILE=8
const SUBSTEPS=4
const Drops=preload("res://blood_drops.gd")
const STEP=Drops.STEP
const FILM=.0015
const SOAK_DELAY=8.
const SOAK_BATCHES=5
const DEPTH_PER_UNIT=3.6 # .225 m³ in one 25 cm square cell
const NEIGHBORS=[Vector2i.RIGHT,Vector2i.DOWN,Vector2i.LEFT,Vector2i.UP]

var arena
var depth={}
var bed={}
var awake={}
var flux={}
var soaking:Array[Dictionary]=[]
var batch=0
var shoes={}
var tiles={}
var tiles_changed=false
var pools=MultiMeshInstance3D.new()
var image=Image.create(SIDE,SIDE,false,Image.FORMAT_RGH)
var texture:ImageTexture
var previous:ImageTexture
var blend=1.
var mat=ShaderMaterial.new()
var impacts=PackedVector4Array()
var next_impact=0
var clock=0.
var dirty=false
var elapsed=0.
var drops
var soak_clock=0.

func _init(world):
	arena=world
	drops=Drops.new(world)
	for i in SOAK_BATCHES: soaking.append({})
	texture=ImageTexture.create_from_image(image)
	previous=ImageTexture.create_from_image(image)
	arena.terrain.set_blood(texture)
	arena.terrain.changed.connect(_reshape)
	var plane=PlaneMesh.new()
	plane.size=Vector2.ONE*(TILE*.25)
	plane.subdivide_width=TILE*SUBSTEPS-1
	plane.subdivide_depth=TILE*SUBSTEPS-1
	impacts.resize(8)
	mat.shader=preload("res://blood.gdshader")
	mat.set_shader_parameter("map_size",Terrain.SIZE)
	mat.set_shader_parameter("liquid",texture)
	mat.set_shader_parameter("previous",previous)
	plane.material=mat
	var mm=MultiMesh.new()
	mm.transform_format=MultiMesh.TRANSFORM_3D
	mm.use_custom_data=true
	mm.mesh=plane
	mm.instance_count=(SIDE/TILE)*(SIDE/TILE)
	mm.visible_instance_count=0
	pools.multimesh=mm
	pools.custom_aabb=AABB(Vector3(-Terrain.HALF_SIZE,-11,-Terrain.HALF_SIZE),Vector3(Terrain.SIZE,52,Terrain.SIZE))
	pools.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	arena.add_child(pools)

func dispose():
	drops.clear()
	arena.terrain.changed.disconnect(_reshape)
	arena.terrain.set_blood(null)
	pools.hide()
	pools.queue_free()

func _cell(at:Vector3):
	return Vector2i(floori(at.x*4)+SIDE/2,floori(at.z*4)+SIDE/2)

func _floor(p:Vector2i,near_y:float)->float:
	if bed.has(p): return bed[p]
	if p.x<0 or p.x>=SIDE or p.y<0 or p.y>=SIDE: return INF
	var x=p.x*.25+.125-Terrain.HALF_SIZE
	var z=p.y*.25+.125-Terrain.HALF_SIZE
	var h=arena.terrain.floor_at(x,near_y+.7,z)
	if h==-INF: return INF
	if h<arena.Water.LEVEL and arena.terrain.voxels.in_water(x,z): h=arena.Water.LEVEL
	bed[p]=h
	image.set_pixelv(p,Color(0,h,0))
	return h

# Only render the two-metre tiles with a liquid surface. Include both sides
# when the curved front straddles a tile seam.
func _cover(p:Vector2i,delta:int):
	var start=(p-Vector2i.ONE*2).max(Vector2i.ZERO)/TILE
	var end=(p+Vector2i.ONE*2).min(Vector2i.ONE*(SIDE-1))/TILE
	for z in range(start.y,end.y+1):
		for x in range(start.x,end.x+1):
			var key=Vector2i(x,z)
			var n=tiles.get(key,0)+delta
			if n==0:
				tiles.erase(key)
				tiles_changed=true
			else:
				tiles[key]=n
				if n==1 and delta>0: tiles_changed=true

func _update_tiles():
	var mm=pools.multimesh
	var i=0
	for tile in tiles:
		var center=(Vector2(tile)+Vector2(.5,.5))*(TILE*.25)-Vector2.ONE*Terrain.HALF_SIZE
		mm.set_instance_transform(i,Transform3D(Basis(),Vector3(center.x,0,center.y)))
		mm.set_instance_custom_data(i,Color(center.x/Terrain.SIZE+.5,center.y/Terrain.SIZE+.5,0))
		i+=1
	mm.visible_instance_count=i
	tiles_changed=false

func _set_depth(p:Vector2i,d:float,wake=true):
	var old=depth.get(p,0.)>FILM+.0001
	var flowing=d>FILM+.0001
	if d>0.:
		if not depth.has(p): soaking[hash(p)%SOAK_BATCHES][p]=soak_clock+SOAK_DELAY
		depth[p]=d
	else:
		depth.erase(p)
		soaking[hash(p)%SOAK_BATCHES].erase(p)
	if old!=flowing:
		_cover(p,1 if flowing else -1)
		# Bilinear interpolation needs actual bed heights on the dry side too.
		if flowing:
			for z in range(-2,3):
				for x in range(-2,3):
					_floor(p+Vector2i(x,z),bed[p])
	if not flowing:
		awake.erase(p)
		flux.erase(p)
	elif wake: awake[p]=true
	image.set_pixelv(p,Color(d,bed[p],0))
	dirty=true

# Visit sleeping pools and footprints too. Stagger the work over several
# flow steps and keep the original wetting time when liquid moves around.
func _soak():
	var cells=soaking[batch]
	batch=(batch+1)%SOAK_BATCHES
	for p in cells.keys():
		var seconds:float=soak_clock-cells[p]
		if seconds<=0.: continue
		cells[p]=soak_clock
		# Proportional loss lowers deep pools gradually. The extra film term
		# takes the last thin stain all the way to zero.
		var d=(depth[p]+FILM)*exp(-seconds/8.)-FILM
		_set_depth(p,maxf(0.,d),false)

func _ripple(x:float,z:float,strength:float):
	impacts[next_impact]=Vector4(x,z,clock,strength)
	next_impact=(next_impact+1)%impacts.size()
	mat.set_shader_parameter("impacts",impacts)

func smear(at:Vector3):
	var p=_cell(at)
	if depth.get(p,0.)<FILM and absf(_floor(p,at.y)-at.y)<.6:
		_set_depth(p,FILM)

# The landing points already describe the splash. Add each batch to its
# exact cell without drawing a second burst or starting another impact wave.
func melt(at:Vector3,volume:float):
	var p=_cell(at)
	if volume>0. and is_finite(_floor(p,at.y)):
		_set_depth(p,depth.get(p,0.)+volume*DEPTH_PER_UNIT)

func _flow(p:Vector2i,changes:Dictionary):
	var d:float=depth[p]
	if d<=FILM+.0001: return
	var level:float=bed[p]+d
	# Outflow through the four edges carries momentum. Thin films lose speed faster.
	var f:Vector4=flux.get(p,Vector4.ZERO)
	f*=lerpf(.19,.8,smoothstep(FILM,.10,d))
	var total=0.
	for i in 4:
		var q=p+NEIGHBORS[i]
		var neighbor:float=depth.get(q,0.)
		var floor_y:float=_floor(q,bed[p])
		var drop:float=level-floor_y-neighbor
		# Surface tension holds a rounded front on dry grass. A steeper
		# gradient or another splash overcomes it and feeds the same stream.
		if neighbor<=FILM+.0001: drop-=.047+.002*(hash(q)%11)
		# On a bank the existing wet channels offer less resistance than
		# starting new ones. This focuses the current instead of fanning out.
		var dry=1.-smoothstep(FILM,.023,neighbor)
		var slope=smoothstep(.04,.13,bed[p]-floor_y)
		f[i]+=.14*drop*(1.-.94*dry*slope)
		if f[i]<.00055: f[i]=0.
		total+=f[i]
	if total==0.:
		flux.erase(p)
		return
	# The fastest part of a downhill pulse moves ahead of a viscous tail.
	f*=minf(1.,(d-FILM)*lerpf(.22,.79,smoothstep(.002,.053,d))/total)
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
			if not bed.erase(p): continue
			_floor(p,maxf(old,center.y+radius))
			if depth.has(p): _set_depth(p,depth[p])

func _step(id:int,at:Vector3,walking:Dictionary):
	var shoe=shoes.get(id,{"at":at,"side":.14,"carry":0.,"dry_at":0.})
	walking[id]=shoe
	if soak_clock>=shoe.dry_at: shoe.carry=0.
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
	if picked>0.: shoe.dry_at=soak_clock+SOAK_DELAY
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
	drops.tick(dt,self)
	if depth.is_empty(): return
	clock+=dt
	soak_clock+=dt*(1.+2.5*arena.weather.rain)
	mat.set_shader_parameter("clock",clock)
	blend=minf(1.,blend+dt/STEP)
	mat.set_shader_parameter("blend_level",blend)
	elapsed+=dt
	if elapsed<STEP: return
	elapsed=fmod(elapsed,STEP)
	var walking={}
	for player in arena.roster.values():
		if player.down<=0: _step(player.body.get_instance_id(),player.body.position,walking)
	for enemy in arena.enemies.values():
		if not arena.airborne(enemy.kind): _step(enemy.node.get_instance_id(),enemy.at,walking)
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
	_soak()
	if depth.is_empty():
		shoes.clear()
		bed.clear()
	if dirty:
		if tiles_changed: _update_tiles()
		var old=texture
		texture=previous
		previous=old
		texture.update(image)
		arena.terrain.set_blood(texture)
		mat.set_shader_parameter("liquid",texture)
		mat.set_shader_parameter("previous",previous)
		blend=0.
		mat.set_shader_parameter("blend_level",blend)
		dirty=false
