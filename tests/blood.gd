extends SceneTree
## scripts/godot --headless --script ../tests/blood.gd
## scripts/godot --resolution 1440x900 --script ../tests/blood.gd

var game
var arena
var liquid
var eye=Camera3D.new()
var rng=RandomNumberGenerator.new()
var ticks=0
var usecs=0

func _initialize():
	run.call_deferred()

func check(ok,message):
	if ok: return true
	printerr("FAIL  ",message)
	quit(1)
	return false

func capture(title,at,target):
	if not game.has_display: return
	eye.position=at
	eye.look_at(target)
	for i in 5: await process_frame
	await RenderingServer.frame_post_draw
	var image=root.get_texture().get_image()
	var path=ProjectSettings.globalize_path("res://../build/blut-"+title+".png")
	if image.save_png(path)!=OK: quit(1)

# Deposit a repeatable radial batch directly onto the ground. This isolates
# the flow solver from the timing and mid-air collisions of the falling drops.
func spill(at:Vector3,amount:float):
	liquid._ripple(at.x,at.z,sqrt(amount))
	var center=liquid._cell(at)
	var radius=2.85*pow(amount,.31)
	var weight={}
	var total=0.
	for x in range(-ceili(radius),ceili(radius)+1):
		for z in range(-ceili(radius),ceili(radius)+1):
			var p=center+Vector2i(x,z)
			var w=(1.-Vector2(x,z).length()/radius)*rng.randf_range(.62,1.35)
			if w<=0. or not is_finite(liquid._floor(p,at.y)): continue
			weight[p]=w
			total+=w
	for i in ceili(13*sqrt(amount)):
		var p=center+Vector2i(Vector2.RIGHT.rotated(rng.randf()*TAU)*rng.randf_range(radius,2.4*radius))
		if weight.has(p) or not is_finite(liquid._floor(p,at.y)): continue
		weight[p]=.018
		total+=.018
	for p in weight:
		var cell=at+Vector3(p.x-center.x,0,p.y-center.y)*.25
		liquid.melt(cell,amount*weight[p]/total)

func steps(n):
	var start=Time.get_ticks_usec()
	for i in n: liquid.tick(liquid.STEP)
	ticks+=n
	usecs+=Time.get_ticks_usec()-start

func mass():
	var amount=0.
	for value in liquid.depth.values(): amount+=value
	for shoe in liquid.shoes.values(): amount+=shoe.carry
	return amount

func height_center():
	var total=0.
	for p in liquid.depth: total+=liquid.depth[p]*liquid.bed[p]
	return total/mass()

func dry():
	for cells in liquid.soaking:
		if not cells.is_empty(): return false
	return liquid.depth.is_empty() and liquid.awake.is_empty() and liquid.flux.is_empty() \
		and liquid.tiles.is_empty() and liquid.pools.multimesh.visible_instance_count==0 \
		and liquid.shoes.is_empty()

func run():
	game=preload("res://main.tscn").instantiate()
	root.add_child(game)
	seed(43)
	game.solo()
	game.set_physics_process(false)
	game.set_process(false)
	game.ui.hide()
	arena=game.mine
	rng.seed=arena.seed_value
	arena.add_child(eye)
	eye.current=true
	eye.fov=52
	if game.has_display:
		arena.blood=true
		liquid=arena.pools
	else:
		liquid=preload("res://blood.gd").new(arena)
	var slope=arena.ground(-52,-10)
	spill(slope+Vector3.UP*5.,1.)
	var before=height_center()
	steps(5)
	await capture("fluss",slope+Vector3(-3.5,2.,3.7),slope-Vector3.UP*.8)
	steps(40)
	var after=height_center()
	if not check(after<before-.18,"downhill %s -> %s"%[before,after]): return
	if not check(absf(mass()-3.6)<.0001,"downhill volume"): return
	print("Downhill ",before," -> ",after)
	await capture("hang",slope+Vector3(-6,3,5),slope-Vector3.UP*1.6)
	var at=arena.ground(0,-7)
	var p=liquid._cell(at)
	spill(at,1.)
	steps(4)
	await capture("profil",at+Vector3(.2,.54,3.55),at+Vector3.UP*.13)
	steps(14)
	var thin=liquid.depth[p]
	if not check(thin>.03,"standing liquid must retain centimetres of depth on level terrain"): return
	await capture("film",at+Vector3(1.,3.,3.),at)
	spill(at,1.)
	steps(18)
	if not check(liquid.depth[p]>thin,"repeated hit thickens"): return
	steps(24)
	var player=arena.roster[1].body
	arena.apply_event(["arrive",1,0,at,48])
	var enemy=arena.enemies[1]
	for i in 15:
		player.position=at+Vector3(i*.48,0,0)
		enemy.at=at-Vector3(i*.48,0,0)
		enemy.node.position=enemy.at
		steps(1)
	if not check(absf(mass()-10.8)<.001,"shoe pickup volume"): return
	await capture("spuren",at+Vector3(0,9,2),at)
	for side in [-1,1]:
		var steps_found=0
		for cell in liquid.depth:
			if (cell.x-p.x)*side>=14 and absi(cell.y-p.y)<=2 and liquid.depth[cell]>.002: steps_found+=1
		if not check(steps_found>=2,"footprints %s"%side): return
	arena.terrain.edit(at,1.4,false)
	steps(36)
	if not check(liquid.bed[p]<-1. and liquid.depth[p]>.1,"crater collection"): return
	# Footprints and thin smears disappear first, even when the flow sleeps.
	var stain=arena.ground(-6,6)
	var cell=liquid._cell(stain)
	liquid.smear(stain)
	steps(6*15)
	if not check(liquid.depth[cell]==liquid.FILM,"fresh smear stays visible"): return
	steps(5*15)
	if not check(liquid.depth[cell]>0. and liquid.depth[cell]<liquid.FILM,"film soaks in gradually"): return
	steps(5*15)
	if not check(not liquid.depth.has(cell) and liquid.image.get_pixelv(cell).r==0.,"no permanent red film"): return
	for shoe in liquid.shoes.values():
		if not check(shoe.carry==0.,"stationary shoes dry before walking on clean grass"): return
	if not check(liquid.depth.get(p,0.)>0. and mass()<10.8,"the deeper pool lasts longer"): return
	await capture("versickert",at+Vector3(0,9,2),at)
	steps(60*15)
	if not check(dry(),"dry ground releases the simulation and render tiles"): return
	# Refill a dry crater and check conservation before absorption starts.
	for i in 4:
		spill(at,5.)
		steps(4)
		if i==3: await capture("welle",at+Vector3(1.2,2.7,3.),at-Vector3.UP*.34)
		steps(18)
	if not check(absf(mass()-72.)<.003,"pool volume"): return
	print("Volume ",mass()," Center depth ",liquid.depth[p]," Wet cells ",liquid.depth.size())
	await capture("see",at+Vector3(1.2,2.7,3.),at-Vector3.UP*.34)
	steps(75*15)
	if not check(dry() and liquid.image.get_pixelv(p).r==0.,"refilled crater drains completely"): return
	await capture("trocken",at+Vector3(1.2,2.7,3.),at-Vector3.UP*.34)
	# Melt a batch right at the junction of four render tiles. The first
	# exchanges happen only on the next flow step, without extra impact waves.
	var source=liquid._cell(Vector3(0,0,8))
	var next=liquid.next_impact
	for i in 10: liquid.melt(Vector3(0,0,8),.028/liquid.DEPTH_PER_UNIT)
	if not check(is_equal_approx(liquid.depth[source],.28) and liquid.next_impact==next,"melt at contact only"): return
	for dx in [-1,0]:
		for dz in [-1,0]:
			if not check(liquid.tiles.has(source/liquid.TILE+Vector2i(dx,dz)),"seamless tile corner"): return
	# An isolated pulse on the flat festival lawn must spread in every direction.
	steps(1)
	var right=source+Vector2i.RIGHT
	for offset in [Vector2i.LEFT,Vector2i.RIGHT,Vector2i.UP,Vector2i.DOWN]:
		if not check(liquid.depth.get(source+offset,0.)>.01,"radial wave "+str(offset)): return
	steps(1)
	if not check(liquid.depth[source]<liquid.depth[right],"wave keeps moving after levels cross"): return
	steps(35)
	if not check(absf(liquid.depth[source]-liquid.depth[right])<.01 and absf(mass()-.28)<.0001,"wave settles without volume loss"): return
	if game.has_display: arena.blood=false
	else: liquid.dispose()
	if not check(not arena.terrain.changed.is_connected(liquid._reshape) and not liquid.pools.visible,"disable"): return
	await capture("aus",at+Vector3(1.2,2.7,3.),at-Vector3.UP*.34)
	print("BLOOD_OK  ",ticks," ticks, ","%.2f ms/tick"%(usecs/(ticks*1000.)))
	game.close_game()
