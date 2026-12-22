extends RefCounted
## Phase advances with distance. Ears, eyes and breath keep moving at rest.

const HOP_HEIGHT=.237

static func hop(phase:float,move:float) -> float:
	return HOP_HEIGHT*maxf(0.,(.61-cos(phase))/1.61)*move

static func animate(model:Node3D,kind:String,phase:float,move:float,time:float):
	var body:Node3D=model.get_node("Koerper")
	var head:Node3D=model.get_node("Kopf")
	var tail:Node3D=model.get_node("Schwanz")
	var eyes:Node3D=head.get_node("Blick")
	var left:Node3D=head.get_node("OhrL")
	var right:Node3D=head.get_node("OhrR")
	var breath=sin(time*3.1)
	var look=(1.-move)*sin(time*1.63)*sin(time*.69)
	var twitch=smoothstep(.86,1.,sin(time*2.7))*sin(time*22.)
	var beat=sin(phase)*move
	var spring=beat*beat
	eyes.scale.y=1.-.93*smoothstep(.985,1.,cos(time*1.89+.61*sin(time*2.4)))
	body.scale.y=1.+.022*breath
	head.rotation=Vector3(-.06+.035*breath,.61*look,-.12*look)
	left.rotation.x=.32*twitch
	right.rotation.x=.21*twitch+.08*breath

	if kind=="hase":
		# Both hind feet push off together. The forepaws reach out first on landing.
		model.position.y=hop(phase,move)
		var jump=model.position.y/HOP_HEIGHT
		body.rotation.x=-.19*beat
		body.scale.y+=.13*jump-.08*move
		head.rotation.x+=.035*sin(time*15.)-.11*beat
		left.rotation.x-=.46*jump+.2*beat
		right.rotation.x-=.58*jump+.14*beat
		tail.rotation.x=.51*beat+.09*breath
		for side in ["L","R"]:
			_step(model,"Vorder",side,.69*beat-.24*jump,.58*jump,.045*jump,.145,.054,.096)
			_step(model,"Hinter",side,.8*sin(phase-.34)*move+.24*jump,-.5*jump,
					.038*jump,.123,.046,.184)
		return

	var deer=kind=="reh"
	if deer:
		body.position.y=.985-.066*spring
		body.rotation.z=.055*beat
		head.position.y=1.393-.052*spring+.015*breath
		head.rotation.x+=.61*(1.-move)*smoothstep(.48,1.,sin(time*1.34))+.074*spring
		left.rotation.z=-.13*breath
		right.rotation.z=.18*breath
		tail.rotation.x=.18*breath-.33*twitch
	else:
		body.position.y=.435-.027*spring
		body.rotation.y=.12*beat
		head.position.y=.531-.018*spring+.011*breath
		head.rotation.x+=.09*sin(time*7.)*(1.-move)-.058*spring
		tail.rotation=Vector3(.14*breath+.12*spring,.41*sin(time*2.3)+.21*beat,.15*look)

	# Diagonal pairs alternate. The trailing shin folds under the shoulder on recovery.
	var reach=.64 if deer else .8
	var rise=.14 if deer else .087
	for side in ["L","R"]:
		var sign_side=1. if side=="L" else -1.
		# The hind foot passes just outside the front foot on the same side.
		var pass_angle=smoothstep(.35,.78,-sign_side*beat)*(.15 if deer else .29)
		for pair in ["Vorder","Hinter"]:
			var direction=sign_side if pair=="Vorder" else -sign_side
			var swing=maxf(0.,direction*cos(phase))*move
			_step(model,pair,side,-reach*direction*beat-.37*swing,.75*swing,
					rise*swing,.433 if deer else .186,.034 if deer else .05,.137,direction*pass_angle)


static func _step(model:Node3D,pair:String,side:String,angle:float,bend:float,lift:float,
		height:float,toe:float,radius:float,roll:float=0.):
	var leg:Node3D=model.get_node(pair+"bein"+side)
	var foot:Node3D=leg.get_node(pair+"pfote"+side)
	leg.rotation=Vector3(angle,0.,roll)
	foot.rotation.x=bend
	# Project the rounded foot pad onto the vertical to keep it on the ground.
	var axis=leg.basis*foot.basis
	var sole=(height-.06)*axis.y.y-(toe-foot.position.z)*axis.z.y
	var pad=Vector3(.044*axis.x.y,.06*axis.y.y,radius*axis.z.y).length()+.03*absf(axis.x.y)
	leg.position.y=sole+pad-(leg.basis*foot.position).y+lift
