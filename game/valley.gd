extends Node3D

const Structure = preload("res://structure.gd")
const Water = preload("res://water.gd")
const Terrain = preload("res://terrain/terrain.gd")
const ENTRY = [Vector2(0,-56),Vector2(-54,-10),Vector2(-17,-41)]
const LANES = [
	[Vector2(0,-Terrain.HALF_SIZE),Vector2(0,-64),Vector2(-1,-38),Vector2(0,-25),Vector2(2,-16),Vector2(0,-4)],
	[Vector2(-Terrain.HALF_SIZE,-11),Vector2(-64,-11),Vector2(-44,-10),Vector2(-34,-6),Vector2(-23,-7),Vector2(-12,-2),Vector2(-4,0)],
	[Vector2(-21,-55),Vector2(-17,-41),Vector2(-20,-34),Vector2(-14,-30),Vector2(13,-30),
	Vector2(31,-26),Vector2(40,-18),Vector2(42,-12),Vector2(37,-9),Vector2(23,-10),
	Vector2(17,-6),Vector2(30,0),Vector2(28,5),Vector2(16,6),Vector2(4,1)]
]
const EXTENTS = {
	"backstube":Vector3(3.35,3,2.85),"haus":Vector3(3.35,3,2.85),"scheune":Vector3(3.9,3,2.9),"glockenturm":Vector3(2,5,2),
	"aussicht":Vector3(2,4,2),"kirsche":Vector3(.4,2,.4),"tanne":Vector3(.45,3,.45),
	"hausblau":Vector3(3.35,3,2.85),"hausrosa":Vector3(3.35,3,2.85),"markt":Vector3(1.95,1.35,1.05),
	"weide":Vector3(.51,2.5,.51),"birke":Vector3(.34,3,.34),"muhlhaus":Vector3(2.85,3,3.35),
	"bruecke":Vector3(9,.5,2.15), "stein":Vector3(1,.75,1),
	"pilze":Vector3(.37,.26,.34),"kuerbis":Vector3(.47,.35,.47),"zaun":Vector3(1.38,.55,.13),
	"pulverfass":Vector3(.445,.55,.445),"vogelhaus":Vector3(.26,1.06,.22)
}
const GARDEN_HP={"pilze":8,"kuerbis":18,"zaun":40,"pulverfass":18,"vogelhaus":24}
const TOOLS = ["Pflücker","Graben","Erdwall","Kernmühle","Geleekocher","Schneebesen","Brausekessel","Kernkegeln","Apfelwirbel","Bowling-Ei",
	"Bienenstock","Eiskanone","Chilikanone","Boxhandschuh","Ventilator","Bananenwerfer"]
const TOWERS = ["muehle","gelee","besen","brause","bienenstock","eis","chili","box","ventilator","banane"]
# Keep the 16 selectable tools separate from the network actions for ping,
# repair, upgrade, sell and prop. Index both lists by tower kind.
const TOWER_SLOTS = [3,4,5,6,10,11,12,13,14,15]
const TOWER_ACTIONS = [3,4,5,6,13,14,15,16,17,18]
const COST = [40,50,45,75,60,55,70,50,65,45]
const REACH = [15,10,19,17,18,14,13,8,11,12]
const CHERRY = Color("bc2746")
const CREAM = Color("fff3d3")
const MINT = Color("97dc93")
const HONEY = Color("ffca60")
const SKY = Color("71cde0")
const COLORS = [HONEY,Color("d593eb"),SKY,CHERRY,Color("ffb521"),Color("85edff"),
	Color("ff7326"),Color("ee2646"),Color("79f6dc"),Color("ffea3c")]

var terrain = Terrain.new()
var routes = Routes.new()
var props = {}
var blocks = []
var boxes = PackedVector3Array()
var bridge_id = -1
var bridge_sections = 0x1ffff
var next_uid = 1
var routes_dirty = true
var last_rebuild = -1000
var dirt_revision = 0
var knoedel
var water
var wheel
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
	routes.set_lanes(LANES)
	roads=Image.create(Terrain.SIZE*4,Terrain.SIZE*4,false,Image.FORMAT_RG8)
	for lane in LANES.size():
		var points=LANES[lane]
		for i in range(1,points.size()):
			var a=points[i-1]
			var b=points[i]
			var n=ceili(a.distance_to(b)*6)
			for j in n:
				var p=a.lerp(b,float(j)/n)
				if abs(p.x)<9 and abs(p.y+30)<2 and lane==2: continue
				var center=Vector2i((p+Vector2.ONE*Terrain.HALF_SIZE)*4)
				for k in range(-9,10):
					for l in range(-9,10):
						var q=center+Vector2i(k,l)
						if q.x<0 or q.y<0 or q.x>=roads.get_width() or q.y>=roads.get_height(): continue
						var f=clampf((8.5-sqrt(k*k+l*l))*.5,0,1)
						var c=roads.get_pixelv(q)
						if lane==1: c.g=maxf(c.g,f)
						else: c.r=maxf(c.r,f)
						roads.set_pixelv(q,c)
	_dress_lawn()
	if show_visuals:
		terrain.set_paths(ImageTexture.create_from_image(roads))
		knoedel=model("knoedel")
		add_child(knoedel)
		_skyline()
	var bowl=StaticBody3D.new()
	add_child(bowl)
	collider(bowl,Vector3(0,.61,0),Vector3(1.95,.61,1))
	bridge_id=put("bruecke",Vector3(0,8,-30))
	for entry in [["haus",-46,-16],["backstube",-37,-13],["scheune",-29,-14],["glockenturm",-20,-12],
			["hausblau",-44,-4],["hausrosa",-33,1],["haus",-23,1],["aussicht",37,-20],
			["markt",-38,-3],["markt",-28,-2]]:
		put(entry[0],ground(entry[1],entry[2]),PI if entry[2]>=-4 else 0.)
	var mill=put("muhlhaus",ground(47,26.5),-PI*.5)
	wheel=props[mill].art.find_child("Rad",true,false)
	for spot in [Vector2(12,21),Vector2(23,49),Vector2(41,42),Vector2(53,21),Vector2(5,35)]:
		var p=ground(spot.x,spot.y)
		if _clear(p,3): put("weide",p,random.randf()*TAU)
	for row in 6:
		for col in 6:
			var p=ground(14+col*6+random.randf_range(-1,1),-20+row*6+random.randf_range(-1,1))
			if _clear(p,3.8): put("kirsche",p,random.randf()*TAU)
	for i in 235:
		var x=random.randf_range(-59,59)
		var z=random.randf_range(-60,57)
		var p=ground(x,z)
		if Vector2(x,z).length() < 48 and (abs(x)<12 or z>-22): continue
		if _clear(p,4): put("stein" if i%6==0 else ("birke" if z>10 or i%4==0 else "tanne"),p,random.randf()*TAU)
	for i in 32:
		var p=ground(random.randf_range(-48,54),random.randf_range(14,48))
		if _clear(p,4): put("birke" if i%3 else "stein",p,random.randf()*TAU)
	for xz in [Vector2(-12,6),Vector2(11,10),Vector2(-18,10),Vector2(-35,8)]:
		put("kirsche",ground(xz.x,xz.y))
	_woodland()
	_orchard()
	if show_visuals:
		water=Water.new()
		add_child(water)
		water.setup(self)
		_meadow()
	terrain.changed.connect(_reshape)
	terrain.restored.connect(_reshape)
	rebuild()

# Kept off the roads. A pair of powder barrels can still reach passing thieves.
func _orchard():
	for xz in [Vector2(-1.4,-19),Vector2(-3.4,-18),Vector2(-25,-3),Vector2(-23,-4),
			Vector2(20,-1),Vector2(22,-1)]:
		var at=ground(xz.x,xz.y)
		if _clear(at,.65) and _level(at,.42,.42): put("pulverfass",at)
	for spot in [Vector2(-16,7),Vector2(-19,7),Vector2(11,14),Vector2(14,14),
			Vector2(-42,6),Vector2(-39,6),Vector2(-36,6),Vector2(45,18)]:
		var at=ground(spot.x,spot.y)
		if _clear(at,1.34) and _level(at,1.23,.12): put("zaun",at)
	for spot in [Vector2(-11,7),Vector2(14,7),Vector2(-19,11),Vector2(-34,9),Vector2(37,18)]:
		var at=ground(spot.x,spot.y)
		if _clear(at,.37) and _level(at,.15,.15): put("vogelhaus",at)
	var rng=RandomNumberGenerator.new()
	rng.seed=seed_value+505
	for anchor in [Vector2(-16,8),Vector2(-37,6),Vector2(14,13),Vector2(41,17),
			Vector2(-17,-18),Vector2(25,-18),Vector2(-42,15),Vector2(-64,-14),
			Vector2(54,48),Vector2(64,-43),Vector2(-87,39),Vector2(18,70)]:
		for i in 6:
			var pt=anchor+Vector2(rng.randf_range(-4,4),rng.randf_range(-3,4))
			var at=ground(pt.x,pt.y)
			if _clear(at,.6) and _level(at,.38,.38):
				put("kuerbis" if i%3==1 else "pilze",at)

func _level(at:Vector3,width:float,depth:float):
	for x in [at.x-width,at.x+width]:
		for z in [at.z-depth,at.z+depth]:
			if absf(terrain.height_at(x,z)-at.y)>.19: return false
	return true

# Small groves with clearings between them, leaving room to build at the rim.
func _woodland():
	var rng=RandomNumberGenerator.new()
	rng.seed=seed_value+381
	# Keep the original woodland belt and stagger the outer groves around it.
	for radius in [71.,Terrain.HALF_SIZE-12.]:
		var count=roundi(radius*2./25.)
		for side in 4:
			for i in count:
				var x=(i-(count-1)*.5)*25.+rng.randf_range(-6.,6.)
				var center=Vector2(x,radius+rng.randf_range(-3.,3.))
				for j in 6:
					var pos=(center+Vector2(rng.randf_range(-8.,8.),rng.randf_range(-6.,6.))).rotated(side*PI*.5)
					var at=ground(pos.x,pos.y)
					if not _clear(at,3.): continue
					put("stein" if j==0 else ("birke" if j%3==0 else "tanne"),at,rng.randf()*TAU)

func _clear(pos:Vector3, margin:float):
	var c=roads.get_pixelv(Vector2i((Vector2(pos.x,pos.z)+Vector2.ONE*Terrain.HALF_SIZE)*4))
	if c.r+c.g>0 or pos.length()<10 or terrain.voxels.water_distance(pos.x,pos.z)<1.25: return false
	for p in props.values():
		if pos.distance_squared_to(p.at)<pow(p.extent.x+margin,2): return false
	for lane in LANES:
		for i in range(1,lane.size()):
			var xz=Vector2(pos.x,pos.z)
			if Geometry2D.get_closest_point_to_segment(xz,lane[i-1],lane[i]).distance_to(xz)<margin:
				return false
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
	props[uid]=p
	if kind=="bruecke" or kind in Structure.TREES or kind in Structure.HOUSES:
		body.rotation.y=yaw
		Structure.build(self,p)
	else:
		collider(body,Vector3.UP*extent.y,extent)
		if show_visuals:
			if kind=="stein": ball(art,Vector3.UP*.38,1.05,Color("8f8878")).scale.y=.83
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
			box(bunting,Vector3(0,1.65,0),Vector3(.09,3.3,.09),Color("926038"))
			ball(bunting,Vector3(0,3.33,0),.14,HONEY)
			for j in 6:
				var f=CylinderMesh.new()
				f.top_radius=.24
				f.bottom_radius=.015
				f.height=.49
				f.radial_segments=3
				var height=2.93-.54*sin(j*.39)
				var px=i*(-.3-j*.56)
				box(bunting,Vector3(px,height+.23,0),Vector3(.59,.032,.032),Color("97643b")).rotation.z=i*.36*cos(j*.39)
				shape(bunting,f,Vector3(px,height,0),CHERRY if j%2==0 else CREAM)

func _skyline():
	var peaks=model("alpen")
	add_child(peaks)
	# The mountain apron in the model starts just inside the original 64 m rim.
	peaks.scale=Vector3(Terrain.HALF_SIZE/64.,1.,Terrain.HALF_SIZE/64.)
	for part in peaks.find_children("*","MeshInstance3D",true,false):
		part.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

func _meadow():
	var wind=ShaderMaterial.new()
	wind.shader=preload("res://grass.gdshader")
	var clusters=FastNoiseLite.new()
	clusters.seed=seed_value
	clusters.frequency=.13
	var meshes=[]
	# Grass, daisy, poppy, cornflower.
	for kind in 4:
		var verts=PackedVector3Array()
		var colors=PackedColorArray()
		var indices=PackedInt32Array()
		var heart=Vector3(.06,[0.,.42,.55,.49][kind],0)
		var green=Color(.13,.33,.041)
		for i in (13 if kind==0 else 3):
			var angle=i*2.4
			var d=Vector3(cos(angle),0,sin(angle))
			var side=d.cross(Vector3.UP)*(.012+.003*(i%4) if kind==0 else .036)
			var base=d*(.012*i) if kind==0 else heart*(.24+i*.15)
			var tip=base+d*(.075+.013*i)+Vector3.UP*(.34-.012*i+.038*cos(i*4.))
			if kind!=0: tip=base+d*.18+Vector3.UP*.085
			var mid=base.lerp(tip,.46)-d*.026+Vector3.UP*.038
			var root_side=side if kind==0 else side*.16
			var waist=side*.71 if kind==0 else side
			var n=verts.size()
			verts.append_array([base-root_side,base+root_side,mid-waist,mid+waist,tip])
			indices.append_array([n,n+1,n+2,n+2,n+1,n+3,n+2,n+3,n+4])
			# Vertex alpha carries the individual blade phase.
			var phase=fmod(i*.618,1.)
			var shade=Color(green.lightened(.03*(i%4)),phase)
			var end=Color(Color(.39,.65,.108).lightened(.06*(i%3)),phase)
			var root_color=Color(green.darkened(.43),phase)
			colors.append_array([root_color,root_color,shade,shade,end])
		if kind!=0:
			for side in [Vector3.RIGHT*.012,Vector3.BACK*.012]:
				var n=verts.size()
				verts.append_array([-side,side,heart-side,heart+side])
				indices.append_array([n,n+1,n+2,n+2,n+1,n+3])
				colors.append_array([green,green,green,green])
			var petals=[0,10,5,8][kind]
			var rim=[0.,.018,.073,.052][kind]
			var tint=[Color.WHITE,Color("fffff1"),Color("ff3936"),Color("928dff")][kind].srgb_to_linear()
			var pollen=Color(.067,.016,.028) if kind==2 else Color(1.,.51,.018)
			var tilt=Basis(Vector3.RIGHT,.32)
			for i in petals:
				var angle=i*TAU/petals
				var d=tilt*Vector3(cos(angle),0,sin(angle))
				var up=tilt.y
				var side=d.cross(up)*(.29/petals)
				var mid=heart+d*.082+up*(rim*.55)
				var tip=heart+d*.125+up*(rim+.009*sin(i*3.))
				var n=verts.size()
				verts.append_array([heart,mid-side,mid+side,tip-side*.54,tip+side*.54])
				indices.append_array([n,n+1,n+2,n+1,n+3,n+2,n+2,n+3,n+4])
				colors.append_array([tint.darkened(.68),tint,tint,tint.lightened(.1),tint])
				n=verts.size()
				verts.append_array([heart+up*.032,heart+d*.04,heart+d.rotated(up,-TAU/petals)*.04])
				indices.append_array([n,n+1,n+2])
				colors.append_array([pollen.lightened(.18),pollen,pollen.darkened(.23)])
		var arrays=[]
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX]=verts
		arrays[Mesh.ARRAY_COLOR]=colors
		arrays[Mesh.ARRAY_INDEX]=indices
		var mesh=ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
		mesh.surface_set_material(0,wind)
		meshes.append(mesh)
	for z in range(-Terrain.HALF_SIZE,Terrain.HALF_SIZE,16):
		for x in range(-Terrain.HALF_SIZE,Terrain.HALF_SIZE,16):
			_seed_patch(Vector2i(x,z),meshes,clusters)

func _seed_patch(key,meshes,clusters):
	var rng=RandomNumberGenerator.new()
	rng.seed=seed_value+key.x*1000+key.y
	var batches=[[],[],[],[]]
	for i in 1152:
		var x=key.x+rng.randf()*15.99
		var z=key.y+rng.randf()*15.99
		var pixel=roads.get_pixelv(Vector2i((Vector2(x,z)+Vector2.ONE*Terrain.HALF_SIZE)*4))
		if pixel.r+pixel.g>.25 or x*x+z*z<14: continue
		var pos=ground(x,z)
		if pos.y<Water.LEVEL+.25 or absf(pos.y-terrain.height_at(x+.3,z))>.18 or absf(pos.y-terrain.height_at(x,z+.3))>.18: continue
		var lush=clusters.get_noise_2d(x,z)
		var kind=0
		if rng.randf()<.115+.28*lush:
			var field=clusters.get_noise_2d(x+201,z)+rng.randf_range(-.17,.17)
			kind=1 if field<-.1 else (2 if field<.12 else 3)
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
			mm.set_instance_custom_data(i,Color(rng.randf(),rng.randf(),rng.randf(),float(kind==0)))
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
	if not props.has(bridge_id) or absf(pos.x)>9 or absf(pos.z+30)>2.15: return false
	var x=roundi(pos.x)
	return absi(x)==9 or bool(bridge_sections & (1<<(x+8)))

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
