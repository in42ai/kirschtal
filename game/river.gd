extends RefCounted
## A wave runs from the nose to the tail fin. Now and then the trout jumps for a fly.
## Positions and hit spheres in wildlife.gd stay on the course below.

const LEAP=19.
const AIR=.95

static func animate(model:Node3D,phase:float,move:float,time:float):
	# Hovering takes slow strokes, travelling quick ones with a kick in each stride.
	var beat=lerpf(sin(time*3.1),sin(phase*2.),move)
	var follow=lerpf(sin(time*3.1-.9),sin(phase*2.-.9),move)
	var last=lerpf(sin(time*3.1-1.9),sin(phase*2.-1.9),move)
	var force=lerpf(.45,1.,move)
	var body=model.get_node("Koerper")
	var tail=model.get_node("Schwanz")
	var leap=fposmod(time,LEAP)/AIR
	var rise=4.*leap*(1.-leap) if leap<1. else 0.
	model.position.y=.98*rise
	model.rotation=Vector3(0,0,.35*sin(leap*TAU) if leap<1. else .05*sin(time*2.7))
	# Nose up on the way out, nose first back in, and a wriggle in the air.
	if leap<1.:
		model.rotation.x=lerpf(-.95,.95,smoothstep(.1,.9,leap))
		beat=sin(time*26.)
		follow=sin(time*26.-.9)
		last=sin(time*26.-1.9)
	body.rotation=Vector3(.03*follow,.13*beat*force,.05*follow)
	body.position.x=-.018*follow*force
	tail.rotation=Vector3(0,.42*follow*force,0)
	tail.get_node("Schwanzflosse").rotation.y=.62*last*force
	model.get_node("Kamm").rotation.z=-.16*follow*force
	# Fins fan while it hovers and fold back for a dash.
	var fan=(1.-move)*(.3*sin(time*4.4))
	var tuck=.5*move+.35*rise
	model.get_node("FlosseL").rotation=Vector3(.25*sin(time*4.4+.8)*(1.-move),tuck,.3+fan-.25*move)
	model.get_node("FlosseR").rotation=Vector3(.25*sin(time*4.4+.8)*(1.-move),-tuck,-.3-fan+.25*move)
