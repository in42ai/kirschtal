extends SceneTree
## Deterministic encounter for first-person visuals and input, including a group on the lane.

var game
var a
var cam
var p
var uid=100

func _initialize():
	run.call_deferred()

func frames(n):
	for i in n: await physics_frame

func capture(title):
	await RenderingServer.frame_post_draw
	var image=root.get_texture().get_image()
	var path=ProjectSettings.globalize_path("res://../build/ernte-"+title+".png")
	if image.save_png(path)!=OK: quit(1)

func check(ok,label):
	if not ok:
		push_error(label)
		quit(1)
	return ok

func mouse(down,button=MOUSE_BUTTON_LEFT):
	var event=InputEventMouseButton.new()
	event.pressed=down
	event.button_mask=(MOUSE_BUTTON_MASK_LEFT if button==MOUSE_BUTTON_LEFT else MOUSE_BUTTON_MASK_RIGHT) if down else 0
	event.button_index=button
	event.position=root.get_visible_rect().size*.5
	Input.parse_input_event(event)

func look(at,factor=1.):
	var dir=(p.at+a.fruit.EYE).direction_to(at)
	cam.yaw=lerp_angle(cam.yaw,atan2(-dir.x,-dir.z),factor)
	cam.pitch=lerpf(cam.pitch,asin(dir.y),factor)

func move(x,z):
	p.at=a.ground(x,z)
	p.body.position=p.at
	p.body.velocity=Vector3.ZERO

func spawn(x,z):
	uid+=1
	a.announce(["arrive",uid,0,a.ground(x,z),48])
	return uid

func run():
	game=preload("res://main.tscn").instantiate()
	root.add_child(game)
	seed(8751)
	game.solo()
	a=game.mine
	p=a.roster[1]
	cam=game.camera
	a.blood=false
	await frames(36)
	await capture("kirsche")
	for i in 49:
		cam.pitch=lerpf(-.16,-1.47,smoothstep(0.,48.,i))
		await physics_frame
	await frames(28)
	await capture("stiefel")
	for i in 68:
		look(a.birds.positions[0],smoothstep(0.,64.,i)*.16)
		await physics_frame
	look(a.birds.positions[0])
	mouse(true)
	await frames(4)
	mouse(false)
	await frames(11)
	if not check(a.birds.away.has(0),"bird not hit"): return
	await capture("feuerwerk")
	await frames(55)
	move(0,-3.3)
	game.ready_for_wave()
	await frames(2)
	a.time_to_spawn=25.
	var row=[spawn(-2.2,-11),spawn(0,-12),spawn(2.2,-11)]
	look(a.enemies[row[0]].at+Vector3.UP)
	await frames(29)
	mouse(true)
	for i in 150:
		var nearest=-1
		var distance=INF
		for id in row:
			if not a.enemies.has(id): continue
			var d=a.enemies[id].at.distance_squared_to(p.at)
			if d<distance:
				distance=d
				nearest=id
		if nearest<0: break
		look(a.enemies[nearest].at+Vector3.UP,.27)
		await physics_frame
		if i==16: await capture("schuss")
	mouse(false)
	if not check(a.defeats==3,"continuous fire missed"): return
	await frames(42)
	look(a.ground(0,-11))
	for i in 5: spawn((i-2)*1.12,-15.-absf(i-2)*.34)
	await frames(78)
	mouse(true,MOUSE_BUTTON_RIGHT)
	await frames(4)
	mouse(false,MOUSE_BUTTON_RIGHT)
	await frames(22)
	await capture("flug")
	await frames(29)
	await capture("eigelb")
	await frames(66)
	if not check(a.defeats>=6 and a.fruit.eggs.is_empty() and a.dirt_revision>0,"egg did not hit group"): return
	# Local visual setting only. Leave the user's saved preference unchanged.
	a.blood=true
	game.ui.note("Blutmodus an")
	# Land beside the column. A direct hit on a head bursts in mid-air.
	for i in 6: spawn(1.45+(i%3)*.65,-13.-(i/3)*1.32)
	await frames(42)
	look(a.ground(-1.1,-10))
	mouse(true,MOUSE_BUTTON_RIGHT)
	await frames(4)
	mouse(false,MOUSE_BUTTON_RIGHT)
	for i in 120:
		if a.fruit.eggs.is_empty(): break
		await physics_frame
	if not check(a.fruit.eggs.is_empty(),"egg did not explode on impact"): return
	await frames(9)
	await capture("treffer")
	var crater_hits=0
	for batch in a.pools.drops.pending.values():
		for drop in batch:
			if drop.y<-.3: crater_hits+=1
	if not check(crater_hits>0,"drops miss the crater made by the same egg"): return
	await frames(78)
	if not check(not a.pools.depth.is_empty(),"no liquid after group defeat"): return
	var eye=Camera3D.new()
	a.add_child(eye)
	cam.hide()
	game.ui.hide()
	eye.current=true
	eye.fov=52
	var at=Vector3(0,-.12,-9.6)
	for i in 195:
		var offset=Vector3(2.4,3.8,5.1).rotated(Vector3.UP,i*.003)
		eye.position=at+offset
		eye.look_at(at)
		await physics_frame
		if i==115: await capture("lache")
	a.blood=false
	if not check(a.pools==null,"disable liquid"): return
	# A quick map click must survive the mouse release before the next tick.
	game.ui.show()
	cam.show()
	cam.current=true
	cam.toggle()
	await frames(5)
	var spot=a.ground(8.,-6.)
	var cursor=cam.unproject_position(a.to_global(spot))
	var launched=a.fruit.serial
	for down in [true,false]:
		var event=InputEventMouseButton.new()
		event.button_index=MOUSE_BUTTON_RIGHT
		event.position=cursor
		event.global_position=cursor
		event.pressed=down
		root.push_input(event,true)
	await frames(20)
	if not check(a.fruit.serial==launched+1 and p.slot==0,"right click on map"): return
	await capture("wurf")
	await frames(55)
	if not check(a.ground(spot.x,spot.z).y<spot.y-.45,"egg missed map cursor"): return
	print("FRUIT_VIEW_OK ",a.defeats)
	game.close_game()
