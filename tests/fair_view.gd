extends SceneTree
# Exercise the real menus, both views and the keyboard path to a wave reward.
var game
var failures=0

func _initialize():
	run.call_deferred()

func check(ok,message):
	if not ok:
		push_error(message)
		failures+=1

func press(code):
	var k=InputEventKey.new()
	k.keycode=code
	k.physical_keycode=code
	k.pressed=true
	root.push_input(k,true)
	await process_frame
	k=k.duplicate()
	k.pressed=false
	root.push_input(k,true)
	await process_frame

func capture(title):
	for i in 12: await process_frame
	await RenderingServer.frame_post_draw
	var image=root.get_texture().get_image()
	check(image.save_png(ProjectSettings.globalize_path("res://../build/fair-"+title+".png"))==OK,title)

func run():
	game=preload("res://main.tscn").instantiate()
	root.add_child(game)
	TranslationServer.set_locale("de")
	game.ui.home()
	seed(8751)
	await capture("home")
	var ui=game.ui
	for b in ui.stack.find_children("*","Button",true,false):
		check(not b.text.contains("Endlos"),"No mode switch")
		if b.text=="Solo spielen": b.pressed.emit()
	check(game.state=="play","Direct solo start")
	var a=game.mine
	var p=a.roster[1]
	await press(KEY_G)
	check(game.shopping and game.paused and Input.mouse_mode==Input.MOUSE_MODE_VISIBLE,"Fitting room opens from first person")
	var shop=ui.market_view
	var age=a.age
	for i in [1,3,4]: shop.actions[i].pressed.emit()
	await capture("market")
	check(ui.root.get_global_rect().encloses(shop.get_global_rect()),"Fitting room fits in the play area")
	check(a.age==age and p.worn==Vector3i(2,4,5),"Solo game paused while shopping")
	check(shop.hero.get_node("Oberkoerper/Werkzeug/HandR/Minigun").visible,"Minigun in preview")
	for i in [0,2]: shop.actions[i].pressed.emit()
	for i in [5,6,7]:
		var hover=InputEventMouseMotion.new()
		hover.position=shop.actions[i].get_global_rect().get_center()
		hover.global_position=hover.position
		root.push_input(hover,true)
		await capture(a.fair.ITEMS[i])
		check(not (p.owned & (1<<i)) and p.worn.z==5 and shop.fitted.z==i+1,"Preview without purchase")
		check(shop.hero.get_node("Oberkoerper/Werkzeug/HandR/"+a.fair.ITEMS[i]).visible,"Preview mesh")
	shop._try_on(-1)
	shop.actions[4].pressed.emit()
	check(p.worn.z==0 and shop.hero.get_node("Oberkoerper/Werkzeug/HandR/Kirsche").visible,"Switch back to cherry pistol")
	await press(KEY_G)
	check(not game.paused and Input.mouse_mode==Input.MOUSE_MODE_CAPTURED,"Return to first person")
	await press(KEY_V)
	game.set_physics_process(false)
	game.start_wave(5)
	a.announce(["arrive",500,10,a.ground(1,-9),1800])
	a.enemies[500].stage=2
	a.guard.rage=78.
	await capture("boss")
	check(ui.boss_bar.text.contains("Phase 3"),"Current boss phase")
	a._hit(500,2000,Vector3.ZERO)
	game._cleared(5)
	game.start_wave(6)
	await capture("gifts")
	check(ui.gift_row.visible and ui.gift_row.get_child_count()==3,"Three milestone gifts")
	await press(KEY_F2)
	check(p.next_bonus==10 and not ui.gift_row.visible,"Select one bonus")
	for i in 3:
		var id=a.next_uid
		a.announce(["put",a.TOWERS[i],a.ground(4,6.+i*3.),1,id])
		a.announce(["boost",id])
		a.announce(["boost",id,2])
		a.announce(["arrive",501+i,0,a.ground(3,-10),30+i])
		a._hit(501+i,100,Vector3.ZERO,id)
	a.hp=0
	game._progress(.01)
	await capture("result")
	game.leave()
	await process_frame
	print("FAIR_VIEW failures ",failures)
	if failures: quit(1)
	else: game.close_game()
