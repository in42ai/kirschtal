extends RefCounted
## Take twigs from a bank, then pack mud below each new bundle. The oblique
## ridges leave a swimming channel open on alternating sides of the creek.

const BANKS=[Vector3(44,-1,37.28),Vector3(67,-1,27.56)]
const PERIOD=13.
const PACKS=4
const RADIUS=1.14

var arena
var animals=[]
var bundles=[]

func _init(world):
	arena=world

func setup():
	if not arena.show_visuals: return
	for i in BANKS.size():
		var animal=arena.model("biber")
		arena.add_child(animal)
		animals.append(animal)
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

func _animate():
	var t=arena.age
	for i in BANKS.size():
		var animal=animals[i]
		var side=1.-2.*i
		var stage=t/PERIOD-i*.45
		var trip=clampi(floori(stage),0,PACKS-1)
		var phase=fposmod(stage,1.)
		var home=BANKS[i]+Vector3(-2.87,0,-side*.31)
		var working=stage>=0. and stage<PACKS
		if working and phase<=.35: trip=maxi(trip-1,0)
		var site_pos=site(i,trip)
		site_pos.y=home.y
		var face=home.direction_to(site_pos)
		var target=site_pos-face*.87
		var at:Vector3
		var nose:Vector3
		if working:
			var approach=smoothstep(.35,.91,phase)
			var progress=approach if phase>.35 else 1.-smoothstep(.0,.32,phase)
			at=home.lerp(target,progress)
			nose=face.rotated(Vector3.UP,PI*(smoothstep(.0,.05,phase)-smoothstep(.31,.38,phase)))
		else:
			# The idle swim meets the work route at the same point and heading.
			var angle=(stage if stage<0. else stage-PACKS)*PERIOD*.61
			var out=Vector3.UP.cross(face)*side
			at=target+out*(1.-cos(angle))*1.15+face*1.35*sin(angle)
			nose=out*sin(angle)*1.15+face*1.35*cos(angle)
		var bank=arena.terrain.height_at(at.x,at.z)
		var swimming=bank< -1.25 and arena.terrain.voxels.in_water(at.x,at.z)
		var kick=sin(t*8.+i)
		at.y=-1.32+kick*.041 if swimming else bank+absf(kick)*.026
		animal.visible=is_finite(at.y)
		if animal.visible:
			animal.position=at
			animal.rotation.y=atan2(nose.x,nose.z)
			animal.get_node("Schwanz").rotation.x=.32*kick
			animal.get_node("Kopf").rotation.x=.098*kick+.48*smoothstep(.9,1.,phase) if working else .15*kick
			animal.get_node("Kopf/Ast").visible=working and phase>.32
			for suffix in ["L","R"]:
				animal.get_node("Pfote"+suffix).rotation.x=.52*kick
				animal.get_node("Fuss"+suffix).rotation.x=-.67*kick
				kick*=-1.
		for j in PACKS:
			var bundle=bundles[i][j]
			var pos=site(i,j)
			var y=arena.terrain.height_at(pos.x,pos.z)
			bundle.visible=stage>=j+1 and absf(y-pos.y-RADIUS)<.18
			if bundle.visible:
				bundle.position=Vector3(pos.x,y-.1,pos.z)
				bundle.rotation.y=j*.76
