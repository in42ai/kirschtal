extends SceneTree

var game
func _initialize():
	call_deferred("run")

func capture(title):
	for i in 12: await process_frame
	await RenderingServer.frame_post_draw
	var image=root.get_texture().get_image()
	var path=ProjectSettings.globalize_path("res://../build/"+title+".png")
	if image.save_png(path)!=OK: quit(1)
	print(title," ",image.get_size())

func key(code):
	var k=InputEventKey.new()
	k.keycode=code
	k.physical_keycode=code
	k.pressed=true
	root.push_input(k,true)
	await physics_frame
	k=k.duplicate()
	k.pressed=false
	root.push_input(k,true)
	await physics_frame

func viewpoint(at,target):
	var p=game.camera.player
	p.body.position=at-Vector3.UP*1.56
	p.body.velocity=Vector3.ZERO
	p.at=p.body.position
	var dir=at.direction_to(target)
	game.camera.yaw=atan2(-dir.x,-dir.z)
	game.camera.pitch=asin(dir.y)
	game.camera.update(0.)

func run():
	game=load("res://main.tscn").instantiate()
	root.add_child(game)
	await capture("heimecke")
	seed(8751)
	for b in game.ui.stack.find_children("*","Button",true,false):
		if b.text==tr("Solo spielen"): b.pressed.emit()
	await capture("ego")
	await key(KEY_V)
	game.camera.distance=68
	await capture("bauen")
	await key(KEY_4)
	await physics_frame
	var at=game.mine.ground(-6,-6)
	game.sync.action(game.camera.slot,at)
	if game.camera.player.gold!=100:
		printerr("Tower not bought. Selected ",game.camera.slot," reason ",game.mine.can_build(1,3,at)," cooldown ",game.camera.player.cool)
		quit(1)
		return
	await key(KEY_ENTER)
	for i in 30: await physics_frame
	if game.building or not game.camera.overhead:
		printerr("Input events missing · building ",game.building," overhead ",game.camera.overhead)
		quit(1)
		return
	await capture("welle")
	await key(KEY_V)
	await key(KEY_1)
	game.set_physics_process(false)
	game.ui.timer=0.
	game.ui.status.hide()
	viewpoint(Vector3(21,8.2,46),Vector3(36,.4,29))
	await capture("see")
	viewpoint(Vector3(36,1.8,36),Vector3(47,2.,27))
	await capture("muehlbach")
	viewpoint(Vector3(102,1.85,34),Vector3(112,3,32))
	await capture("quelle")
	viewpoint(Vector3(19,-3.15,32),Vector3(28,-3.45,34))
	await capture("tauchen")
	if not game.camera.submerged:
		quit(1)
		return
	viewpoint(Vector3(-16,11,-4),Vector3(-36,3.2,-8))
	await capture("dorf")
	await key(KEY_ESCAPE)
	if not game.paused:
		quit(1)
		return
	await key(KEY_ESCAPE)
	game._finish([[0,27]])
	for i in 45: await physics_frame
	await capture("niederlage")
	game.replay()
	game.start_wave(9)
	var defeated=0
	for number in range(1,10): defeated+=game.mine.wave_size(number)
	game._finish([[600,defeated]])
	for i in 45: await physics_frame
	await capture("sieg")
	game.leave()
	for b in game.ui.stack.find_children("*","Button",true,false):
		if b.text==tr("Beenden"):
			b.pressed.emit()
			return
	quit(1)
