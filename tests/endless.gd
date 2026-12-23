extends SceneTree
# Exercise wave advancement with the normal server and an isolated local profile.
var failures=0
var game

func _initialize():
	run.call_deferred()

func check(ok,message):
	if not ok:
		push_error(message)
		failures+=1

func run():
	var profile="user://endless-%d"%OS.get_process_id()
	if DirAccess.make_dir_absolute(profile)!=OK:
		quit(1)
		return
	game=preload("res://main.tscn").instantiate()
	game.profile_dir=profile
	root.add_child(game)
	game.set_physics_process(false)
	game.solo()
	var a=game.mine
	var p=a.roster[1]
	var save=game.save_path
	check(game.SaveGame.summary(save).wave==1,"First build phase saved")
	game._phase(5,false)
	a.waiting=0
	a.sent=1
	a.announce(["arrive",1,a.Thieves.KING,a.ground(0,-29),105])
	game.ready_for_wave()
	game._progress(.01)
	check(a.wave==6 and not game.building and a.cleared==4,"Early start while a boss is alive")
	check(a.fair.offers(p).is_empty(),"No early gift")
	a.weather.tick(17.)
	check(a.weather.night==1. and a.weather.rain==1. and a.weather.storm==1.,"Storm forces night and rain")
	var mill=a.put("muehle",a.ground(-6,-6),0.,1)
	a._hit(1,21,Vector3.ZERO,-1,p)
	a._hit(1,200,Vector3.ZERO,mill)
	game._progress(.01)
	check(a.cleared==5 and a.fair.offers(p).size()==3,"Defeating the old boss unlocks its reward")
	check(p.stats.kills==1 and p.stats.damage==105 and p.stats.tower_damage==84,"Overkill is excluded")
	game.sync.action(1,a.ground(8,3))
	check(p.stats.dug>0 and p.stats.dug==p.earth,"Personal excavation")
	p.cool=0.
	a.act(1,11,a.props[mill].at)
	check(p.stats.tower_damage==84,"A sold tower remains eligible for the record")
	a.age=302.6
	check(game.checkpoint(),"Manual save")
	game.leave()
	check(game.records.best("Solo").seconds==302,"Time recorded before leaving")
	game.continue_solo()
	a=game.mine
	p=a.roster[1]
	check(not game.building and a.wave==6 and a.cleared==5 and a.age==302.6,"Mid-wave resume")
	check(p.stats.kills==1 and p.stats.damage==105 and p.stats.tower=="Kernmühle","Restored personal tally")
	check(a.fair.offers(p).size()==3,"Choice still pending")
	game._phase(9,false)
	a.waiting=0
	a.sent=a.wave_size(9)
	game._progress(.01)
	check(game.state=="play" and game.building and a.wave==10,"No finish after nine waves")
	check(game.SaveGame.summary(save).wave==10,"Autosave at the next build phase")
	game.ready_for_wave()
	game._progress(.01)
	for i in 5: a._spawn()
	check(a.enemies.values().any(func(e): return e.kind==a.Thieves.BOSS),"Aunt Jam arrives in wave ten")
	a.hp=0
	game._progress(.01)
	check(game.state=="end" and not game.SaveGame.exists(save),"No continuing after a loss")
	var records=preload("res://records.gd").new()
	check(records.open(game.records.path)==OK,"Saved profile is readable")
	var best=records.best("Solo")
	check(best.wave==10 and best.cleared==9 and best.tower_damage==84 and best.dug>0,"Per-run bests")
	records.begin("Solo")
	check(not records.new_wave(10) and records.new_wave(11) and not records.new_wave(12),"One notification when beating the previous run")
	check(records.best("Koop").is_empty(),"Separate categories")
	records.begin("Koop")
	check(records.previous==0 and records.reached==10,"Experience counts across categories")
	game.leave()
	game.local_party()
	game.set_mode(true)
	game.launch()
	game._phase(10,false)
	for team in game.arenas:
		team.waiting=0
		team.sent=3
	var opponent=game.arenas[1]
	opponent.announce(["arrive",12,0,opponent.ground(0,-20),80])
	game._progress(.01)
	check(game.mine.cleared<10 and game.mine.wave==10,"Both teams must clear a wave")
	var tower=opponent.put("muehle",opponent.ground(6,-6),0.,-1)
	opponent._hit(12,40,Vector3.ZERO,tower)
	# The bot may have chosen the tower damage perk at the last milestone.
	var remaining=opponent.enemies[12].hp
	opponent._handover(-1,2,opponent.roster[-1].at)
	opponent._hit(12,40,Vector3.ZERO,tower)
	var stats=opponent.roster[2].stats
	check(stats.damage==remaining and stats.tower_damage==remaining and stats.kills==1,"Takeover excludes bot damage")
	game._progress(.01)
	check(game.mine.cleared==10 and opponent.cleared==10 and game.mine.wave==11,"Both teams advance")
	opponent.hp=0
	game._progress(.01)
	check(game.state=="end" and records.best("Solo").wave==10 and not game.SaveGame.exists(save),"Duel ends on the first broken bowl")
	check(game.records.best("Teamduell").cleared==10,"Duel record")
	game.leave()
	DirAccess.remove_absolute(game.records.path)
	DirAccess.remove_absolute(profile)
	await process_frame
	print("ENDLESS failures ",failures)
	quit(1 if failures else 0)
