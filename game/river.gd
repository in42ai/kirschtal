extends RefCounted

static func animate(model:Node3D,kind:String,phase:float,move:float,time:float):
	if kind=="fisch":
		_swim(model,phase,move,time)
	else:
		_walk(model,phase,move,time)

static func _swim(model:Node3D,phase:float,move:float,time:float):
	var swish=sin(phase)*move+.24*sin(time*3.1)*(1.-move)
	var stroke=cos(phase)*move+.45*cos(time*3.1)*(1.-move)
	var roll=.065*swish+.035*sin(time*2.7)
	model.get_node("Koerper").rotation=Vector3(.048*stroke,.086*swish,roll)
	model.get_node("Schwanz").rotation.y=.69*stroke+.15*swish
	model.get_node("Kamm").rotation.z=roll-.21*stroke
	var sweep=.31*swish+.12*sin(time*4.)
	model.get_node("FlosseL").rotation=Vector3(.22*stroke,-sweep,.24*stroke+roll)
	model.get_node("FlosseR").rotation=Vector3(.22*stroke,sweep,-.24*stroke+roll)

static func _walk(model:Node3D,phase:float,move:float,time:float):
	# Bears walk at a rolling pace, each rear paw leading on the same side.
	_step(model.get_node("VorderbeinL"),phase,move)
	_step(model.get_node("VorderbeinR"),phase+PI,move)
	_step(model.get_node("HinterbeinL"),phase+.72,move)
	_step(model.get_node("HinterbeinR"),phase+PI+.72,move)
	var bob=.037*cos(phase*2.)*move
	var sway=sin(phase+.42)*move
	var idle=1.-move
	var breath=sin(time*2.1)*idle
	var body=model.get_node("Koerper")
	body.position.y=.907+bob+.017*breath
	body.rotation=Vector3(.022*breath,.043*sway,.083*sway)
	var head=model.get_node("Kopf")
	var sniff=idle*pow(maxf(0.,sin(time*1.6)),4.)
	head.position.y=1.161+bob*.72+.013*breath
	head.rotation=Vector3(.066*sin(phase*2.)*move+sniff*(.27+.045*cos(time*17.)),
		.25*sin(time*1.2)*idle-.062*sway,.058*sway+.059*sin(time*1.9)*idle)
	head.get_node("Blick").scale.y=.06+.94*smoothstep(.02,.115,absf(wrapf(time,-1.7,1.7)))
	var flick=pow(maxf(0.,cos(time*2.36)),30.)
	head.get_node("OhrL").rotation.z=.082*sway+.41*flick
	head.get_node("OhrR").rotation.z=.082*sway-.28*sniff

static func _step(leg:Node3D,phase:float,move:float):
	# The paw travels back at ground speed over half the 1.5 m stride.
	# Return with a cubic curve matching the speed at lift-off and landing.
	var t=wrapf(phase/TAU,-.25,.75)
	var travel=1.5*t
	var lift=0.
	if t>.25:
		var u=(t-.25)*2.
		travel=.375+.75*u*(1.+u*(4.*u-6.))
		lift=move*pow(sin(PI*u),2.)
	var angle=asin(travel*move/.595)
	leg.position.y=.235+.595*cos(angle)+.143*lift
	leg.rotation.x=angle
	leg.get_child(0).rotation.x=.219*lift-angle
