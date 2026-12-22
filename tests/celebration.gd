extends SceneTree
# Drive the effects directly, without opening settings or the local score file.
const Celebration=preload("res://celebration.gd")
var arena=preload("res://arena.gd").new()
var fx=Celebration.new()
var failures=0

func _initialize():
	run.call_deferred()

func check(ok,label):
	if not ok:
		push_error(label)
		failures+=1

func advance(seconds):
	arena.age+=seconds
	arena.guard.render(seconds)
	fx._process(seconds)

func run():
	root.add_child(arena)
	arena.knoedel=arena.model("knoedel")
	arena.add_child(arena.knoedel)
	arena.add_child(fx)
	fx.hide_banner()
	var dog=arena.guard
	dog.render(0.)
	var rest=dog.body.position.y
	var ranks=["","Bronze","Silber","Gold","Diamant","Legendär","Legendär"]
	for i in ranks.size():
		check(Celebration.title(i*10)==ranks[i],"Medal tier "+str(i))
	fx.play(3,false)
	check(not fx.is_processing(),"Ordinary wave has no ceremony")
	fx.play(10,true,false)
	advance(.32)
	check(fx.sign.visible and fx.sign.tier==0 and not fx.sparks.visible,"No early medal for starting a record wave")
	check(fx.sign.caption.is_empty(),"Record does not duplicate the active wave title")
	check(dog.body.position.y==rest,"Record does not cause a victory animation")
	advance(3.)
	check(not fx.sign.visible and not fx.is_processing(),"Record fades out")
	fx.play(5,false)
	advance(.36)
	check(fx.sign.tier==0 and fx.sparks.visible,"Intermediate milestone has no medal")
	check(dog.body.position.y>rest+.2,"Two jumps for a milestone")
	fx.play(6,true,false)
	advance(.4)
	check(fx.sparks.multimesh.visible_instance_count>30,"Firework trails")
	check(fx.sign.mouse_filter==Control.MOUSE_FILTER_IGNORE,"Aiming remains usable")
	advance(.32)
	check(dog.body.position.y>rest+.2,"Second hop")
	advance(2.24)
	check(is_equal_approx(dog.body.position.y,rest),"Returns to seat")
	check(fx.sign.visible and not fx.sparks.visible and fx.sign.caption.contains("6"),"Auto-start preserves record notification")
	advance(3.35)
	dog.phase=dog.CHASE
	dog.rage=52.
	dog.at=Vector3(4.,0.,4.)
	fx.play(50,true)
	advance(.36)
	check(fx.sign.tier==5 and dog.runner.visible,"Legendary while chasing")
	check(dog.phase==dog.CHASE and dog.rage==52. and dog.at==Vector3(4.,0.,4.),"Cheering never changes gameplay")
	advance(3.)
	check(not fx.sign.visible and not fx.sparks.visible,"Animation ends")
	dog.phase=dog.NAP
	fx.play(60,false)
	advance(.36)
	check(dog.phase==dog.NAP and dog.body.position.y>rest+.2,"A cheer does not end the cooldown")
	fx.play(61,true,false)
	fx.hide_banner()
	check(not fx.is_processing() and not fx.sign.visible and not fx.sparks.visible and fx.pending_record==0,
		"Game over hides pending celebrations")
	arena.terrain.free()
	arena.free()
	print("CELEBRATION failures ",failures)
	quit(1 if failures else 0)
