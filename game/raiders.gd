extends RefCounted
## Only the host chooses a target, a pair of banks or a throw. Guests replay
## these decisions and interpolate their artwork against the match clock.

var arena
var bombs=[]
var cherries=[]
var decks=[]
var walkways=PackedVector3Array()
var revision=-1

func _init(world):
	arena=world

func drop(bomb):
	bombs.append(bomb)
	if not arena.show_visuals: return
	var target=bomb.to
	var shell=arena.model("kirschbombe")
	arena.add_child(shell)
	var lead=Vector3.ZERO
	var size=1.
	var thrower=_thrower(bomb.from)
	if thrower and thrower.kind in [arena.Thieves.KING,arena.Thieves.BALLOON]:
		lead=arena.to_local(thrower.node.release())-bomb.from
		size=1.17 if thrower.kind==arena.Thieves.KING else .56
	shell.position=bomb.from+lead
	shell.scale=Vector3.ONE*size
	var ring=arena.model("zielring")
	arena.add_child(ring)
	ring.position=target+Vector3.UP*.1
	ring.get_child(0).cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	cherries.append([shell,ring,lead,size])
	if arena.local_side: arena.sound.emit("pfiff")

# The record of a throw names no thrower, so whoever stands at its origin opens
# the hand. The bomb leaves from there and eases onto the shared trajectory.
func _thrower(from:Vector3):
	var thrower
	var best=2.25
	for e in arena.enemies.values():
		if e.kind not in [arena.Thieves.KING,arena.Thieves.BALLOON] and e.role!=arena.Thieves.HUNTER: continue
		var gap=Vector2(e.at.x-from.x,e.at.z-from.z).length_squared()
		if gap<best:
			best=gap
			thrower=e
	return thrower

func tick():
	if dust and not puffs.is_empty(): _dust()
	if dirt and not clods.is_empty(): _dirt()
	for i in range(bombs.size()-1,-1,-1):
		var bomb=bombs[i]
		var t=clampf((arena.age-bomb.start)/1.3,0.,1.)
		if arena.show_visuals:
			var shell=cherries[i][0]
			var ring=cherries[i][1]
			shell.position=bomb.from.lerp(bomb.to,t)+Vector3.UP*9.*t*(1.-t)+cherries[i][2]*(1.-t)*(1.-t)
			# Spins up from the upright pose it had in the hand.
			shell.basis=Basis.from_euler(Vector3(t*TAU*1.5,0,.5*minf(1.,t*4.))).scaled(Vector3.ONE*lerpf(cherries[i][3],1.,minf(1.,t*2.5)))
			ring.scale=Vector3.ONE*(1.-t*.5+.09*sin(t*24.))
			ring.rotation.y=t*2.2
			if t==1.:
				shell.queue_free()
				ring.queue_free()
				cherries.remove_at(i)
				splash(bomb.to,1.35)
		if t<1.: continue
		bombs.remove_at(i)
		if not arena.is_host: continue
		arena.announce(["blast",bomb.to,1.35])
		if arena.props.has(bomb.id) and arena.props[bomb.id].tower>=0:
			arena._damage(bomb.id,bomb.damage,bomb.to)
	if arena.is_host and revision!=arena.dirt_revision:
		revision=arena.dirt_revision
		for i in range(decks.size()-1,-1,-1):
			for p in arena.log_bridges[i]:
				if arena.terrain.floor_at(p.x,p.y+.5,p.z)<p.y-.65:
					arena.announce(["drop_logs",i])
					break

func rebuild():
	walkways.clear()
	for span in arena.log_bridges:
		var length=roundi(span[0].distance_to(span[1]))
		for i in length+1:
			walkways.append(span[0].lerp(span[1],float(i)/length))
	arena.routes.set_walkways(walkways)
	arena.routes_dirty=true

# Two bearers and a row of crosspieces that roll into place one by one.
func lay(deck:Node3D,length:float):
	var kit=arena.model("steg")
	deck.add_child(kit)
	kit.get_node("Traeger").scale.z=length
	var plank=kit.get_node("Querholz")
	plank.hide()
	var count=roundi(length/.29)
	var row=_swarm(plank.mesh,count,deck)
	for i in count:
		var turn=Basis(Vector3.UP,(PI if i*7%3==1 else 0.)+.05*sin(i*2.7))
		row.multimesh.set_instance_transform(i,Transform3D(turn,Vector3(.04*sin(i*4.1),.012*sin(i*3.3)-.012,(i+.5)/count*length-length*.5)))
	deck.create_tween().tween_property(row.multimesh,"visible_instance_count",count,.06*count).from(0)

func _swarm(mesh:Mesh,count:int,parent:Node3D):
	var item=MultiMeshInstance3D.new()
	item.multimesh=MultiMesh.new()
	item.multimesh.transform_format=MultiMesh.TRANSFORM_3D
	item.multimesh.mesh=mesh
	item.multimesh.instance_count=count
	item.multimesh.visible_instance_count=0
	parent.add_child(item)
	return item

# A crown of jam leaps up, runs outwards and collapses.
func splash(at:Vector3,radius:float,wait:=0.):
	var crown=arena.model("welle")
	arena.add_child(crown)
	crown.position=at+Vector3.UP*.04
	crown.rotation.y=at.x+at.z
	crown.scale=Vector3.ONE*.01
	crown.get_child(0).cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var tween=crown.create_tween()
	tween.tween_interval(wait)
	tween.tween_property(crown,"scale",Vector3(.8,1.15,.8)*radius,.13).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tween.tween_property(crown,"scale",Vector3(1.,.8,1.)*radius,.16)
	tween.tween_property(crown,"scale",Vector3(1.12,.01,1.12)*radius,.22).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tween.tween_callback(crown.queue_free)

# The sugar shock of a furious king: two waves and the lawn he stood on.
func shock(at:Vector3):
	splash(at,3.8)
	splash(at,2.3,.12)
	for i in 5: fling(at+Vector3.RIGHT.rotated(Vector3.UP,i*1.26)*1.4,1.7)

# Clods fly on a fixed arc, so one draw shows all of them without any physics.
var dirt:MultiMeshInstance3D
var clods=[]
const MAX_CLODS=128

func fling(at:Vector3,power:float):
	if not dirt:
		dirt=_swarm(_mesh("scholle"),MAX_CLODS,arena)
	if clods.size()<MAX_CLODS/4: clods.append([at,power,arena.age,at.x*7.3+at.z*3.1+arena.age*9.])

func _dirt():
	var index=0
	while clods.size() and arena.age-clods[0][2]>.8: clods.pop_front()
	for clod in clods:
		var t=arena.age-clod[2]
		for i in 4:
			var heading=clod[3]+i*2.1
			var speed=Vector3(cos(heading),2.1+.5*sin(heading*3.),sin(heading))*clod[1]*(1.3+.35*i)
			var size=(.07+.028*i)*clod[1]*smoothstep(.8,.55,t)
			var turn=Basis.from_euler(Vector3(t*(7.+i),heading,t*5.)).scaled(Vector3.ONE*size)
			dirt.multimesh.set_instance_transform(index,Transform3D(turn,clod[0]+speed*t+Vector3.DOWN*8.5*t*t))
			index+=1
	dirt.multimesh.visible_instance_count=index

func _mesh(kind:String) -> Mesh:
	var kit=arena.model(kind)
	var mesh=kit.get_child(0).mesh
	kit.free()
	return mesh

# One draw for the whole column of marching thieves. Each step stirs up two
# puffs that drift away from the boot before they shrink into the grass.
var dust:MultiMeshInstance3D
var puffs=[]
const MAX_DUST=240

func step(at:Vector3):
	if not arena.show_visuals: return
	if not dust:
		dust=_swarm(_mesh("staub"),MAX_DUST,arena)
		dust.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if puffs.size()<MAX_DUST/2: puffs.append(Vector4(at.x,at.y,at.z,arena.age))

func _dust():
	var index=0
	while puffs.size() and arena.age-puffs[0].w>.41: puffs.pop_front()
	for puff in puffs:
		var t=(arena.age-puff.w)/.41
		for side in [-1,1]:
			var r=(1.-t)*(.18+.64*t)*(.93+.19*side)
			var pos=Vector3(puff.x+side*.19*t,puff.y+.04+t*(.24+.085*side),puff.z-.05*side)
			dust.multimesh.set_instance_transform(index,Transform3D(Basis(Vector3.UP,puff.x*5.+side).scaled(Vector3(r*.72,r*.52,r*.52)),pos))
			index+=1
	dust.multimesh.visible_instance_count=index

# A family counts once in the wave's initial census. If an early wave fills
# the whole board, its second child takes the next vacated slot.
var young=[]
func split(e):
	if e.kind==arena.Thieves.SLIME:
		arena.next_thief=maxi(arena.next_thief,e.uid+1)
		for s in [-1,1]:
			var at=e.at+Vector3.RIGHT.rotated(Vector3.UP,e.yaw)*s*.44
			if not is_finite(arena._walk_floor(at)): at=e.at
			young.append([at,roundi(e.full*.24),e.wave])
	while not young.is_empty() and arena.enemies.size()<150:
		var child=young.pop_front()
		while arena.enemies.has(arena.next_thief): arena.next_thief+=1
		arena.announce(["arrive",arena.next_thief,arena.Thieves.SMALL,child[0],child[1],child[2],arena.Thieves.ORDINARY])
		arena.next_thief+=1

func barrage(e):
	var king=e.kind==arena.Thieves.KING
	var hunter=e.role==arena.Thieves.HUNTER
	if king:
		var phase=int(e.hp<=e.full*.67)+int(e.hp<=e.full*.33)
		if phase>e.stage:
			arena.announce(["raider_stage",e.uid,phase])
			arena.announce(["warning","pfiff",e.at])
			e.skill=0.
			# The second and third tier shatter in a short-range sugar shock.
			arena.announce(["blast",e.at,3.8])
			for p in arena.roster.values():
				if p.down<=0 and p.at.distance_squared_to(e.at)<16.:
					p.hp-=15
					if p.hp<=0: p.down=9.
	if e.skill>0.: return
	e.skill=.7
	var targets=[]
	for id in arena.props:
		var p=arena.props[id]
		if p.tower<0: continue
		var distance=e.at.distance_squared_to(p.at)
		if distance<=(256. if hunter else (182. if king else 100.)): targets.append(id)
	if targets.is_empty(): return
	targets.sort_custom(func(x,y):
		if hunter and arena.props[x].level!=arena.props[y].level:
			return arena.props[x].level>arena.props[y].level
		return e.at.distance_squared_to(arena.props[x].at)<e.at.distance_squared_to(arena.props[y].at))
	var count=1+e.stage if king else 1
	for id in targets.slice(0,count):
		var origin=e.at+Vector3.UP*(3.25 if king else .65)
		var bomb={"id":id,"from":origin,"to":arena.props[id].at,"damage":38 if king else 26,"start":arena.age}
		if hunter:
			bomb.from=e.at+Vector3.UP*1.6
			bomb.damage=42+mini(e.wave,30)
		arena.announce(["cherry_bomb",bomb])
	e.skill=4.2 if hunter else (6.-e.stage if king else 5.2)

# One backpack makes one narrow, diggable causeway. Use the same bank
# test as the logger so a clear walk across an existing deck costs nothing.
func fill_trench(e):
	if e.stage!=0 or e.skill>0. or e.at.length()<6.: return
	e.skill=.34
	var span=_crossing(e.at)
	if not span: return
	var steps=roundi(span[0].distance_to(span[1]))
	for i in range(1,steps):
		var center=span[0].lerp(span[1],float(i)/steps)+Vector3.DOWN*1.14
		arena.announce(["earth",center,1.18,true,"fill"])
	arena.announce(["raider_stage",e.uid,1])
	arena.announce(["warning","bau",e.at])

# Cut a walkable tube rather than teleporting past a wall. Leave a strip
# of intact roof beneath the obstacle's footings. Each mole tunnels once.
func _depth(t):
	# Ease into and out of the slope so the mole can walk out of both mouths.
	var depth=maxf(0.,sin(PI*t))
	return 3.37*depth*sqrt(depth)

func burrow(e):
	if e.stage==2 or e.skill>0.: return false
	if e.stage==0:
		e.skill=.75
		if e.at.length()<11. or e.at.length()>38.: return false
		if absf(e.at.y-arena.terrain.height_at(e.at.x,e.at.z))>.6: return false
		var dir=Vector3(-e.at.x,0,-e.at.z).normalized()
		var bank=e.at+dir*7.
		var target=arena.ground(bank.x,bank.z)
		if absf(target.y-e.at.y)>.92 or arena.swimming(target): return false
		for i in range(1,7):
			var q=e.at.lerp(target,i/7.)
			if absf(arena.terrain.height_at(q.x,q.z)-q.y)>.69: return false
		e.start=e.at
		e.target=target
		e.drill=-1
		e.skill=0.
		arena.announce(["raider_stage",e.uid,1])
		arena.announce(["warning","loeffel",e.at])
	var t=clampf(-e.skill/3.35,0.,1.)
	var at=e.start.lerp(e.target,t)
	at.y-=_depth(t)
	e.yaw=atan2(e.target.x-e.start.x,e.target.z-e.start.z)
	for i in range(e.drill+1,mini(12,floori(t*12)+1)+1):
		var s=i/12.
		var center=e.start.lerp(e.target,s)+Vector3.UP*(.88-_depth(s))
		arena.announce(["earth",center,1.12,false,"burrow"])
		e.drill=i
	e.at=at
	if t>=1.: arena.announce(["raider_stage",e.uid,2])
	return true

func harvest(e,speed,dt):
	if e.at.length()<4.: return false
	if e.stage==1:
		if e.skill>0.: return true
		arena.announce(["raider_stage",e.uid,0])
		var tree=arena.props.get(e.tree)
		if tree and tree.parts.has("B_1"):
			var at=tree.body.transform*tree.parts.B_1.form.bounds.get_center()
			arena._damage(e.tree,80,at)
			if not tree.parts.has("B_1"): arena.announce(["timber",e.uid,true])
		e.skill=.6
		e.tree=-1
		return false
	if e.skill>0.: return false
	if e.timber:
		e.skill=.34
		var span=_crossing(e.at)
		if span:
			arena.announce(["timber",e.uid,false])
			arena.announce(["lay_logs",span[0],span[1]])
			arena.announce(["warning","bau",e.at])
			e.skill=6.
		return false
	if not arena.props.has(e.get("tree",-1)):
		var best=6.5
		e.tree=-1
		for uid in arena.props:
			var p=arena.props[uid]
			if p.kind not in arena.Structure.TREES or not p.parts.has("B_1"): continue
			var distance=e.at.distance_to(p.at)
			if distance<best and absf(p.at.y-e.at.y)<1.15:
				best=distance
				e.tree=uid
		if e.tree<0:
			e.skill=1.
			return false
	var tree=arena.props[e.tree]
	var delta=tree.at-e.at
	e.yaw=atan2(delta.x,delta.z)
	if delta.length()<1.56:
		arena.announce(["raider_stage",e.uid,1])
		e.skill=.91
		return true
	var next=e.at.move_toward(tree.at,speed*dt)
	next.y=arena._walk_floor(next)
	if absf(next.y-e.at.y)>.46:
		e.tree=-1
		e.skill=2.
		return false
	e.at=next
	return true

func _crossing(at):
	var start=arena.ground(roundf(at.x),roundf(at.z))
	if absf(at.y-start.y)>.58: return null
	for dir in [Vector3.BACK,Vector3.RIGHT,Vector3.LEFT,Vector3.FORWARD]:
		if dir.dot(start)>0.: continue
		var near=start+dir
		if arena.terrain.height_at(near.x,near.z)>start.y-.88: continue
		if arena._walk_floor(near)>start.y-.88: continue
		for length in range(2,9):
			var end=start+dir*length
			end.y=arena.terrain.height_at(end.x,end.z)
			if end.y<start.y-.48: continue
			if end.y<=start.y+.48 and end.length()<start.length():
				var top=maxf(start.y,end.y)+.14
				start.y=top
				end.y=top
				return [start,end]
			break
	return null
