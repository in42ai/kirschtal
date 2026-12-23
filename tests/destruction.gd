extends SceneTree

const Arena=preload("res://arena.gd")
const DT=1./60.
var a=Arena.new()
var copy=Arena.new()
var failures=0
var peak=0
var hits=0

func check(passed,message):
	if not passed:
		push_error(message)
		failures+=1

func _initialize():
	call_deferred("run")

func advance(count):
	for i in count:
		a.tick(DT)
		copy.tick(DT)
		peak=maxi(peak,a.debris.moving.size())
		await physics_frame

func center(p,key):
	return p.body.transform*p.parts[key].form.bounds.get_center()

func find_obj(kind):
	for uid in a.props:
		if a.props[uid].kind==kind: return uid
	return -1

func run():
	root.add_child(a)
	root.add_child(copy)
	copy.position.x=340
	a.setup(870,0,{1:false},1,true)
	copy.setup(870,0,{1:false},1,false)
	a.event_sent.connect(func(data):
		copy.apply_event(bytes_to_var(var_to_bytes(data)))
		if data[0]=="land": hits+=1
	)
	await advance(3)
	var uid=find_obj("haus")
	var house=a.props[uid]
	var wall="W_S_0_1"
	var at=center(house,wall)
	var player=a.roster[1]
	var out=house.body.basis.z
	player.body.position=house.at+out*7.
	await advance(3)
	var original=house.parts.size()
	for i in 4:
		player.tap=(player.at+a.fruit.EYE).direction_to(at)
		await advance(4)
	check(house.parts[wall].hp==40 and house.parts.size()==original,"first chip")
	await advance(24)
	for i in 4:
		player.tap=(player.at+a.fruit.EYE).direction_to(at)
		await advance(4)
	check(not house.parts.has(wall) and house.parts.size()==original-1,"single wall loss")
	check(copy.props[uid].parts.size()==original-1,"replica wall")
	var wall_id=a.debris.moving.keys()[0]
	var pos=a.debris.moving[wall_id].body.position
	await advance(16)
	check(pos.distance_to(a.debris.moving[wall_id].body.position)>.35,"wall moves under Jolt")
	var ray=PhysicsRayQueryParameters3D.create(a.to_global(at+out*1.6),a.to_global(at-out*1.6),1)
	check(root.world_3d.direct_space_state.intersect_ray(ray).is_empty(),"walkable opening")
	var roof=center(house,"D_0")
	a._crater(roof,.55)
	check(not house.parts.has("D_0") and house.parts.has("D_3"),"local roof blast")
	var tree=find_obj("kirsche")
	var oak=a.props[tree]
	var n=oak.parts.size()
	a._damage(tree,40,center(oak,"A_2_0"))
	check(oak.parts.size()==n-1 and oak.parts.has("B_2"),"separate branch")
	a._damage(tree,80,center(oak,"B_1"))
	check(oak.parts.size()==1 and oak.parts.has("B_0"),"stump remains")
	var log=a.debris.moving.values()[-1]
	check(log.material=="log" and log.source==tree,"detached trunk")
	var start_y=log.body.position.y
	var toppled=false
	# The trunk can roll past horizontal on the slope before frame 100.
	for i in 100:
		await advance(1)
		if absf(log.body.basis.y.y)<.8: toppled=true
	check(toppled and log.body.position.y<start_y,"tree toppled")
	for key in ["S_SE","S_NE","S_NW"]:
		if house.parts.has(key): a._damage(uid,120,center(house,key))
	check(not a.props.has(uid) and not copy.props.has(uid),"load-bearing collapse")
	var cave=Vector3(9,-4,0)
	a.announce(["earth",cave,3.35,false])
	check(a.caves.pending.size()==1,"cave warning")
	var above=a.ground(9,0)
	player.body.position=Vector3(7,0,5)
	await advance(15)
	a.act(1,12,above)
	check(a.caves.braces.size()==1,"post installed")
	await advance(232)
	check(a.terrain.height_at(9,0)>-1 and a.caves.pending.is_empty(),"late post saved roof")
	var brace=find_obj("stuetze")
	a._damage(brace,80,above)
	check(a.caves.pending.size()==1,"lost support warns again")
	await advance(244)
	check(a.terrain.height_at(9,0)<-6. and not a.debris.moving.is_empty(),"roof fell in pieces")
	var before=a.terrain.checksum()
	await advance(565)
	check(a.terrain.checksum()!=before,"earth deposited")
	check(a.debris.moving.is_empty() and copy.debris.moving.is_empty(),"debris settled")
	check(a.terrain.checksum()==copy.terrain.checksum(),"same terrain on offset replica")
	check(a.props.keys()==copy.props.keys(),"same list of obstacles")
	var rubble=0
	for id in a.props:
		var obj=a.props[id]
		if obj.kind!="schutt": continue
		rubble+=1
		check(obj.body.transform.is_equal_approx(copy.props[id].body.transform),"shared resting pose")
	check(rubble>3 and hits>10,"persistent rubble")
	var obstacle=find_obj("schutt")
	a._damage(obstacle,80,a.props[obstacle].at)
	check(not a.props.has(obstacle) and not copy.props.has(obstacle),"removable rubble")
	var tower=a.next_uid
	var where=a.ground(8,6)
	a.announce(["put","muehle",where,1,tower])
	var start=a.next_uid
	a._damage(tower,210,where)
	check(a.debris.moving.has(start) and copy.debris.moving.has(start+1),"separate tower plinth and rotor")
	var bridge=a.props[a.bridge_id]
	var deck=Vector3(-3,9,-68)
	a._damage(a.bridge_id,40,center(bridge,"R_15_1"))
	check(a.bridge_at(deck) and not bridge.parts.has("R_15_1"),"only parapet lost")
	a._damage(a.bridge_id,120,deck)
	check(not a.bridge_at(deck) and a.bridge_at(Vector3(-9,9,-68)),"partial deck loss")
	check(not bridge.parts.has("R_15_-1") and copy.bridge_sections==a.bridge_sections,"unsupported parapet and shared mask")
	a._damage(a.bridge_id,120,Vector3(-6,9,-68))
	check(not a.props.has(a.bridge_id),"keystone collapse")
	await advance(570)
	check(a.debris.moving.is_empty(),"bridge settled")
	print("DESTRUCTION failures ",failures," peak ",peak," landings ",hits," rubble ",rubble)
	quit(1 if failures else 0)
