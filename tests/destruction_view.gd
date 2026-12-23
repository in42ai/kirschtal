extends SceneTree
## scripts/godot --resolution 1440x900 --script ../tests/destruction_view.gd

var game
var arena
var eye=Camera3D.new()

func _initialize():
	run.call_deferred()

func view(at,target,fov):
	eye.position=at
	eye.look_at(arena.to_global(target))
	eye.fov=fov

func capture(title,frames):
	for i in frames: await physics_frame
	await RenderingServer.frame_post_draw
	var image=root.get_texture().get_image()
	var path=ProjectSettings.globalize_path("res://../build/bruch-"+title+".png")
	if image.save_png(path)!=OK: quit(1)
	print("bruch-",title,"   ",image.get_size(),"   ",arena.debris.moving.size()," in Bewegung")

func strike(uid,key,damage):
	var p=arena.props[uid]
	var at=p.body.transform*p.parts[key].form.bounds.get_center()
	arena._damage(uid,damage,at)

func run():
	game=load("res://main.tscn").instantiate()
	root.add_child(game)
	seed(8751)
	game.solo()
	game.ui.hide()
	arena=game.mine
	arena.add_child(eye)
	eye.current=true
	var house=-1
	var tree=-1
	for uid in arena.props:
		var p=arena.props[uid]
		if p.kind=="haus" and house<0: house=uid
		if p.kind=="kirsche" and tree<0: tree=uid
	var base=arena.props[house].at
	var turn=arena.props[house].body.basis
	view(base+turn*Vector3(-6,8.4,11.3),base+turn*Vector3(0,3.55,.65),54.)
	await capture("haus",66)
	strike(house,"W_S_0_1",100)
	await capture("wand",54)
	strike(house,"D_0",100)
	await capture("treffer",24)
	await capture("luecke",90)
	if not arena.props.has(house) or arena.props[house].parts.has("W_S_0_1") or arena.props[house].parts.has("D_0"):
		printerr("Teilzerstörung fehlgeschlagen")
		quit(1)
		return
	for post in ["S_NE","S_SE","S_NW"]:
		if not arena.props[house].parts.has(post):
			printerr("Eckpfosten fehlt schon vor dem Treffer: ",post)
			quit(1)
			return
		strike(house,post,120)
	await capture("einsturz",38)
	await capture("schutt",144)
	if arena.props.has(house):
		printerr("Haus blieb ohne Stützen stehen")
		quit(1)
		return
	base=arena.props[tree].at
	view(base+Vector3(2.5,3.4,9.5),base+Vector3(1.,2.15,0),43.)
	await capture("baum",48)
	arena._damage(tree,100,base+Vector3(-.26,1.15,0))
	await capture("kippen",45)
	await capture("stamm",115)
	var bridge=arena.bridge_id
	view(Vector3(1.,13.,-46),Vector3(-6,6.,-68),52.)
	await capture("bruecke",66)
	arena._damage(bridge,120,Vector3(-3,9,-68))
	await capture("segment",78)
	if not arena.props.has(bridge) or arena.bridge_at(Vector3(-3,9,-68)):
		printerr("Teilbruch der Brücke fehlgeschlagen")
		quit(1)
		return
	arena._damage(bridge,120,Vector3(-6,9,-68))
	await capture("bogen",44)
	await capture("furt",150)
	arena.announce(["earth",Vector3(9,-4,0),3.35,false])
	view(Vector3(9,-4,3.15),Vector3(9,-4.,0),104.)
	await capture("hoehle",56)
	arena.act(1,12,Vector3(9,0,0))
	await capture("stuetze",194)
	if arena.caves.braces.is_empty() or arena.ground(9,0).y< -1.:
		printerr("Abstützung fehlgeschlagen")
		quit(1)
		return
	arena._damage(arena.caves.braces.keys()[0],100,Vector3(9,-4,0))
	if arena.caves.pending.is_empty():
		printerr("Einsturzwarnung fehlt")
		quit(1)
		return
	view(Vector3(9,5,4.2),Vector3(9,0,0),56.)
	await capture("risse",140)
	view(Vector3(9,-4.8,2.45),Vector3(9,-.85,0),69.)
	await capture("decke",50)
	await capture("brocken",75)
	view(Vector3(9,-.35,.85),Vector3(9,-4,0),79.)
	await capture("fall",12)
	view(Vector3(9,5,4.2),Vector3(9,0,0),56.)
	await capture("krater",100)
	if arena.ground(9,0).y> -1.:
		printerr("Höhlendecke ist noch geschlossen")
		quit(1)
		return
	view(Vector3(9,-1.7,1.65),Vector3(9,-6.2,0),68.)
	await capture("boden",100)
	game.close_game()
