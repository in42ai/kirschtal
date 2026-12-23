extends SceneTree
# The four duties of the village, how they end with their building and return with it.
const WorldState=preload("res://net/world_state.gd")
var failures=0
var notices=[]

func _initialize():
	run.call_deferred()

func check(ok,message):
	if not ok:
		push_error(message)
		failures+=1

func ruin(a,kind):
	for uid in a.village.sites:
		if a.village.sites[uid].kind!=kind or not a.props.has(uid): continue
		a._break_parts(uid,a.props[uid].parts.keys(),a.props[uid].at)

func site(a,kind):
	for uid in a.village.sites:
		if a.village.sites[uid].kind==kind: return uid

func stand_at(a,p,uid):
	var plot=a.village.sites[uid]
	var spot=plot.at+Vector3(0,0,plot.extent.z+4.).rotated(Vector3.UP,plot.yaw)
	a._place_player(p,a.ground(spot.x,spot.z))
	p.cool=0.

func run():
	var game=preload("res://main.tscn").instantiate()
	root.add_child(game)
	seed(4417)
	game.solo()
	game.set_physics_process(false)
	var a=game.mine
	var p=a.roster[1]
	var village=a.village
	a.notice.connect(func(_id,text): notices.append(text))
	for kind in village.PRICE: check(village.works(kind),"A new valley has every service: "+kind)

	# The shop closes with the last stall.
	p.gold=500
	game.sync.choose(1)
	check(p.worn.x==2 and p.gold==484,"The merchant sells while a stall stands")
	var stalls=village.sites.keys().filter(func(uid): return village.sites[uid].kind=="markt")
	a._break_parts(stalls[0],a.props[stalls[0]].parts.keys(),a.props[stalls[0]].at)
	village.tick(0.)
	check(village.works("markt") and notices.is_empty(),"Two stalls are left")
	ruin(a,"markt")
	village.tick(0.)
	check(notices==[village.LOST.markt],"Everyone learns once that the shop is closed")
	game.sync.choose(0)
	check(p.worn.x==2 and p.gold==484,"No stall, no trade")
	game.shop()
	check(not game.shopping,"The shop window stays shut")
	p.next_bonus=5
	a.cleared=5
	var gift=a.fair.offers(p)[0]
	game.sync.choose(gift,5)
	check(p.perks[gift]==1,"Gifts do not need a merchant")
	p.gold=484

	# Bread heals those nearby, and only while there is a bakery.
	var bakery=site(a,"backstube")
	stand_at(a,p,bakery)
	p.hp=40
	for i in 60: village.tick(1./60.)
	check(absf(p.hp-40.-village.BREAD)<.01,"The bakery heals slowly")
	p.hp=99.99
	village.tick(1.)
	check(p.hp==100.,"Nobody grows beyond full health")
	p.hp=40
	_away(a,p)
	village.tick(1.)
	check(p.hp==40,"The smell of bread does not reach the whole valley")
	stand_at(a,p,bakery)
	ruin(a,"backstube")
	village.tick(1.)
	check(p.hp==40,"A ruin heals nobody")

	# Any barn halves the price of repairs.
	var at=_meadow(a)
	a.announce(["put",a.TOWERS[0],at,1,a.next_uid])
	var tower=a.tower_at(at)
	a.props[tower].hp-=100
	var full=a.Towers.repair_cost(a.props[tower])
	check(village.repair_cost(a.props[tower])==ceili(full*.5),"The workshop saves half")
	_place_near(a,p,at)
	var purse=p.gold
	a.act(1,15,at)
	check(p.gold==purse-ceili(full*.5) and a.props[tower].hp==a.props[tower].maxhp,"The host charges the reduced price")
	a.props[tower].hp-=100
	ruin(a,"scheune")
	village.tick(0.)
	check(village.repair_cost(a.props[tower])==full,"Full price without a barn")

	# The bell names the lanes. Without it nobody knows.
	a.prepare(4)
	check(village.approach()==[0,1],"Wave four comes through the gorge and by the farm road")
	village.toll()
	check(village.tolled==4,"The bell rings before the wave")
	ruin(a,"glockenturm")
	village.tick(0.)
	a.prepare(5)
	village.toll()
	check(village.approach().is_empty() and village.tolled==4,"No bell, no warning")

	# Rebuilding costs tokens, clears the rubble and needs a free, level plot.
	stand_at(a,p,bakery)
	check(village.plot(p.at)==bakery,"The sign is within reach")
	p.gold=village.PRICE.backstube-1
	a.act(1,9,p.at)
	check(not village.stands(bakery),"Too few tokens")
	p.gold=200
	var plot=village.sites[bakery]
	a._place_player(p,plot.at)
	p.cool=0.
	a.act(1,9,p.at)
	check(not village.stands(bakery) and p.gold==200,"Nobody gets walled in")
	stand_at(a,p,bakery)
	var hole=plot.at+Vector3(plot.extent.x-.4,0,plot.extent.z-.4).rotated(Vector3.UP,plot.yaw)
	a.announce(["earth",hole,2.,false])
	check(village.obstacle(bakery)=="Der Bauplatz ist nicht eben","A house needs level ground")
	a.announce(["earth",hole+Vector3.DOWN*2.,2.05,true])
	check(village.obstacle(bakery)=="","Filled up again: "+village.obstacle(bakery))
	stand_at(a,p,bakery)
	a.act(1,9,p.at)
	check(village.stands(bakery) and p.gold==200-village.PRICE.backstube,"The bakery is back")
	check(a.props[bakery].parts.size()==plot.whole,"With every wall")
	var left=a.debris.moving.values().filter(func(piece): return piece.get("source",-1)==bakery)
	check(left.is_empty() and not a.props.values().any(func(q): return village._rubble(q,bakery)),"The rubble went into the walls")
	p.hp=40
	village.tick(1.)
	check(p.hp>40,"And it heals again")
	a.act(1,9,p.at)
	check(p.gold==200-village.PRICE.backstube,"Nothing to rebuild twice")

	# A late guest sees the same ruins and the same new walls.
	var state=bytes_to_var(var_to_bytes(WorldState.capture(a)))
	var copy=preload("res://arena.gd").new()
	root.add_child(copy)
	copy.setup(a.seed_value,0,{1:false},1,false)
	check(WorldState.restore(copy,state),"The village survives a snapshot")
	check(copy.village.working==village.working and copy.village.works("backstube") and not copy.village.works("glockenturm"),"Guests know what still works")
	copy.queue_free()
	game.queue_free()
	await process_frame
	print("village failures: ",failures)
	quit(failures)

func _away(a,p):
	a._place_player(p,a.ground(0,42))

func _place_near(a,p,at):
	a._place_player(p,a.ground(at.x+2.5,at.z))
	p.cool=0.

func _meadow(a):
	for r in range(9,20):
		var at=a.ground(r,-r*.4)
		if a.can_build(1,3,at) in ["","Zu weit entfernt","Zu wenige Festmarken"]: return at
	return Vector3.ZERO
