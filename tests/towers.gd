extends SceneTree
## Exercise the same projectile simulation and GLB pivots in both display modes.

var failures=0

func _initialize():
	run.call_deferred()

func check(ok,reason):
	if not ok:
		push_error(reason)
		failures+=1

func check_muzzle(a,tower,flight):
	var mount=tower.rotor
	var tip=Vector3.ZERO
	match tower.tower:
		0:
			mount=mount.get_node("Muehlrad")
			tip.z=.197
		1,2: return
		3: tip=Vector3(0,1.046,1.024)
		4: tip=Vector3(0,.672,.91)
		5,6:
			mount=mount.get_node("Rohr")
			tip.z=1.065 if tower.tower==5 else 1.11
		7: mount=mount.get_node("Faust")
		8:
			mount=mount.get_node("Fluegel")
			tip.z=.452
		9: mount=mount.get_node("Schleuder/Frucht")
	check(flight.art.position.distance_to(a.to_local(mount.to_global(tip)))<.001,tower.kind+" muzzle")

func check_effect(a,kind,e):
	var moves=a._tower_effects(e.uid,0.)
	if kind in [3,7,8,9]:
		check(moves and e.flight.y>0.,"launch needs physics even when slipping")
	if kind in [6,8,9]:
		var near=a.enemies[100]
		check(near.hp==e.hp and a.enemies[101].hp==100,"group effect has a limited radius")
		if kind==8: check(near.flight.is_equal_approx(e.flight),"the gust pushes the group together")
	if kind==9:
		a.apply_event(["grounded",e.uid,e.at])
		check(not a._tower_effects(e.uid,0.),"banana stun persists after landing")
	if kind==5:
		check(not moves and e.node.has_node("Frost"),"ice stops an enemy inside a visible block")
	if kind==6:
		check(moves and e.node.has_node("Glut"),"burning enemies keep running")
		a.age+=.49
		a._tower_effects(e.uid,.49)
		check(e.hp==88,"fire waits for the first half-second")
		a.age+=.02
		a._tower_effects(e.uid,.02)
		check(e.hp==82,"fire ticks every half-second")
	a.age+=3.1
	check(a._tower_effects(e.uid,3.1) and e.coating.is_empty(),"stuns and fire expire")
	check(not (e.node.has_node("Frost") or e.node.has_node("Glut")),"remove expired visual effects")
	if kind==6: check(e.hp==52,"fire lasts six pulses even after a long frame")

func check_build(a):
	a._add_player(1,false,0,Vector3(0,0,5))
	var player=a.roster[1]
	var at=a.ground(-6,-8)
	for kind in a.TOWERS.size():
		var action=a.TOWER_ACTIONS[kind]
		var price=a.COST[kind]
		player.slot=a.TOWER_SLOTS[kind]
		player.gold=price-1
		check(a.can_build(1,action,at)=="Zu wenige Festmarken","placement requires enough tokens")
		player.gold=price*2
		player.cool=0.
		a.act(1,action,at)
		var id=a.tower_at(at)
		check(id>=0 and a.props[id].tower==kind and player.gold==price,"build "+a.TOWERS[kind])
		if id<0: continue
		player.cool=0.
		a.act(1,10,at)
		check(a.props[id].level==2 and player.gold==0,"upgrade "+a.TOWERS[kind])
		player.cool=0.
		a.act(1,11,at)
		check(not a.props.has(id) and player.gold==floori(price*.6*2.),"sell "+a.TOWERS[kind])

func check_air(a):
	a.show_visuals=false
	for thief in [2,9]:
		a.apply_event(["arrive",thief,thief,Vector3(1,4,-8),100])
		for tower in [2,4,5]:
			var uid=a.put(a.TOWERS[tower],Vector3(-6,0,-8))
			a._fire(.1)
			check(a.projectiles.size()==(0 if tower==5 else 1),"whisk and bees target both kinds of fliers")
			a.projectiles.clear()
			a.erase(uid)
		a.enemies[thief].node.queue_free()
		a.enemies.clear()

func run():
	var a=preload("res://arena.gd").new()
	root.add_child(a)
	a.add_child(a.terrain)
	a.terrain.setup(870)
	a.is_host=true
	a.position.x=340.
	for kind in a.TOWERS.size():
		var uid=a.put(a.TOWERS[kind],Vector3(-6,0,-8))
		var tower=a.props[uid]
		if kind==0: a.apply_event(["boost",uid])
		var at=Vector3(1,4 if kind==2 else 0,-8)
		a.apply_event(["arrive",kind,2 if kind==2 else 0,at,100])
		var e=a.enemies[kind]
		var revision=a.dirt_revision
		a._fire(.1)
		check(a.projectiles.size()==1 and e.hp==100,"no instant damage")
		var flight=a.projectiles[0]
		a.age=flight.launch
		a.render(a.TowerArt.WINDUP,1)
		a._fly_projectiles()
		check_muzzle(a,tower,flight)
		a.age+=flight.duration*.5
		e.at.z+=.5
		a._fly_projectiles()
		check(flight.art.position.y>lerpf(flight.origin.y,e.at.y+1.,.5),"visible arc")
		check(e.hp==100 and e.slow==0. and revision==a.dirt_revision,"no effects before impact")
		if kind in [6,8,9]:
			a.apply_event(["arrive",100,0,e.at+Vector3.BACK*2.,100])
			a.apply_event(["arrive",101,0,e.at+Vector3.BACK*5.,100])
		a.erase(uid)
		a.age+=flight.duration*.5+.001
		a._fly_projectiles()
		check(a.projectiles.is_empty() and flight.art.is_queued_for_deletion(),"remove spent projectile")
		check(is_equal_approx(e.hp,100.-a.ATTACK[kind]*(1.55 if kind==0 else 1.)),"damage survives tower removal")
		check((e.slow>0)==(kind==1),"only jam slows enemies")
		check((a.dirt_revision>revision)==(kind==3),"only soda leaves a crater")
		check_effect(a,kind,e)
		for enemy in a.enemies.values(): enemy.node.queue_free()
		a.enemies.clear()
	check_build(a)
	check_air(a)
	a.free()
	print("TOWERS failures ",failures)
	quit(1 if failures else 0)
