extends Node3D

const Structure = preload("res://structure.gd")
const Water = preload("res://water.gd")
const Flora = preload("res://flora.gd")
const Terrain = preload("res://terrain/terrain.gd")
const Map = preload("res://map.gd")
const Bridge = preload("res://bridge.gd")
const ENTRY = Map.ENTRY
const EXTENTS = {
	"backstube":Vector3(3.35,3,2.85),"haus":Vector3(3.35,3,2.85),"scheune":Vector3(3.9,3,2.9),"glockenturm":Vector3(2,5,2),
	"aussicht":Vector3(2,4,2),"kirsche":Vector3(.4,2,.4),"tanne":Vector3(.45,3,.45),
	"hausblau":Vector3(3.35,3,2.85),"hausrosa":Vector3(3.35,3,2.85),"markt":Vector3(1.95,1.35,1.05),
	"weide":Vector3(.51,2.5,.51),"birke":Vector3(.34,3,.34),"muhlhaus":Vector3(2.85,3,3.35),
	"bruecke":Vector3(Bridge.REACH,.5,2.15), "stein":Vector3(1,.75,1),
	"pilze":Vector3(.37,.26,.34),"kuerbis":Vector3(.47,.35,.47),"zaun":Vector3(1.38,.55,.13),
	"pulverfass":Vector3(.445,.55,.445),"vogelhaus":Vector3(.26,1.06,.22)
}
const ROCKS=["stein","steinplatte","steinmann"]
const GARDEN_HP={"pilze":8,"kuerbis":18,"zaun":40,"pulverfass":18,"vogelhaus":24}
# How far from a road its distance is still known.
const VERGE = 8.
const WOODS = 250
const TOOLS = ["Kirschpistole","Schaufel","Erdwall","Kernmühle","Geleekocher","Schneebesen","Brausekessel","Kernkegeln"]
const Towers=preload("res://towers.gd")
const TOWERS=Towers.MODELS
const TOWER_ACTIONS = [3,4,5,6]
const COST = Towers.PRICE
const REACH = Towers.REACH
const CHERRY = Color("bc2746")
const CREAM = Color("fff3d3")
const MINT = Color("97dc93")
const HONEY = Color("ffca60")
const SKY = Color("71cde0")

var terrain = Terrain.new()
var routes = Routes.new()
var props = {}
var blocks = []
var boxes = PackedVector3Array()
var bridge_id = -1
var bridge_sections = (1<<(2*Bridge.REACH-1))-1
var next_uid = 1
var routes_dirty = true
var last_rebuild = -1000
var dirt_revision = 0
var knoedel
var water
var wheel
var air
var grass = {}
var weather=preload("res://weather.gd").new(self)
var roads: Image
var random = RandomNumberGenerator.new()
var show_visuals = true
var local_side = true
var seed_value: int
var cover = []
var cached_models = {}
var layouts = {}
# Progress of the construction from 0 to 1 and what comes next.
signal building(part:float,what:String)

func model(kind:String):
	if not cached_models.has(kind):
		cached_models[kind] = load("res://models/%s.glb" % kind)
	return cached_models[kind].instantiate()

static func material(color:Color):
	var m = StandardMaterial3D.new()
	m.albedo_color=color
	m.roughness=.9
	if color.a<1:
		m.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
	return m

static func shape(parent:Node3D, mesh:Mesh, pos:Vector3, color:Color):
	var item = MeshInstance3D.new()
	item.mesh = mesh
	item.material_override = material(color)
	parent.add_child(item)
	item.position = pos
	return item

static func box(parent:Node3D, pos:Vector3, size:Vector3, color:Color):
	var mesh = BoxMesh.new()
	mesh.size = size
	return shape(parent,mesh,pos,color)

static func ball(parent:Node3D,pos:Vector3,radius:float,color:Color):
	var mesh = SphereMesh.new()
	mesh.radius = radius
	mesh.height = radius*2
	mesh.radial_segments=12
	mesh.rings=6
	return shape(parent,mesh,pos,color)

static func collider(parent:StaticBody3D, center:Vector3, extent:Vector3):
	var c=CollisionShape3D.new()
	c.shape=BoxShape3D.new()
	c.shape.size=extent*2
	parent.add_child(c)
	c.position=center

func ground(x:float,z:float):
	return Vector3(x,terrain.height_at(x,z),z)

func setup_valley(world_seed:int, draw_world:bool):
	seed_value=world_seed
	random.seed=world_seed
	show_visuals=draw_world and DisplayServer.get_name()!="headless"
	local_side=draw_world
	add_child(terrain)
	terrain.setup(world_seed)
	building.emit(.42,"Dorf")
	routes.set_lanes(Map.ROADS)
	routes.set_bridge(Map.BRIDGE,Bridge.REACH)
	roads=Image.create_from_data(Terrain.SIZE*4,Terrain.SIZE*4,false,Image.FORMAT_RGBAH,Voxels.paint(_roads(),4,VERGE))
	_dress_lawn()
	if show_visuals:
		terrain.set_paths(ImageTexture.create_from_image(roads))
		knoedel=model("knoedel")
		add_child(knoedel)
		_skyline()
	var bowl=StaticBody3D.new()
	add_child(bowl)
	collider(bowl,Vector3(0,.61,0),Vector3(1.95,.61,1))
	bridge_id=put("bruecke",Map.BRIDGE+Vector3.DOWN)
	for house in Map.VILLAGE:
		var out=Vector2.from_angle(deg_to_rad(house[1]))
		put(house[0],ground(out.x*house[2],out.y*house[2]),atan2(-out.x,-out.y))
	for farm in Map.FARMS: put(farm[0],ground(farm[1],farm[2]),farm[3])
	put("aussicht",ground(Map.LOOKOUT.x,Map.LOOKOUT.y))
	var mill=put("muhlhaus",ground(Map.MILL.x,Map.MILL.y),-PI*.5)
	wheel=props[mill].art.find_child("Rad",true,false)
	building.emit(.55,"Wald")
	_orchard()
	_garden()
	_woodland()
	building.emit(.7,"Wiese")
	if show_visuals:
		water=Water.new()
		add_child(water)
		water.setup(self)
		_meadow()
		air=preload("res://ambience.gd").new()
		add_child(air)
		air.setup(self)
	terrain.changed.connect(_reshape)
	terrain.restored.connect(_reshape)
	rebuild()

# Cart tracks, paving and footpaths with their half widths. The fourth channel stays free.
func _roads():
	var tracks=[]
	var paving=[[PackedVector2Array([Vector2.ZERO]),Map.SQUARE]]
	for lane in Map.ROADS:
		var gate=0
		while lane[gate].length()<Map.TOWN: gate+=1
		paving.append([lane.slice(0,gate+1),Map.STREET])
		tracks.append([lane.slice(gate),Map.LANE_WIDTH])
	return [tracks,paving,[[Map.line(Map.RING),Map.PATH_WIDTH],[Map.line(Map.TRAIL),Map.PATH_WIDTH]],[]]

# Metres to the edge of the nearest road, negative on it.
func road_distance(x:float,z:float):
	var c=roads.get_pixelv(Vector2i((Vector2(x,z)+Vector2.ONE*Terrain.HALF_SIZE)*4))
	return minf(c.r,minf(c.g,c.b))

# Village gardens and rows of cherry trees on the terraces.
func _orchard():
	for turn in Map.GARDENS:
		var spot=Vector2.from_angle(deg_to_rad(turn))*42.5
		put("kirsche",ground(spot.x,spot.y),random.randf()*TAU)
	var area=Map.ORCHARD
	for row in int(area.size.y/7.5)+1:
		for col in int(area.size.x/7.5)+1:
			var spot=area.position+Vector2(col+.5*(row%2),row)*7.5
			var at=ground(spot.x+random.randf_range(-1,1),spot.y+random.randf_range(-1,1))
			if _clear(at,4.6): put("kirsche",at,random.randf()*TAU)

# Off the roads, but a pair of powder barrels can still reach passing thieves.
func _garden():
	for lane in Map.ROADS:
		for part in [.47,.7]:
			var i=int(lane.size()*part)
			var ahead=(lane[i+2]-lane[i-2]).normalized()
			for step in [0.,1.35]:
				var spot=lane[i]+ahead.orthogonal()*(Map.LANE_WIDTH+.8)+ahead*step
				var at=ground(spot.x,spot.y)
				if _clear(at,.65) and _level(at,.42,.42): put("pulverfass",at)
	var road=Map.ROADS[2]
	for i in range(130,road.size()-40,26):
		for side in [-1,1]:
			var spot=road[i]+(road[i+2]-road[i-2]).normalized().orthogonal()*side*5.6
			var at=ground(spot.x,spot.y)
			if _clear(at,1.34) and _level(at,1.23,.12): put("zaun",at)
	for turn in [198,317,100,77]:
		var spot=Vector2.from_angle(deg_to_rad(turn+9))*40.
		var at=ground(spot.x,spot.y)
		if _clear(at,.37) and _level(at,.15,.15): put("vogelhaus",at)
	var rng=RandomNumberGenerator.new()
	rng.seed=seed_value+505
	for anchor in [Vector2(-37,-20),Vector2(-28,30),Vector2(33,-22),Vector2(20,34),Vector2(-55,48),Vector2(-74,28),
			Vector2(70,55),Vector2(94,8),Vector2(-42,78),Vector2(36,-74),Vector2(-84,-34),Vector2(62,-16)]:
		for i in 6:
			var pt=anchor+Vector2(rng.randf_range(-4,4),rng.randf_range(-3,4))
			var at=ground(pt.x,pt.y)
			if _clear(at,.6) and _level(at,.38,.38):
				var uid=put("kuerbis" if i%3==1 else "pilze",at)
				props[uid].art.rotation.y=.7*sin(at.x*7.)

func _level(at:Vector3,width:float,depth:float):
	for x in [at.x-width,at.x+width]:
		for z in [at.z-depth,at.z+depth]:
			if absf(terrain.height_at(x,z)-at.y)>.19: return false
	return true

# Willows by the lake, then woods in clumps that thicken towards the rim and up north. The
# glades between them and the clearings along the lanes stay open for building.
func _woodland():
	var rng=RandomNumberGenerator.new()
	rng.seed=seed_value+381
	for turn in range(8,360,24):
		var way=Vector2.from_angle(deg_to_rad(turn))
		var at=ground(Map.LAKE[0]+(Map.LAKE[2]+5.)*way.x,Map.LAKE[1]+(Map.LAKE[3]+5.)*way.y)
		if way.y>-.35 and _clear(at,4.): put("weide",at,rng.randf()*TAU)
	var clumps=FastNoiseLite.new()
	clumps.seed=seed_value
	clumps.frequency=.036
	var left=WOODS
	for attempt in 2200:
		if left==0: break
		var spot=Vector2(rng.randf_range(-1.,1.),rng.randf_range(-1.,1.))*(Terrain.HALF_SIZE-3.)
		var r=spot.length()
		if r<54.: continue
		var stone=attempt%12==0
		if not stone and 1.6*clumps.get_noise_2dv(spot)+.8*smoothstep(50.,100.,r)+(.3 if spot.y<-50. else 0.)<.5: continue
		if Map.CLEARINGS.any(func(c): return spot.distance_to(Vector2(c[0],c[1]))<c[2]-1.): continue
		var at=ground(spot.x,spot.y)
		if not _clear(at,3.): continue
		var birch=rng.randf()<(.55 if spot.y>20. else .16)
		put("stein" if stone else ("birke" if birch else "tanne"),at,rng.randf()*TAU)
		left-=1

func _clear(pos:Vector3, margin:float):
	if road_distance(pos.x,pos.z)<maxf(0.,margin-1.6) or pos.length()<10 or terrain.voxels.water_distance(pos.x,pos.z)<1.25: return false
	for p in props.values():
		if pos.distance_squared_to(p.at)<pow(p.extent.x+margin,2): return false
	return true

func put(kind:String,at:Vector3,yaw=0.,owner_id=0,uid=-1):
	if uid<0: uid=next_uid
	next_uid=maxi(next_uid,uid+1)
	var body=StaticBody3D.new()
	add_child(body)
	body.position=at
	body.set_meta("uid",uid)
	var tower=TOWERS.find(kind)
	var extent=EXTENTS.get(kind,Vector3(1,1.3,1))
	var art=Node3D.new()
	body.add_child(art)
	var health=210 if tower>=0 else GARDEN_HP.get(kind,450 if extent.x>1.5 else 110)
	var p={"kind":kind,"at":at,"extent":extent,"body":body,"art":art,
		"hp":health,"maxhp":health,"tower":tower,"owner":owner_id,"level":1,"cool":0.}
	if tower>=0:
		p.base=tower
		p.branch=0
	props[uid]=p
	if kind=="bruecke" or kind in Structure.TREES or kind in Structure.HOUSES:
		body.rotation.y=yaw
		Structure.build(self,p)
	else:
		collider(body,Vector3.UP*extent.y,extent)
		if show_visuals:
			if kind=="stein":
				# The spot decides, so every guest sees the same boulder.
				var pick=absi(hash(Vector2i(roundi(at.x*4),roundi(at.z*4))))
				art.add_child(model(ROCKS[pick%3]))
				art.rotation.y=pick/3%4*PI*.5
			else: art.add_child(model(kind))
	p.rotor=art.find_child("Rotor",true,false)
	if tower>=0 and show_visuals: weather.illuminate(p)
	routes_dirty=true
	return uid

func erase(uid:int):
	var prop=props[uid]
	props.erase(uid)
	prop.body.collision_layer=0
	prop.body.queue_free()
	routes_dirty=true

func _dress_lawn():
	for z in [-3.7,3.7]:
		for i in [-1,1]:
			var x=i*5
			var pole=StaticBody3D.new()
			add_child(pole)
			pole.position=Vector3(x,0,z)
			var uid=next_uid
			next_uid+=1
			pole.set_meta("uid",uid)
			collider(pole,Vector3.UP*1.65,Vector3(.06,1.65,.06))
			var bunting=Node3D.new()
			pole.add_child(bunting)
			props[uid]={"kind":"mast","at":pole.position,"extent":Vector3(.06,1.65,.06),
				"body":pole,"art":bunting,"hp":42,"maxhp":42,"tower":-1,"owner":0}
			if not show_visuals: continue
			bunting.add_child(model("mast"))
			# Each pole carries its half of the garland as far as the bow in the middle.
			var garland=model("wimpel")
			bunting.add_child(garland)
			garland.position.y=3.12
			bunting.rotation.y=PI if i>0 else 0.

func _skyline():
	var peaks=model("alpen")
	add_child(peaks)
	# The mountain apron in the model starts just inside the original 64 m rim.
	peaks.scale=Vector3(Terrain.HALF_SIZE/64.,1.,Terrain.HALF_SIZE/64.)
	var cabin=peaks.get_node("Gondel")
	var home=cabin.position
	var top=peaks.get_node("Gegenstation").position
	var ride=cabin.create_tween().set_loops()
	for way in [[home,top],[top,home]]:
		# The rope sags by seven metres in the middle.
		ride.tween_method(func(t): cabin.position=way[0].lerp(way[1],t)+Vector3.DOWN*7.*sin(PI*t),0.,1.,48.).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
		ride.tween_interval(6.)
	for part in peaks.find_children("*","MeshInstance3D",true,false):
		part.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

func _meadow():
	var wind=ShaderMaterial.new()
	wind.shader=preload("res://grass.gdshader")
	var clusters=FastNoiseLite.new()
	clusters.seed=seed_value
	clusters.frequency=.13
	var meshes=Flora.meshes(wind)
	for z in range(-Terrain.HALF_SIZE,Terrain.HALF_SIZE,16):
		for x in range(-Terrain.HALF_SIZE,Terrain.HALF_SIZE,16):
			_seed_patch(Vector2i(x,z),meshes,clusters)
		building.emit(lerpf(.7,.98,(z+16.+Terrain.HALF_SIZE)/Terrain.SIZE),"Wiese")

func _seed_patch(key,meshes,clusters):
	var rng=RandomNumberGenerator.new()
	rng.seed=seed_value+key.x*1000+key.y
	var batches=[]
	for kind in Flora.COUNT: batches.append([])
	var corner=Vector2(key)
	var trunks=[]
	for p in props.values():
		if p.kind not in Structure.TREES and p.kind!="stein": continue
		var root=Vector2(p.at.x,p.at.z)
		if root.distance_to(root.clamp(corner,corner+Vector2(16,16)))<3.: trunks.append(root)
	for i in 1152:
		var x=key.x+rng.randf()*15.99
		var z=key.y+rng.randf()*15.99
		if road_distance(x,z)<.1: continue
		var pos=ground(x,z)
		if pos.y<Water.LEVEL+.25 or absf(pos.y-terrain.height_at(x+.3,z))>.18 or absf(pos.y-terrain.height_at(x,z+.3))>.18: continue
		var lush=clusters.get_noise_2d(x,z)
		var shade=4.
		for root in trunks: shade=minf(shade,root.distance_to(Vector2(x,z)))
		var kind=Flora.TUFT
		if rng.randf()<.115+.28*lush+(.12 if shade<2.6 else 0.):
			# Drifts of one kind that blend into the next.
			var field=clusters.get_noise_2d(x*.6+201,z*.6)+rng.randf_range(-.13,.13)
			if shade<2.6 and rng.randf()<.62: kind=Flora.FERN
			elif field<-.27: kind=Flora.CLOVER
			elif field<-.13: kind=Flora.BUTTERCUP
			elif field<.05: kind=Flora.DAISY
			elif field<.17: kind=Flora.POPPY
			elif field<.29: kind=Flora.CORNFLOWER
			else: kind=Flora.LUPIN
		var s=rng.randf_range(.66,1.22)+lush*.28
		var basis=Basis(Vector3.UP,rng.randf()*TAU).scaled(Vector3.ONE*s)
		batches[kind].append(Transform3D(basis,pos-Vector3.UP*.043))
	grass[key]=[]
	for kind in meshes.size():
		var batch=batches[kind]
		if batch.is_empty(): continue
		var mm=MultiMesh.new()
		mm.transform_format=MultiMesh.TRANSFORM_3D
		mm.use_custom_data=true
		mm.mesh=meshes[kind]
		mm.instance_count=batch.size()
		mm.visible_instance_count=batch.size()
		for i in batch.size():
			mm.set_instance_transform(i,batch[i])
			mm.set_instance_custom_data(i,Color(rng.randf(),rng.randf(),rng.randf()))
		grass[key].append(mm)
		var patch=MultiMeshInstance3D.new()
		patch.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		patch.multimesh=mm
		patch.visibility_range_end=48
		patch.visibility_range_end_margin=4
		add_child(patch)

func _reshape(center:Vector3=Vector3.ZERO,radius:float=INF):
	routes_dirty=true
	if show_visuals:
		var resample=is_inf(radius)
		var reach=(radius+.2)*(radius+.2)
		var point=Vector2(center.x,center.z)
		for key in grass:
			if point.distance_squared_to(point.clamp(Vector2(key),Vector2(key)+Vector2(16,16)))>=reach: continue
			for mm in grass[key]:
				var count=mm.visible_instance_count
				for i in range(count-1,-1,-1):
					var pos=mm.get_instance_transform(i).origin
					if resample:
						if absf(terrain.height_at(pos.x,pos.z)-pos.y-.043)<.05: continue
					elif center.distance_squared_to(pos)>=reach: continue
					count-=1
					mm.set_instance_transform(i,mm.get_instance_transform(count))
					mm.set_instance_custom_data(i,mm.get_instance_custom_data(count))
				mm.visible_instance_count=count

func bridge_at(pos):
	if not props.has(bridge_id): return false
	var along=pos.x-Map.BRIDGE.x
	if absf(along)>Bridge.REACH or absf(pos.z-Map.BRIDGE.z)>2.15: return false
	var x=roundi(along)
	return absi(x)==Bridge.REACH or bool(bridge_sections & (1<<(x+Bridge.REACH-1)))

func bridge_landings():
	return [Map.BRIDGE+Vector3.LEFT*Bridge.REACH,Map.BRIDGE+Vector3.RIGHT*Bridge.REACH]

func rebuild():
	boxes=PackedVector3Array()
	blocks.clear()
	for id in props:
		if id==bridge_id: continue
		var p=props[id]
		if p.has("parts"):
			for part in p.parts.values():
				var b=p.body.transform*part.form.bounds
				boxes.append(b.get_center())
				boxes.append(b.size*.5)
				blocks.append(id)
		else:
			boxes.append(p.at+Vector3.UP*p.extent.y)
			boxes.append(p.extent)
			blocks.append(id)
	routes.set_bridge_sections(bridge_sections)
	routes.rebuild(terrain.voxels,boxes,props.has(bridge_id))
	routes_dirty=false
	last_rebuild=Time.get_ticks_msec()
