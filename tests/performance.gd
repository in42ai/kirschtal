extends SceneTree

func _initialize():
	call_deferred("run")

func run():
	root.content_scale_size=Vector2i(1920,1080)
	root.content_scale_mode=Window.CONTENT_SCALE_MODE_VIEWPORT
	var game=preload("res://main.tscn").instantiate()
	root.add_child(game)
	await process_frame
	seed(43)
	game.solo()
	var a=game.mine
	a.blood=true
	var dir=game.camera
	dir.toggle()
	dir.distance=65
	dir.focus=Vector3(0,0,-12)
	var rng=RandomNumberGenerator.new()
	rng.seed=1234
	for i in 150:
		var pos=a.ground(rng.randf_range(-32,32),rng.randf_range(-37,-6))
		if i%4==2: pos.y+=4
		a.announce(["arrive",i,i%4,pos,100])
	for i in 90: await process_frame
	var times=[]
	var edits=[]
	var start=Time.get_ticks_usec()
	var prev=start
	for frame in 600:
		if frame%10==0:
			var at=a.ground(rng.randf_range(-18,18),rng.randf_range(-28,-7))
			a.announce(["arrive",150,0,at,48])
			a.announce(["defeat",150])
		if frame==135:
			# Fully break the arch while the 150 enemies and both roads are visible.
			a._damage(a.bridge_id,120,Vector3(0,9,-30))
			print("COLLAPSE ",a.debris.moving.size()," bridge fragments")
		if frame%15==0:
			var begin=Time.get_ticks_usec()
			a.announce(["earth",a.ground(rng.randf_range(-44,44),rng.randf_range(7,25)),1.6,false])
			a.rebuild()
			edits.append((Time.get_ticks_usec()-begin)/1000.)
		await process_frame
		var now=Time.get_ticks_usec()
		times.append((now-prev)/1000.)
		prev=now
		if frame==100: root.get_texture().get_image().save_png(ProjectSettings.globalize_path("res://../build/lasttest.png"))
	times.sort()
	edits.sort()
	print("DISPLAY ",root.get_texture().get_size(),"  enemies ",a.enemies.size(),"  FPS %.1f  frame p95 %.2f p99 %.2f ms  terrain and routes p95 %.2f ms" % [600000000./(prev-start),times[569],times[593],edits[37]])
	game.queue_free()
	for i in 5: await process_frame
	quit()
