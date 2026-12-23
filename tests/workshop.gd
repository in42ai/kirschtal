extends SceneTree
# Drive the shop at a real tower with both views. The host still checks every purchase.
var game
var failures=0

func _initialize():
	run.call_deferred()

func check(ok,message):
	if not ok:
		push_error(message)
		failures+=1

func key(code):
	var k=InputEventKey.new()
	k.physical_keycode=code
	k.keycode=code
	for down in [true,false]:
		k.pressed=down
		root.push_input(k,true)

func point(pos):
	var move=InputEventMouseMotion.new()
	move.position=pos
	move.global_position=pos
	root.push_input(move,true)

func click(pos,button=MOUSE_BUTTON_LEFT):
	point(pos)
	for down in [true,false]:
		var event=InputEventMouseButton.new()
		event.button_index=button
		event.position=pos
		event.global_position=pos
		event.pressed=down
		root.push_input(event,true)

func center(node):
	return node.get_global_rect().get_center()

func frames(count=16):
	for i in count: await physics_frame

func capture(title):
	await RenderingServer.frame_post_draw
	var image=root.get_texture().get_image()
	check(image.save_png(ProjectSettings.globalize_path("res://../build/workshop-"+title+".png"))==OK,title)

func run():
	game=preload("res://main.tscn").instantiate()
	root.add_child(game)
	TranslationServer.set_locale("de")
	seed(8751)
	game.solo()
	var ui=game.ui
	var dir=game.camera
	var a=game.mine
	var p=dir.player
	var at=a.ground(4,-6)
	a._place_player(p,at+Vector3.BACK*3.6)
	game.sync.action(3,at)
	var uid=a.tower_at(at)
	check(uid>=0,"Placed mill")
	var tower=a.props[uid]
	dir.yaw=0.
	dir.pitch=-.05
	await frames()
	await capture("hint")
	check(ui.tower_prompt.visible,"In reach and looking at a tower")
	key(KEY_E)
	await frames()
	check(ui.workshop!=null and Input.mouse_mode==Input.MOUSE_MODE_VISIBLE,"E opens menu")
	var menu=ui.workshop
	await capture("first")
	click(center(menu.choices[0]))
	await frames()
	check(tower.level==2 and menu.choices.size()==2 and p.gold==60,"First upgrade opens permanent choices")
	for i in 2:
		point(center(menu.choices[i]))
		await frames()
		check(menu.preview.branch==i+1 and tower.branch==0,"Hover previews without spending")
		await capture("path"+str(i))
	click(center(menu.choices[1]))
	await frames()
	check(tower.level==3 and tower.kind=="bienenstock" and p.gold==20,"Choose hive")
	check(menu.choices[0].disabled,"Cannot buy unfunded upgrades")
	key(KEY_E)
	check(ui.workshop==null and Input.mouse_mode==Input.MOUSE_MODE_CAPTURED,"E returns to player")
	key(KEY_V)
	await frames()
	key(KEY_1)
	var pulse=p.pulse
	var pixel=dir.unproject_position(a.to_global(at+Vector3.UP))
	click(pixel)
	await frames()
	check(ui.workshop!=null and p.pulse==pulse,"Map inspects without firing")
	menu=ui.workshop
	a._damage(uid,40,at)
	await frames()
	click(center(menu.repair))
	await frames()
	check(tower.hp==tower.maxhp and p.gold==17,"Repair at half price while the barn stands")
	p.gold+=80
	await frames()
	for i in 2:
		click(center(menu.choices[0]))
		await frames()
	check(tower.level==5 and menu.choices.is_empty() and p.gold==17,"Maximum level")
	await capture("gold")
	key(KEY_ESCAPE)
	check(not game.paused and not ui.workshop and Input.mouse_mode==Input.MOUSE_MODE_VISIBLE,"Esc returns to map")
	click(pixel)
	await frames()
	click(center(ui.workshop.sell))
	await frames()
	check(not ui.workshop and not a.props.has(uid) and p.gold==137,"Sell closes menu and credits all levels")
	key(KEY_2)
	var brush=dir.unproject_position(a.to_global(a.ground(7,-3)))
	var old=a.dirt_revision
	click(brush)
	await frames(24)
	check(a.dirt_revision>old and p.earth>0,"Left shovel digs")
	var earth=p.earth
	click(brush,MOUSE_BUTTON_RIGHT)
	await frames(24)
	check(p.earth<earth and dir.shortcut()==1,"Right shovel fills in one press")
	key(KEY_1)
	var target=dir.unproject_position(a.to_global(a.ground(-4,-9)))
	click(target,MOUSE_BUTTON_RIGHT)
	await frames(5)
	check(a.fruit.eggs.size()==1 and ui.egg_time.visible,"Right button throws an egg")
	click(target,MOUSE_BUTTON_RIGHT)
	await frames(4)
	check(a.fruit.eggs.size()==1,"Egg cooldown")
	click(target)
	await frames(6)
	check(p.pulse!=pulse and p.slot==0,"Left button fires during egg cooldown")
	print("WORKSHOP failures ",failures)
	if failures: quit(1)
	else: game.close_game()
