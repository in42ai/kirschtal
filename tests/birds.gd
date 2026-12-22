extends SceneTree
## scripts/godot --headless --fixed-fps 60 --script ../tests/birds.gd
## Omit --headless for rendered close-ups in build/.

const Arena=preload("res://arena.gd")
const Birds=preload("res://birds.gd")
var failures=0
var eye=Camera3D.new()

func check(passed,label):
	if not passed:
		push_error(label)
		failures+=1

func _initialize():
	run.call_deferred()

func capture(label,at,offset):
	if DisplayServer.get_name()=="headless": return
	eye.position=at+offset
	eye.look_at(at)
	for f in 3: await process_frame
	await RenderingServer.frame_post_draw
	var path=ProjectSettings.globalize_path("res://../build/birds-"+label+".png")
	check(root.get_texture().get_image().save_png(path)==OK,label+" screenshot")

func check_routes(arena,birds):
	var space=arena.get_world_3d().direct_space_state
	var query=PhysicsShapeQueryParameters3D.new()
	query.shape=SphereShape3D.new()
	query.shape.radius=.65
	query.collision_mask=1
	for i in 140:
		arena.age=i*.25
		birds.tick(.25)
		for p in birds.positions.values():
			query.transform=Transform3D(Basis.IDENTITY,p)
			check(space.intersect_shape(query,1).is_empty(),"flight crossed scenery at "+str(p))

func run():
	var arena=Arena.new()
	root.add_child(arena)
	arena.setup_valley(8751,true)
	var host=arena.birds
	arena.show_visuals=false
	host.setup()
	await physics_frame
	check_routes(arena,host)
	arena.age=1.28
	host.tick(1.28)
	var at=host.positions[0]
	check(host.flock.is_empty() and host.positions.size()==6,"headless positions")
	host.pop(0,at,true)
	check(not host.burst.effects and not host.positions.has(0),"headless pop")
	arena.show_visuals=true
	arena.add_child(eye)
	eye.fov=52
	var sun=DirectionalLight3D.new()
	sun.rotation=Vector3(-.84,.49,0)
	arena.add_child(sun)
	var birds=Birds.new(arena)
	birds.setup()
	check(birds.positions[0]==at,"identical flight independent of frame rate")
	for bird in birds.flock:
		check(bird.get_aabb().has_volume() and bird.get_child(0).get_aabb().has_volume(),"painted body and wings")
	await capture("flug",at,Vector3(1.7,.32,1.31))
	birds.pop(0,at,false)
	check(not birds.positions.has(0) and not birds.flock[0].visible,"hide on hit")
	var effects=birds.burst.effects
	check(effects.get_child(0).get_child_count()==3,"two wings and fireworks without blood")
	var wing=effects.get_child(0).get_child(0)
	check(wing.collision_layer==0 and wing.collision_mask==1,"visual collision only")
	for f in 12: await physics_frame
	check(wing.position.length()>.12,"wing motion")
	await capture("feuerwerk",at,Vector3(1.6,.24,4.85))
	arena.blood=true
	birds.defeat(Vector3(0,0,-6),0,true)
	check(effects.get_child(1).get_child(0).multimesh.instance_count==1024,"one batch of melting droplets")
	var remains=birds.burst.remains.bodies
	check(remains.get_child_count()==3,"persistent model pieces are separate from the spray")
	for f in 10: await physics_frame
	await capture("kirschrot",Vector3(0,1.4,-6),Vector3(1.,.5,4.4))
	birds.burst.egg(arena,Vector3(7,.44,-5))
	check(effects.get_child(2).get_child_count()==4,"two shell halves, yolk and shards")
	for f in 13: await physics_frame
	await capture("ei",Vector3(7,1.4,-5),Vector3(1.8,.7,5.1))
	for f in 100: await physics_frame
	check(wing.position.y<-.5 and wing.position.y>-at.y,"wing falls and stays above ground")
	for i in 20: birds.defeat(Vector3(0,0,-6),i%5,i%2==0)
	check(effects.get_child_count()==birds.burst.MAX_BURSTS,"effect budget")
	check(remains.get_child_count()==33,"the short effect budget leaves persistent parts intact")
	for parts in birds.burst.pieces.values():
		check(parts.size()==3,"each thief sheds three actual model parts")
	arena.age+=Birds.RESPAWN-.1
	birds.tick(Birds.RESPAWN-.1)
	check(not birds.positions.has(0),"no early respawn")
	arena.age+=.2
	birds.tick(.2)
	check(birds.flock[0].visible and birds.positions.has(0) and birds.positions[0]!=at,"respawn on current flight path")
	await create_timer(3.3).timeout
	check(effects.get_child_count()>0,"large drops finish melting after the confetti")
	await create_timer(.7).timeout
	check(effects.get_child_count()==0,"temporary effects cleaned up")
	check(remains.get_child_count()>0,"model parts persist after spray")
	print("Flock and burst failures ",failures)
	quit(1 if failures else 0)
