extends SceneTree
## scripts/godot --headless --fixed-fps 60 --script ../tests/blood_drops.gd

var failures=0
var arena=preload("res://arena.gd").new()

func _initialize():
	run.call_deferred()

func check(ok,label):
	if not ok:
		failures+=1
		push_error(label)

func mass():
	var sum=0.
	for value in arena.pools.depth.values(): sum+=value
	return sum/arena.pools.DEPTH_PER_UNIT

func run():
	root.add_child(arena)
	arena.position.x=340.
	arena.setup_valley(8751,true)
	arena.show_visuals=true
	arena.blood=true
	var liquid=arena.pools
	var center=arena.ground(0,-6)
	var burst=arena.birds.burst
	burst.defeat(arena,center,0,true)
	var art=burst.effects.get_child(0).get_child(0)
	check(art.multimesh.instance_count==1024,"one batch per thief")
	var count=0
	var radius=0.
	var max_error=0.
	for step in liquid.drops.pending:
		for drop in liquid.drops.pending[step]:
			count+=1
			var at=Vector3(drop.x,drop.y,drop.z)
			max_error=maxf(max_error,absf(arena.terrain.height_at(at.x,at.z)-at.y))
			radius=maxf(radius,at.distance_to(center))
	check(count==1024 and radius>2. and max_error<.005,"all drops land in local terrain space")
	for i in 15: liquid.tick(liquid.STEP)
	check(liquid.depth.is_empty(),"no puddle during initial flight and cooling")
	for i in 12: liquid.tick(liquid.STEP)
	check(mass()>.01 and mass()<.8,"the earliest drops melt first")
	for i in 20: liquid.tick(liquid.STEP)
	check(absf(mass()-1.)<.0001 and liquid.depth.size()>90,"full volume at the scattered landing sites")
	var times=[]
	var n=burst.MAX_BURSTS+3
	for i in n:
		var start=Time.get_ticks_usec()
		burst.defeat(arena,center,i%5,true)
		times.append((Time.get_ticks_usec()-start)*.001)
	check(burst.effects.get_child_count()==burst.MAX_BURSTS,"bounded simultaneous renders")
	for i in 60: liquid.tick(liquid.STEP)
	check(liquid.drops.pending.is_empty(),"all scheduled drops settled")
	check(absf(mass()-(1.+n+4.*(n/5)))<.001,"retiring visuals preserves all liquid including boss splashes")
	times.sort()
	print("BURST ",n," batches, median %.2f ms, %.3f total volume, %d wet cells"%[times[n/2],mass(),liquid.depth.size()])
	burst.defeat(arena,center,0,true)
	arena.blood=false
	check(not arena.pools and not burst.effects,"disable clears the batch")
	arena.blood=true
	arena.pools.tick(4.)
	check(arena.pools.depth.is_empty(),"old drops do not return")
	print("Blood drop failures ",failures)
	quit(1 if failures else 0)
