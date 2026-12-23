extends RefCounted
## What the village does for the players. A building helps while at least half of it stands.
## After that a sign on its plot takes tokens to put it up again.

const Merchant=preload("res://merchant.gd")
const Towers=preload("res://towers.gd")
const TITLES={"markt":"Marktstand","glockenturm":"Glockenturm","backstube":"Backstube","scheune":"Scheune"}
const PRICE={"markt":30,"glockenturm":50,"backstube":50,"scheune":50}
const LOST={
	"markt":"Kein Marktstand steht mehr. Der Festladen bleibt zu.",
	"glockenturm":"Der Glockenturm ist zerstört. Niemand meldet mehr, woher die Diebe kommen.",
	"backstube":"Die Backstube ist zerstört. Dort heilt niemand mehr.",
	"scheune":"Alle Scheunen sind zerstört. Turmreparaturen kosten wieder den vollen Preis.",
}
const LANES=["Schlucht","Hofweg","Kirschgärten"]
# From the plot of a fallen building, from the warm oven, health per second.
const REACH=10.
const WARMTH=13.
const BREAD=4.
# The bell warns this many seconds before a wave, and the signs on the lanes stay up as long.
const WARNING=10.

var arena
var sites={}
var working={}
var merchant
var tolled=0
var rung=-99.
var posts=[]

func _init(world):
	arena=world

func setup():
	for uid in arena.props:
		var p=arena.props[uid]
		if p.kind in PRICE:
			sites[uid]={"kind":p.kind,"at":p.at,"yaw":p.body.rotation.y,"extent":p.extent,"whole":p.parts.size(),"sign":null}
	if arena.show_visuals:
		merchant=Merchant.new()
		arena.add_child(merchant)
		merchant.setup(arena)
	refresh()

func stands(uid):
	return arena.props.has(uid) and arena.props[uid].parts.size()*2>=sites[uid].whole

func works(kind):
	return working.get(kind,false)

# Every peer sees the same walls, so nobody needs to be told what still works.
func refresh():
	working.clear()
	var stall=null
	for uid in sites:
		var site=sites[uid]
		var up=stands(uid)
		if up: working[site.kind]=true
		if up and site.kind=="markt" and stall==null: stall=site
		if arena.show_visuals and up!=(site.sign==null): _sign(site,up)
	if not merchant: return
	# He serves beside the counter, the awning would hide him from above.
	if stall: merchant.place(stall.at+Vector3(2.5,0,.45).rotated(Vector3.UP,stall.yaw),stall.yaw)
	else: merchant.leave()

func _sign(site,up):
	if up:
		site.sign.queue_free()
		site.sign=null
		return
	site.sign=arena.model("bauschild")
	arena.add_child(site.sign)
	var front=Vector3(0,0,site.extent.z+2.6).rotated(Vector3.UP,site.yaw)
	site.sign.position=arena.ground(site.at.x+front.x,site.at.z+front.z)
	site.sign.rotation.y=site.yaw

func tick(dt):
	var before=working.duplicate()
	refresh()
	for kind in before:
		if not works(kind) and arena.local_side: arena.notice.emit(arena.multiplayer.get_unique_id(),LOST[kind])
	if not arena.is_host or not works("backstube"): return
	for p in arena.roster.values():
		if p.down<=0 and p.hp<100 and warm(p.at): p.hp=minf(100.,p.hp+BREAD*dt)

func warm(at:Vector3):
	for uid in sites:
		if sites[uid].kind=="backstube" and at.distance_to(sites[uid].at)<WARMTH and stands(uid): return true
	return false

func repair_cost(tower):
	var price=Towers.repair_cost(tower)
	return ceili(price*.5) if works("scheune") else price

# The plot of the nearest fallen building in reach, or -1.
func plot(at:Vector3):
	var best=REACH
	var found=-1
	for uid in sites:
		var d=at.distance_to(sites[uid].at)
		if d<best and not stands(uid):
			best=d
			found=uid
	return found

func obstacle(uid):
	var site=sites[uid]
	for corner in [Vector2.ZERO,Vector2(-1,-1),Vector2(1,-1),Vector2(-1,1),Vector2(1,1)]:
		var spot=site.at+Vector3(corner.x*site.extent.x,0,corner.y*site.extent.z).rotated(Vector3.UP,site.yaw)
		if absf(arena.terrain.floor_at(spot.x,site.at.y+.7,spot.z)-site.at.y)>.7: return "Der Bauplatz ist nicht eben"
	for p in arena.roster.values():
		if _inside(site,p.at,.4): return "Hier steht jemand"
	for e in arena.enemies.values():
		if _inside(site,e.at,.6): return "Weg besetzt"
	for id in arena.props:
		var p=arena.props[id]
		if id!=uid and not _rubble(p,uid) and _inside(site,p.at,minf(p.extent.x,p.extent.z)): return "Platz belegt"
	return ""

func _inside(site,at,margin):
	var offset=(at-site.at).rotated(Vector3.UP,-site.yaw).abs()
	return offset.x<site.extent.x+margin and offset.z<site.extent.z+margin and offset.y<site.extent.y*2.

func _rubble(p,uid):
	return p.kind=="schutt" and p.piece.get("source",-1)==uid

# The old walls and their rubble go into the new building.
func rebuild(uid):
	for id in arena.props.keys():
		if id==uid or _rubble(arena.props[id],uid): arena.erase(id)
	for id in arena.debris.moving.keys():
		if arena.debris.moving[id].get("source",-1)==uid:
			arena.debris.moving[id].body.queue_free()
			arena.debris.moving.erase(id)
	var site=sites[uid]
	arena.put(site.kind,site.at,site.yaw,0,uid)
	refresh()
	if arena.show_visuals:
		arena.debris.Dust.burst(arena,site.at+Vector3.UP,"wood",3.)
		if site.kind=="markt": merchant.cheer()

# Which lanes the next thieves take. Without the bell nobody knows.
func approach():
	if not works("glockenturm"): return []
	return range(arena.gate_count()).map(func(i): return (arena.lane+i)%3)

func toll():
	if tolled==arena.wave or not works("glockenturm"): return
	tolled=arena.wave
	rung=arena.age
	if arena.local_side:
		var peal=arena.create_tween()
		for i in 3:
			peal.tween_callback(arena.sound.emit.bind("glocke"))
			peal.tween_interval(.95)
	if not arena.show_visuals: return
	for lane in approach():
		var post=Sprite3D.new()
		arena.add_child(post)
		post.texture=preload("res://icons/dieb.png")
		post.billboard=BaseMaterial3D.BILLBOARD_ENABLED
		post.no_depth_test=true
		post.render_priority=10
		# As large on the screen from every corner of the square.
		post.fixed_size=true
		post.pixel_size=.15/post.texture.get_width()
		var road=arena.Map.ROADS[lane]
		var spot=road[int(2.*arena.Map.SQUARE)]
		post.position=arena.ground(spot.x,spot.y)+Vector3.UP*5.
		posts.append(post)

func render(dt,player):
	# The title screen shows the valley without a match.
	if not merchant: return
	merchant.animate(dt,player.at if player else null)
	var time=arena.age-rung
	for i in posts.size():
		# The building view draws the whole lanes instead.
		posts[i].visible=not player or not player.art.visible
		posts[i].offset.y=18.*absf(sin(time*3.+i))
		posts[i].modulate.a=clampf(WARNING-time,0.,1.)
	if time>WARNING:
		for post in posts: post.queue_free()
		posts.clear()
	if time>6.: return
	for uid in sites:
		if sites[uid].kind!="glockenturm" or not arena.props.has(uid): continue
		var art=arena.props[uid].art
		var fade=1.-smoothstep(3.5,6.,time)
		var big=art.find_child("Glocke",true,false)
		if big: big.rotation.x=.55*fade*sin(time*TAU/1.9)
		var small=art.find_child("Gloeckchen",true,false)
		if small: small.rotation.z=.6*fade*sin(time*TAU/1.35)
