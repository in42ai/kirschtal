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
			mount=mount.get_node("Trommel" if tower.branch else "Muehlrad")
			tip.z=.69 if tower.branch else .197
		1,2: return
		3:
			if tower.branch:
				mount=mount.get_node("Granate")
				tip.z=.58
			else: tip=Vector3(0,1.046,1.024)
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

func check_effect(a,kind,e,level,damage):
	var moves=a._tower_effects(e.uid,0.)
	if kind in [3,7,8,9]:
		check(moves and e.flight.y>0.,"launch needs physics even when slipping")
	if kind in [6,8,9] or (kind in [4,5] and level>=4):
		var near=a.enemies[100]
		check(near.hp==e.hp and a.enemies[101].hp==e.full,"group effect has a limited radius")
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
		check(e.hp==e.full-damage,"fire waits for the first half-second")
		a.age+=.02
		a._tower_effects(e.uid,.02)
		check(e.hp==e.full-damage*1.5,"fire ticks every half-second")
	a.age+=5.1
	check(a._tower_effects(e.uid,5.1) and e.coating.is_empty(),"stuns and fire expire")
	check(not (e.node.has_node("Frost") or e.node.has_node("Glut")),"remove expired visual effects")
	if kind==6: check(e.hp==e.full-damage*(1.+level),"all fire pulses survive a long frame")

func command(a,slot,at,player=1):
	a.roster[player].cool=0.
	a.act(player,slot,at)

func check_build(a):
	a._add_player(1,false,0,Vector3(0,0,5))
	a._add_player(2,false,1,Vector3(0,0,10))
	var player=a.roster[1]
	var at=a.ground(-6,-8)
	check(a.TOWER_ACTIONS==[3,4,5,6],"only four build actions")
	for base in 4:
		for branch in [1,2]:
			var action=a.TOWER_ACTIONS[base]
			var price=a.COST[base]
			player.slot=action
			player.gold=price-1
			check(a.can_build(1,action,at)=="Zu wenige Festmarken","placement requires enough tokens")
			player.gold=price*2
			command(a,action,at)
			var id=a.tower_at(at)
			check(id>=0 and a.props[id].tower==base and player.gold==price,"build "+a.TOWERS[base])
			if id<0: continue
			var p=a.props[id]
			for invalid in [13,14,15]:
				command(a,invalid,at)
				check(p.level==1 and player.gold==price,"no early branch, no repair at full health")
			command(a,10,at,2)
			check(p.level==1,"only the owner can upgrade")
			command(a,10,at)
			check(p.level==2 and player.gold==0 and p.art.has_node("Panzer"),"reinforce "+p.kind)
			command(a,12+branch,at)
			check(p.level==2,"no branch on credit")
			player.gold=price*3
			command(a,10,at)
			check(p.level==2 and player.gold==price*3,"branching always requires a choice")
			a.apply_event(["arrive",500,0,at+Vector3.RIGHT*3.,20])
			a._hit(500,35,at,id)
			var preview=a.Towers.next(p,branch)
			command(a,12+branch,at)
			check(p.branch==branch and p.kind==preview.kind and p.level==3,"branch matches preview")
			check(a.Towers.name_of(p)==a.Towers.name_of(a.tower_results[id]) and a.tower_results[id].kills==1,"retain stats under new tower name")
			command(a,15-branch,at)
			check(p.branch==branch and player.gold==price*2,"no switching branches")
			for level in [4,5]:
				var last=a.Towers.damage(p)
				command(a,10,at)
				check(p.level==level and p.art.has_node("Triebwerk") and a.Towers.damage(p)>last,"specialty upgrades")
			check(p.art.has_node("Krone") and player.gold==0,"maxed out")
			a._damage(id,64,at)
			command(a,15,at)
			check(p.hp==p.maxhp-64,"no repair on credit")
			player.gold=price*2
			var repair=a.Towers.repair_cost(p)
			command(a,15,at)
			check(p.hp==p.maxhp and player.gold==price*2-repair and repair>0,"repair")
			var wallet=player.gold
			command(a,10,at)
			check(p.level==5 and player.gold==wallet,"no upgrades past level five")
			command(a,11,at,2)
			check(a.props.has(id),"only the owner can sell")
			command(a,11,at)
			check(not a.props.has(id) and player.gold==wallet+price*3,"refund excludes repair")

func deploy(a,base,branch,level):
	var uid=a.put(a.TOWERS[base],Vector3(-6,0,-8))
	for step in range(2,level+1): a.apply_event(["boost",uid,branch if step==3 else 0])
	return uid

func check_air(a):
	a.show_visuals=false
	a.wave=a.FIRST_GLIDER
	for thief in [2,9]:
		a.apply_event(["arrive",thief,thief,Vector3(1,4,-8),100])
		for path in [[2,0],[0,2],[2,1],[2,2],[1,1]]:
			var uid=deploy(a,path[0],path[1],3 if path[1] else 1)
			a._fire(.1)
			check(a.projectiles.size()==(0 if path[0]==1 else 1),"both whisk branches and bees retain air defense")
			check(a.unguarded_sky()==(path[0]==1),"air defense warning follows specialization")
			if path[0]!=1:
				var flying=a.enemies[thief]
				var hp=flying.hp
				a.age+=2.
				a._fly_projectiles()
				check(flying.hp<hp,"the selected air target actually takes damage")
				flying.hp=flying.full
				a.apply_event(["grounded",thief,flying.at])
				a.apply_event(["arrive",30,0,Vector3(-3,0,-8),100])
				a._fire(3.)
				check(a.projectiles[0].target==thief,"prioritize flight over closer ground targets")
				a.enemies[30].node.queue_free()
				a.enemies.erase(30)
			a.projectiles.clear()
			a.erase(uid)
		a.enemies[thief].node.queue_free()
		a.enemies.clear()

func check_shot(a,base,branch,level):
	var uid=deploy(a,base,branch,level)
	var tower=a.props[uid]
	var kind=tower.tower
	var at=Vector3(1,4 if kind==2 else 0,-8)
	a.apply_event(["arrive",kind,2 if kind==2 else 0,at,400])
	var e=a.enemies[kind]
	var revision=a.dirt_revision
	a._fire(.1)
	check(a.projectiles.size()==1 and e.hp==400,"no instant damage")
	var flight=a.projectiles[0]
	a.age=flight.launch
	a.render(a.TowerArt.WINDUP,1)
	a._fly_projectiles()
	check_muzzle(a,tower,flight)
	a.age+=flight.duration*.5
	e.at.z+=.5
	a._fly_projectiles()
	check(flight.art.position.y>lerpf(flight.origin.y,e.at.y+1.,.5),"visible arc")
	check(e.hp==400 and e.slow==0. and revision==a.dirt_revision,"no effects before impact")
	if kind in [4,5,6,8,9]:
		a.apply_event(["arrive",100,0,e.at+Vector3.BACK*2.,400])
		a.apply_event(["arrive",101,0,e.at+Vector3.BACK*5.,400])
	var damage=a.Towers.damage(tower)
	if level<=2: check(is_equal_approx(damage,a.Towers.ATTACK[kind]*(1.55 if level==2 else 1.)),"original base damage")
	a.erase(uid)
	a.age+=flight.duration*.5+.001
	a._fly_projectiles()
	check(a.projectiles.is_empty() and flight.art.is_queued_for_deletion(),"remove spent projectile")
	check(is_equal_approx(e.hp,400.-damage),"damage survives tower removal")
	check((e.slow>0)==(kind==1),"only jam slows enemies")
	check((a.dirt_revision>revision)==(kind==3),"only soda leaves a crater")
	check_effect(a,kind,e,level,damage)
	for enemy in a.enemies.values(): enemy.node.queue_free()
	a.enemies.clear()

func run():
	var a=preload("res://arena.gd").new()
	root.add_child(a)
	a.add_child(a.terrain)
	a.terrain.setup(870)
	a.is_host=true
	a.position.x=340.
	for base in 4:
		for level in [1,2]: check_shot(a,base,0,level)
		for branch in [1,2]:
			for level in [3,4,5]: check_shot(a,base,branch,level)
	check_build(a)
	check_air(a)
	a.free()
	print("TOWERS failures ",failures)
	quit(1 if failures else 0)
