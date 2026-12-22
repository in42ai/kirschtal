extends SceneTree
## scripts/godot --headless --fixed-fps 60 --script ../tests/raiders.gd

const Arena=preload("res://arena.gd")
const Thief=preload("res://thieves.gd")
const DT=1./60.
var a=Arena.new()
var failures=0

func _initialize():
	run.call_deferred()

func check(ok,label):
	if not ok:
		printerr("FAIL  ",label)
		failures+=1

func spawn(kind,pos):
	var id=a.next_thief
	a.next_thief+=1
	a.announce(["arrive",id,kind,pos,a.LIFE[kind]])
	var e=a.enemies[id]
	e.skill=0.
	return e

func walk(e,count):
	for frame in count:
		a.age+=DT
		a._march(e,DT)

func rejoin():
	const State=preload("res://net/world_state.gd")
	var guest=Arena.new()
	root.add_child(guest)
	guest.setup_valley(a.seed_value,false)
	guest.show_visuals=true
	guest.birds.setup()
	guest.wildlife.setup()
	guest._add_player(1,false,0,Vector3.ZERO)
	var logger=spawn(Thief.LOGGER,a.ground(-12,0))
	var runner=spawn(Thief.RUNNER,a.ground(8,1))
	a.announce(["timber",logger.uid,true])
	a._hit(runner.uid,runner.hp*.5,Vector3.ZERO)
	a.announce(["coating",runner.uid,5,a.age+2.])
	var snapshot=State.capture(a)
	check(State.restore(guest,snapshot),"join after acquiring or losing gear")
	check(guest.enemies[logger.uid].node.bundle.visible,"carrying timber on rejoin")
	check(not guest.enemies[runner.uid].node.gear.visible,"frozen thief stays hatless on rejoin")
	guest.free()
	for e in [logger,runner]:
		e.node.queue_free()
		a.enemies.erase(e.uid)

func waves():
	for number in [2,3,4,5,9,10]:
		a.wave=number
		a.endless=number>9
		a.sent=0
		a.begin()
		var types=[]
		while a.waiting>0:
			a._spawn()
			var e=a.enemies[a.next_thief-1]
			types.append(e.kind)
			e.node.queue_free()
			a.enemies.erase(e.uid)
		check(types.has(Thief.SLIME),"slimes from wave two")
		check(types.has(Thief.MOLE)==(number>=3),"moles from wave three")
		check(types.has(Thief.LOGGER)==(number>=3),"loggers from wave three")
		var gliders=types.count(Thief.GLIDER)
		check(gliders==int(number==3) if number<4 else gliders>1,"one scout before the gliders")
		check(types.has(Thief.BALLOON)==(number>=4),"balloons from wave four")
		check(types.count(Thief.KING)==int(number%5==0),"one king every fifth wave")
		check(types.count(Thief.BOSS)==int(number==9),"original campaign finale")

func splitting():
	var slime=spawn(Thief.SLIME,a.ground(8,3))
	for i in 149: spawn(Thief.RUNNER,a.ground(12,4))
	a._hit(slime.uid,slime.hp,Vector3.ZERO)
	check(a.enemies.size()==150 and a.raiders.young.size()==1,"split respects population limit")
	a.announce(["defeat",slime.uid+1])
	var drops=a.enemies.values().filter(func(e): return e.kind==Thief.SMALL)
	check(drops.size()==2 and drops[0].at.distance_to(drops[1].at)>.8,"both children enter")
	for e in a.enemies.values(): a.announce(["defeat",e.uid])
	check(a.enemies.is_empty() and a.defeats==150,"children only split once")

func tunnels():
	var mole=spawn(Thief.MOLE,a.ground(-12,0))
	walk(mole,105)
	check(mole.stage==1 and mole.at.y<-2.9,"mole dives below the lawn")
	var middle=mole.at
	walk(mole,102)
	check(mole.stage==2 and mole.at.y>-.6 and mole.at.x>-5.2,"mole emerges")
	check(a.terrain.layers_at(middle.x,middle.z).size()>=3,"roof above walkable tunnel")

func charge():
	var start=a.ground(0,12)
	var aunt=spawn(Thief.BOSS,start)
	walk(aunt,246)
	check(a.terrain.height_at(start.x,start.z)<start.y-1.,"charge leaves a crater")
	check(aunt.at.y>-.4 and aunt.at.z<start.z-4.,"charge keeps solid footing")

func pocket():
	# A visitor shoved into a partial cave cannot always fit at the nearest
	# point of the route grid. The wall in front of their feet must be dug out.
	var center=a.ground(11.4,1.4)-Vector3.UP*1.7
	a.announce(["earth",center,.82,false])
	var floor_y=a.terrain.floor_at(center.x,center.y,center.z)
	var runner=spawn(Thief.RUNNER,Vector3(center.x,floor_y,center.z))
	var revision=a.dirt_revision
	for tick in 600:
		if a.routes_dirty: a.rebuild()
		walk(runner,1)
		if runner.at.length()<6.: break
	check(a.dirt_revision>revision and runner.at.length()<6.,"dig out between route samples")

func rebound():
	var start=a.ground(8,-5)
	for i in 6:
		a.announce(["earth",start+Vector3(2.5,i,0),1.25,true])
	var shield=spawn(Thief.SHIELD,start)
	a.launch(shield.uid,start-Vector3.RIGHT,7.)
	walk(shield,66)
	check(shield.flight==Vector3.ZERO and shield.at.x<start.x+1.5,"throw rebounds off a cliff")
	check(absf(shield.at.y-start.y)<.2,"rebound lands above bedrock")

func timber():
	var tree=a.put("kirsche",a.ground(3,-12))
	var logger=spawn(Thief.LOGGER,a.ground(2,-12))
	walk(logger,58)
	check(logger.timber and not a.props[tree].parts.has("B_1"),"logger cuts an actual trunk")
	a.announce(["earth",a.ground(0,-10),1.85,false])
	logger.at=a.ground(0,-12)
	logger.skill=0.
	walk(logger,1)
	check(a.log_bridges.size()==1 and not logger.timber,"logger spends his trunk on a crossing")
	if a.log_bridges.is_empty(): return
	var span=a.log_bridges.front()
	var center=(span[0]+span[1])*.5
	check(is_equal_approx(a._walk_floor(center),center.y),"deck carries enemy")
	a.rebuild()
	var step=a.routes.step(center)
	check(step.z>center.z and is_equal_approx(step.y,center.y) and step.w==0,"route across deck")
	a.announce(["earth",span[0],1.7,false])
	a.raiders.tick()
	check(a.log_bridges.is_empty() and a.raiders.walkways.is_empty(),"undermine bank to drop logs")

func bombers():
	var first=a.put("muehle",a.ground(6,5))
	a.put("gelee",a.ground(6,8))
	a.put("besen",a.ground(6,11))
	a.show_visuals=true
	var start=a.ground(8,5)
	var balloon=spawn(Thief.BALLOON,start+Vector3.UP*4.)
	var hp=a.props[first].hp
	walk(balloon,1)
	check(a.raiders.bombs.size()==1,"air raid telegraphed")
	a.age+=1.
	a.raiders.tick()
	check(a.props[first].hp==hp,"bomb in flight")
	var cherry=a.raiders.cherries.front()
	check(cherry[0].position.y>2. and cherry[1].scale.x<.9,"cherry flies over contracting ring")
	a.age+=.4
	a.raiders.tick()
	check(a.props[first].hp==hp-26,"bomb damages tower")
	var king=spawn(Thief.KING,start)
	for phase in 3:
		king.hp=king.full*[1.,.6,.3][phase]
		walk(king,1)
		king.node.animate(king,DT,false)
		check(king.stage==phase and a.raiders.bombs.size()==phase+1,"king volley %d"%phase)
		check(king.node.flame.visible==(phase>0),"visible phase change")
		a.age+=1.4
		a.raiders.tick()

func thrown():
	a.blood=true
	a.position.x=340.
	while a.next_thief%4!=1: a.next_thief+=1
	var start=a.ground(11,0)
	var runner=spawn(Thief.RUNNER,start)
	var node=runner.node
	a.launch(runner.uid,Vector3.ZERO,7.)
	var doll=node.puppet
	check(doll and doll.get_child_count()==7 and not node.visible,"torso, three limbs and joints")
	check(doll.gear.visible,"hat follows the airborne torso")
	a._hit(runner.uid,runner.hp*.5,Vector3.ZERO)
	check(runner.lost and not node.gear.visible and not doll.gear.visible,"hit knocks hat off")
	var from=doll.torso.position
	for frame in 64:
		await physics_frame
		walk(runner,1)
		node.animate(runner,DT,false)
		if frame==16: check(doll.torso.position.y>from.y+.35,"puppet flies")
	check(runner.flight==Vector3.ZERO and runner.at.x>start.x+3. and node.visible,"host lands runner")
	walk(runner,30)
	node.animate(runner,.1,false)
	a.raiders.tick()
	check(a.raiders.dust.multimesh.visible_instance_count>=2,"running dust")
	a.age+=.5
	a.raiders.tick()
	check(a.raiders.dust.multimesh.visible_instance_count==0,"transient dust")
	a.launch(runner.uid,start,7.)
	a._hit(runner.uid,runner.hp,start)
	check(not a.enemies.has(runner.uid),"lethal launch awards kill immediately")
	for frame in 40: await physics_frame
	check(a.birds.burst.remains.bodies.get_child_count()==3,"airborne defeat breaks apart")

func run():
	root.add_child(a)
	a.setup(870,0,{1:false},1,true)
	rejoin()
	for uid in a.props.keys(): a.erase(uid)
	a.rebuild()
	waves()
	splitting()
	charge()
	tunnels()
	pocket()
	rebound()
	timber()
	bombers()
	await thrown()
	a.free()
	print("RAIDERS failures ",failures)
	quit(1 if failures else 0)
