extends SceneTree
## scripts/godot --resolution 1440x900 --script ../tests/meadow.gd

var eye=Camera3D.new()

func _initialize():
	run.call_deferred()

func capture(title,at,target,fov):
	eye.position=at
	eye.look_at(target)
	eye.fov=fov
	for i in 12: await process_frame
	await RenderingServer.frame_post_draw
	var image=root.get_texture().get_image()
	var path=ProjectSettings.globalize_path("res://../build/wiese-"+title+".png")
	if image.save_png(path)!=OK: quit(1)
	print(title," ",image.get_size()," ",Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)," draw calls")

func run():
	var game=load("res://main.tscn").instantiate()
	root.add_child(game)
	game.ui.hide()
	var a=game.menu_world
	a.add_child(eye)
	eye.current=true
	var start=a.ground(3,10)
	await capture("weg",start+Vector3.UP*1.58,Vector3(0,.35,0),68)
	await capture("ufer",a.ground(4,50)+Vector3.UP*1.55,Vector3(0,0,73),60)
	await capture("oben",Vector3(1,22,10),Vector3(0,0,0),54)
	# Nothing grows on the paving around the bowl.
	var green=a.grass.keys().filter(func(key): return a.grass[key].size()>1 and a.grass[key][1].visible_instance_count>0)
	green.sort_custom(func(one,two): return one.length_squared()<two.length_squared())
	var pos=a.grass[green[0]][1].get_instance_transform(0).origin
	var at=pos+Vector3(.32,1.04,1.3)
	await capture("bluete",at,pos+Vector3.UP*.34,46)
	await create_timer(.48).timeout
	await capture("wind",at,pos+Vector3.UP*.34,46)
	var expected={}
	for patch in a.grass.values():
		for mm in patch:
			for i in mm.visible_instance_count:
				var p=mm.get_instance_transform(i).origin
				expected[p]=mm.get_instance_custom_data(i)
	print(expected.size()," Pflanzen vor dem Graben bei ",pos)
	a.terrain.edit(pos,1.65,false)
	var radius=a.terrain.voxels.changed_radius()+.2
	for patch in a.grass.values():
		for mm in patch:
			for i in mm.visible_instance_count:
				var p=mm.get_instance_transform(i).origin
				if pos.distance_to(p)<radius or expected.get(p)!=mm.get_instance_custom_data(i):
					printerr("Halme oder Winddaten nach dem Graben verschoben")
					quit(1)
					return
				expected.erase(p)
	if not expected.has(pos):
		printerr("Zielpflanze nach dem Graben noch sichtbar")
		quit(1)
		return
	for p in expected:
		if pos.distance_to(p)>=radius:
			printerr("Pflanze außerhalb des Kraters entfernt")
			quit(1)
			return
	print("Graben entfernt ",expected.size()," Pflanzen")
	game.close_game()
