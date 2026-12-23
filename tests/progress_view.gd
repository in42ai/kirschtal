extends SceneTree
# Drive a private profile through the actual menu, including a mid-wave save.
var game
var failures=0

func _initialize():
	run.call_deferred()

func check(ok,message):
	if not ok:
		push_error(message)
		failures+=1

func press(text):
	for b in game.ui.stack.find_children("*","Button",true,false):
		if b.text==tr(text):
			b.pressed.emit()
			return
	check(false,"Missing action "+text)

func escape():
	var event=InputEventKey.new()
	event.physical_keycode=KEY_ESCAPE
	event.keycode=KEY_ESCAPE
	for down in [true,false]:
		event.pressed=down
		root.push_input(event,true)

func capture(name):
	for i in 12: await process_frame
	# A hidden test window may not receive automatic draws on macOS.
	RenderingServer.force_draw(false)
	var screen=root.get_texture().get_image()
	check(screen.save_png(ProjectSettings.globalize_path("res://../build/progress-"+name+".png"))==OK,name)
	if game.state!="play" or game.paused:
		check(game.ui.root.get_global_rect().encloses(game.ui.stack.get_parent().get_global_rect()),"Menu fits ("+name+")")

func run():
	var profile="user://progress-%d"%OS.get_process_id()
	if DirAccess.make_dir_absolute(profile)!=OK:
		quit(1)
		return
	game=preload("res://main.tscn").instantiate()
	game.profile_dir=profile
	root.add_child(game)
	TranslationServer.set_locale("de")
	game.ui.home()
	seed(8751)
	press("Solo spielen")
	var a=game.mine
	var p=a.roster[1]
	var at=a.ground(4,-6)
	game.sync.action(3,at)
	var uid=a.tower_at(at)
	a.sculpt(p,a.ground(8,3),a.DIG,false)
	a.age=641.
	game._phase(10,false)
	a.announce(["arrive",7000,0,a.ground(1,-10),44])
	a._hit(7000,50,at,uid)
	game.ui.wave_banner.hide()
	game._cleared(10)
	game.start_wave(11)
	await capture("bronze")
	game.ready_for_wave()
	for i in 18: await physics_frame
	escape()
	check(game.paused,"Pause")
	var time=a.age
	await capture("pause")
	press("Speichern und zurück")
	game.queue_free()
	await process_frame
	game=preload("res://main.tscn").instantiate()
	game.profile_dir=profile
	root.add_child(game)
	TranslationServer.set_locale("de")
	game.ui.home()
	check(game.records.best("Solo").wave==11,"Records survive a restart")
	await capture("home")
	press("Neue Solopartie")
	press("Zurück")
	press("Rekorde")
	await capture("best")
	press("Koop")
	await capture("empty")
	press("Zurück")
	press(tr("Fortsetzen   ·   Welle %d")%11)
	check(game.state=="play" and not game.paused and not game.building,"Resumed from home")
	check(game.mine.age==time and game.mine.props.has(uid) and game.mine.wave==11,"Progress restored")
	await capture("resumed")
	game.mine.hp=0
	await physics_frame
	await capture("end")
	press("Hauptmenü")
	check(not game.SaveGame.exists(game.save_path),"Loss cleared the save")
	press("Solo spielen")
	check(game.mine.wave==1 and [3,4,5,6].all(func(tool): return game.camera.opens(tool)==0),"Every tower at once with an earlier record")
	check(not game.ui.wave_banner.visible,"No introduction with an earlier record")
	game.leave()
	check(game.SaveGame.clear(game.save_path)==OK,"Remove the new game")
	TranslationServer.set_locale("en")
	game.ui.home()
	press("Rekorde")
	await capture("best-en")
	DirAccess.remove_absolute(game.records.path)
	DirAccess.remove_absolute(profile)
	print("PROGRESS_VIEW failures ",failures)
	if failures: quit(1)
	else: game.close_game()
