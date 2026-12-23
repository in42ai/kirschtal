extends RefCounted
## Take twigs from a bank, then pack mud below each new bundle. The oblique
## ridges leave a swimming channel open on alternating sides of the creek.

const BANKS=[Vector3(76,-1,22.94),Vector3(97,-1,12.9)]
const PERIOD=13.
const PACKS=4
const RADIUS=1.14
const Gait=preload("res://gait.gd")
const SLAP=11.

var arena
var animals=[]
var bundles=[]
var spray=[]

func _init(world):
	arena=world

func setup():
	if not arena.show_visuals: return
	for i in BANKS.size():
		var animal=arena.model("biber")
		arena.add_child(animal)
		animals.append(animal)
		# He folds his hat from the paper, she ties a scarf.
		animal.get_node("Koerper/Kopf/"+("Kopftuch" if i==0 else "Papierhut")).free()
		spray.append(_splash())
		var sticks=[]
		for j in PACKS:
			var bundle=arena.model("damm")
			bundle.hide()
			arena.add_child(bundle)
			sticks.append(bundle)
		bundles.append(sticks)
	_animate()

func site(i:int,j:int)->Vector3:
	var side=-1. if i==0 else 1.
	return BANKS[i]+Vector3(.34*j,-.74,side*(.56+1.12*j))

func _build(at:Vector3):
	# A player can drain, dig out or build on this spot before the trip ends.
	var field=arena.terrain
	if not field.voxels.in_water(at.x,at.z): return
	for player in arena.roster.values():
		if player.at.distance_to(at)<RADIUS+1.7: return
	if field.preview_edit(at,RADIUS,true)>0:
		arena.announce(["earth",at,RADIUS,true,"dam"])

func tick(dt:float):
	if arena.is_host and arena.age<=PERIOD*(PACKS+1)+dt:
		for i in BANKS.size():
			var first=PERIOD*(1.+i*.45)
			for j in PACKS:
				var when=first+PERIOD*j
				if arena.age-dt<when and when<=arena.age: _build(site(i,j))
	if not animals.is_empty(): _animate()

func _splash():
	var drops=CPUParticles3D.new()
	drops.emitting=false
	drops.one_shot=true
	drops.explosiveness=.95
	drops.amount=26
	drops.lifetime=.75
	drops.mesh=SphereMesh.new()
	drops.mesh.radius=.045
	drops.mesh.height=.1
	drops.mesh.radial_segments=6
	drops.mesh.rings=3
	drops.mesh.material=arena.material(Color("e8fbff"))
	drops.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	drops.emission_shape=CPUParticles3D.EMISSION_SHAPE_BOX
	drops.emission_box_extents=Vector3(.2,.02,.25)
	drops.direction=Vector3.UP
	drops.spread=48.
	drops.initial_velocity_min=1.4
	drops.initial_velocity_max=3.6
	drops.scale_amount_min=.4
	drops.scale_amount_max=1.3
	arena.add_child(drops)
	return drops

# Position and heading of an animal, stage counts trips since its first departure.
func _route(i:int,stage:float)->Array:
	var side=1.-2.*i
	var trip=clampi(floori(stage),0,PACKS-1)
	var phase=fposmod(stage,1.)
	var home=BANKS[i]+Vector3(-2.87,0,-side*.31)
	var working=stage>=0. and stage<PACKS
	if working and phase<=.35: trip=maxi(trip-1,0)
	var site_pos=site(i,trip)
	site_pos.y=home.y
	var face=home.direction_to(site_pos)
	var target=site_pos-face*.87
	if working:
		var approach=smoothstep(.35,.91,phase)
		var progress=approach if phase>.35 else 1.-smoothstep(.0,.32,phase)
		return [home.lerp(target,progress),face.rotated(Vector3.UP,PI*(smoothstep(.0,.05,phase)-smoothstep(.31,.38,phase)))]
	# The idle swim meets the work route at the same point and heading.
	var angle=(stage if stage<0. else stage-PACKS)*PERIOD*.61
	var out=Vector3.UP.cross(face)*side
	return [target+out*(1.-cos(angle))*1.15+face*1.35*sin(angle),out*sin(angle)*1.15+face*1.35*cos(angle)]

func _animate():
	var t=arena.age
	for i in BANKS.size():
		var animal=animals[i]
		var stage=t/PERIOD-i*.45
		var route=_route(i,stage)
		var at:Vector3=route[0]
		var bank=arena.terrain.height_at(at.x,at.z)
		var swimming=bank< -1.25 and arena.terrain.voxels.in_water(at.x,at.z)
		at.y=-1.32+sin(t*2.6+i)*.035 if swimming else bank
		animal.visible=is_finite(at.y)
		if animal.visible:
			var gone=at-_route(i,stage-.1/PERIOD)[0]
			var move=smoothstep(.0,.55,Vector2(gone.x,gone.z).length()*10.)
			animal.position=at
			animal.rotation.y=atan2(route[1].x,route[1].z)
			_pose(animal,i,t,stage,swimming,move)
		for j in PACKS:
			var bundle=bundles[i][j]
			var pos=site(i,j)
			var y=arena.terrain.height_at(pos.x,pos.z)
			bundle.visible=stage>=j+1 and absf(y-pos.y-RADIUS)<.18
			if bundle.visible:
				bundle.position=Vector3(pos.x,y-.1,pos.z)
				bundle.rotation.y=j*.76

static func _during(x:float,from:float,to:float,ease:float)->float:
	return smoothstep(from,from+ease,x)*(1.-smoothstep(to-ease,to,x))

func _pose(animal:Node3D,i:int,t:float,stage:float,swimming:bool,move:float):
	var phase=fposmod(stage,1.)
	var working=stage>=0. and stage<PACKS
	# At the bank it fells a twig, then sits up with it and checks both sides.
	var gnaw=_during(phase,.265,.335,.015) if working else 0.
	var stand=_during(phase,.33,.44,.025) if working else 0.
	# At the dam it pats the bundle down with both paws.
	var pack=_during(phase,.89,1.,.02) if working else 0.
	var rest=(1.-move)*(1.-gnaw)*(1.-pack)
	var step=sin(t*8.+i)
	var body=animal.get_node("Koerper")
	var head=body.get_node("Kopf")
	var tail=animal.get_node("Schwanz")
	var look=stand*sin((phase-.33)*PERIOD*4.6)*.75+.3*rest*sin(t*.9+i*2.)
	var chew=sin(t*31.)
	var pat=sin(t*17.)
	# Everything above the hips leans, paws and head go along.
	var lean=-.85*stand-.3*pack
	var slap=-1.
	if swimming:
		lean+=-.05+.035*sin(t*2.6+i)
		if not working: slap=fmod(t+i*4.7,SLAP)
	body.rotation=Vector3(lean+.14*gnaw,.1*step*move,(.03 if swimming else .15)*step*move)
	body.scale=Vector3(1.,1.+.018*sin(t*3.2+i)*rest,1.)
	# The waddle: weight rolls over the foot that is down.
	if not swimming: animal.position.y+=.035*absf(cos(t*8.+i))*move
	head.rotation=Vector3(-.75*lean+gnaw*(.42+.07*chew)+pack*(.2+.05*pat)+.04*sin(t*2.6)*rest,look-.08*step*move,-.8*body.rotation.z+gnaw*.22*sin(t*5.)+.12*stand*sin(t*2.))
	head.get_node("Ast").visible=working and phase>.32
	head.get_node("Ast").rotation.z=.05*chew*gnaw+.05*step*move
	var blink=fmod(t*.31+i*.4,1.)
	head.get_node("Lid").rotation.x=Gait.LID_CLOSED*maxf(1.-absf(blink-.03)/.03,.55*gnaw)
	# Paddle and rudder: sideways while swimming, a loose drag on land.
	tail.rotation=Vector3(.07*sin(t*5.2)*float(swimming)-.12*pack*pat,(.34 if swimming else .2)*sin(t*(5.2 if swimming else 8.)+i-1.1)*move+.16*rest*sin(t*1.3),.12*step*move)
	if slap>=0. and slap<1.1:
		# Everybody under water! Wind up slowly, then bring it down flat.
		tail.rotation.x+=1.05*smoothstep(0.,.5,slap)*(1.-smoothstep(.52,.6,slap))-.16*_during(slap,.56,1.1,.08)
		animal.position.y-=.09*_during(slap,.56,1.1,.12)
		body.rotation.x+=.2*_during(slap,.3,1.1,.2)
		if slap>.58 and not spray[i].emitting:
			spray[i].position=animal.position+animal.basis*Vector3(0,.34,-.85)
			spray[i].emitting=true
	for side in 2:
		var sign=1. if side==0 else -1.
		var foot=animal.get_node("Fuss"+"LR"[side])
		var paw=body.get_node("Pfote"+"LR"[side])
		if swimming:
			# Hind feet drive, front paws stay folded under the chin.
			foot.rotation=Vector3(.55-.75*sign*step*move-.25*sign*step*rest,0,0)
			paw.rotation=Vector3(-.75+.1*sign*step,0,sign*.2)
		else:
			foot.rotation=Vector3(-.6*sign*step*move,sign*-.12*move,0)
			paw.rotation=Vector3(.6*sign*step*move,0,0)
		paw.rotation.x+=-.55*stand-gnaw*(.75+.1*chew)-pack*(.35+.4*sign*pat)
		paw.rotation.z+=sign*.35*maxf(stand,gnaw)
