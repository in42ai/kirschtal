extends SceneTree
## Run with --headless --fixed-fps 60 or with --resolution 1920x1080 for the display measurement.

var failures=0

func _initialize():
	run.call_deferred()

func check(ok,label):
	if not ok:
		printerr("FAIL  ",label)
		failures+=1

func ticks(n):
	for i in n: await physics_frame

func run():
	root.content_scale_size=Vector2i(1920,1080)
	root.content_scale_mode=Window.CONTENT_SCALE_MODE_VIEWPORT
	var game=preload("res://main.tscn").instantiate()
	root.add_child(game)
	seed(43)
	game.solo()
	game.set_physics_process(false)
	game.set_process(false)
	var a=game.mine
	if not game.has_display:
		# Exercise the local effects in the second team's translated arena.
		a.position.x=340
		a.blood=false
		a.show_visuals=true
		a.birds.setup()
	else:
		game.camera.toggle()
		game.camera.distance=58
		game.camera.focus=Vector3(0,0,-6)
		game.camera.update(0.)
		game.ui.hide()
	a.blood=true
	await ticks(3)
	var burst=a.birds.burst
	a.announce(["pop",0,a.birds.positions[0]])
	a.announce(["arrive",0,0,a.ground(8,6),40])
	a.announce(["defeat",0])
	var remains=burst.remains
	var bodies=remains.bodies
	check(bodies.get_child_count()==5,"two wings and three model pieces")
	var wing=a.birds.flock[0].get_child(0).mesh
	var leg=burst.pieces[0][0]
	var mesh=bodies.get_child(2).art.mesh
	check(bodies.get_child(0).art.mesh.get_aabb().end.x>wing.get_aabb().end.x+.15,"left wing joint points inward")
	check(mesh.get_aabb().end.y>leg.get_aabb().end.y+.15,"leg joint points up")
	check(bodies.get_child(4).art.mesh==burst.pieces[0][2],"no bone in the tool")
	var base=a.ground(8,0)
	for height in [.5,1.3]:
		remains.toss(mesh,base+Vector3.UP*height,Vector3.ZERO)
	var lower=bodies.get_child(-2)
	var upper=bodies.get_child(-1)
	var foot=a.ground(-6,0)
	remains.toss(mesh,foot+Vector3.UP*.5,Vector3.ZERO)
	var kick=bodies.get_child(-1)
	await ticks(255)
	check(bodies.get_child_count()==8 and burst.effects.get_child_count()==0,"remains outlive particles")
	check(lower.freeze and upper.freeze and upper.position.y-lower.position.y>.38,"two resting colliders stack")
	var player=a.roster[1]
	player.at=foot-Vector3.RIGHT*.5
	await ticks(4)
	player.at=foot-Vector3.RIGHT*.2
	await ticks(5)
	check(not kick.freeze and kick.linear_velocity.x>1.,"kick in walking direction")
	a.announce(["earth",base,1.9,false])
	await ticks(65)
	check(lower.position.y<base.y-.8 and upper.position.y<base.y-.45,"digging releases a stack")
	check(kick.marks<3,"rolling leaves a smear")
	a.announce(["blast",lower.position,1.2])
	await ticks(4)
	check(lower.linear_velocity.y>1. and not lower.freeze,"blast launches the pile")
	check(kick.linear_velocity.y<1.,"blast stays local")
	var rng=RandomNumberGenerator.new()
	rng.seed=1234
	# Exercise the exact meshes used by each burst, including articulated paws.
	var first_fragment=bodies.get_child_count()
	for kind in a.THIEVES.size(): burst.defeat(a,base,kind,true)
	for i in [1,2,4]: a.birds.pop(i,a.birds.positions[i],true)
	for kind in burst.ANIMAL_PARTS:
		var actor=a.model(kind)
		var before=bodies.get_child_count()
		burst.animal(a,base+Vector3.UP,kind,actor,true)
		check(bodies.get_child_count()-before in [3,4],kind+" fragment budget")
		if kind=="hase":
			var thigh=actor.get_node("HinterbeinL")
			check(burst.pieces[kind][0].get_aabb().position.y<thigh.get_aabb().position.y-.05,"paw stays attached")
		actor.free()
	var models=[]
	for i in range(first_fragment,bodies.get_child_count()):
		var part=bodies.get_child(i).art.mesh
		check(part.get_surface_count()==1,"one surface per fragment")
		models.append(part)
	check(models[0]==mesh,"decorated meshes are reused")
	var space=a.get_world_3d().direct_space_state
	for i in remains.LIMIT:
		var at=a.ground(rng.randf_range(-20,20),rng.randf_range(-23,9))
		var pos=a.to_global(at)
		var surface=space.intersect_ray(PhysicsRayQueryParameters3D.create(pos+Vector3.UP*30.,pos-Vector3.UP,1))
		if surface: at=a.to_local(surface.position)
		var motion=Vector3(rng.randf_range(-3,3),rng.randf_range(1,5),rng.randf_range(-3,3))
		remains.toss(models[i%models.size()],at+Vector3.UP*rng.randf_range(1.3,4.),motion)
		if i%32==31: await physics_frame
	await ticks(330)
	var frozen=0
	for piece in bodies.get_children():
		if piece.freeze: frozen+=1
	print("REMAINS ",bodies.get_child_count()," frozen ",frozen)
	check(frozen>remains.LIMIT*.9,"most parts rest")
	for i in remains.LIMIT-bodies.get_child_count():
		remains.toss(mesh,a.ground(i%12-6,9+i/12)+Vector3.UP*2.,Vector3.UP)
	var first=bodies.get_child(0)
	var old_art=first.art
	var second=bodies.get_child(1)
	remains.toss(mesh,base+Vector3.UP*3.,Vector3.UP)
	check(bodies.get_child_count()==4096 and not is_instance_valid(first) and bodies.get_child(0)==second,"FIFO limit")
	await ticks(36)
	check(is_instance_valid(old_art) and old_art.scale.x<.99 and old_art.scale.x>.01,"gradual cleanup")
	await ticks(65)
	check(not is_instance_valid(old_art),"old art removed")
	if game.has_display:
		for i in 150:
			var at=a.ground(rng.randf_range(-28,28),rng.randf_range(-40,-20))
			a.announce(["arrive",i,i%4,at,100])
		game.set_physics_process(true)
		game.set_process(true)
		for i in 30: await process_frame
		var times=[]
		var start=Time.get_ticks_usec()
		var prev=start
		for i in 180:
			await process_frame
			var now=Time.get_ticks_usec()
			times.append((now-prev)*.001)
			prev=now
		times.sort()
		print("DISPLAY ",root.get_texture().get_size()," bodies ",bodies.get_child_count()," enemies ",a.enemies.size()," FPS %.1f p95 %.2f ms"%[180000000./(prev-start),times[170]])
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(ProjectSettings.globalize_path("res://../build/teile-lasttest.png"))
	a.blood=false
	await ticks(3)
	check(not is_instance_valid(remains) and not burst.remains,"toggle releases model parts")
	a.birds.pop(3,a.birds.positions[3],false)
	var rabbit=a.model("hase")
	burst.animal(a,base,"hase",rabbit,false)
	rabbit.free()
	var plain=burst.effects.get_child(-1).get_child(0).get_child(0).mesh
	check(plain==burst.pieces["hase"][0],"disabled blood uses unmodified limbs")
	check(not burst.remains,"no persistent remains when disabled")
	print("REMAINS failures ",failures)
	if failures: quit(1)
	else: game.close_game()
