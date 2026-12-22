extends Node3D
## A local, purely visual celebration. The host decides which wave was cleared.
const TITLES=["","Bronze","Silber","Gold","Diamant","Legendär"]
const TINTS=[Color("ffdf80"),Color("ffae76"),Color("e1f3ff"),Color("ffcb44"),Color("7dfaff"),Color("ffaaef")]
const SHELLS=[Vector3(-3.3,2.4,-1.7),Vector3(3.2,2.8,-1.),Vector3(.1,3.8,-3.6)]
const SPARKS=34
const TAIL=3
const DURATION=3.25

var sign
var sparks:MultiMeshInstance3D
var time=0.
var pending_record=0

static func _tier(wave:int)->int:
	return clampi(wave/10,0,TITLES.size()-1)

static func title(wave:int)->String:
	return TITLES[_tier(wave)]

func _ready():
	set_process(false)

func play(wave:int,record:bool,milestone:bool=true):
	var cleared=milestone and wave>0 and wave%5==0
	if not cleared and not record: return
	var arena=get_parent()
	if not arena.show_visuals: return
	if not cleared:
		# The normal announcement already shows the wave number. Repeat it
		# only when auto-start queues this record behind a celebration.
		if is_processing() and sparks.visible: pending_record=wave
		else: _show(0,tr("Neuer Rekord!"),"",false)
		return
	var tier=_tier(wave) if wave%10==0 else 0
	var caption=tr("Festbonus  ·  F1 – F3")
	if tier>0: caption=tr(TITLES[tier])+"  ·  "+caption
	if record: caption+="  ·  "+tr("Neuer Rekord!")
	_show(tier,tr("Welle %d geschafft!")%wave,caption,true)
	arena.guard.cheer_at=arena.age
	arena.sound.emit("bellen")

func _show(tier,heading,caption,fireworks):
	if not sign: _setup()
	sign.present(tier,heading,caption)
	sparks.multimesh.visible_instance_count=0
	sparks.visible=fireworks
	time=0.
	set_process(true)

func _setup():
	var overlay=CanvasLayer.new()
	overlay.layer=0 # Keep the HUD and pause menu in front.
	add_child(overlay)
	sign=Insignia.new()
	overlay.add_child(sign)
	sign.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	sign.mouse_filter=Control.MOUSE_FILTER_IGNORE
	sparks=MultiMeshInstance3D.new()
	sparks.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var mm=MultiMesh.new()
	mm.transform_format=MultiMesh.TRANSFORM_3D
	mm.use_colors=true
	mm.instance_count=SHELLS.size()*SPARKS*TAIL
	mm.visible_instance_count=0
	var bead=SphereMesh.new()
	bead.radial_segments=6
	bead.rings=2
	var light=StandardMaterial3D.new()
	light.vertex_color_use_as_albedo=true
	light.vertex_color_is_srgb=true
	light.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	light.albedo_color=Color(1.12,1.12,1.12)
	bead.material=light
	mm.mesh=bead
	sparks.multimesh=mm
	add_child(sparks)

func _process(dt):
	time+=dt
	sign.position.y=288.+18.*(1.-smoothstep(0.,.31,time))-10.*smoothstep(2.6,DURATION,time)
	sign.modulate.a=smoothstep(0.,.19,time)*(1.-smoothstep(2.5,DURATION,time))
	if sparks.visible: _fireworks(dt)
	if time<DURATION: return
	var record=pending_record
	hide_banner()
	if record: _show(0,tr("Neuer Rekord!"),tr("Welle %d")%record,false)

func hide_banner():
	pending_record=0
	set_process(false)
	if sign: sign.hide()
	if sparks: sparks.hide()

func _streak(index,at:Vector3,v:Vector3,size,color):
	var basis=Basis.looking_at(v,Vector3.RIGHT if absf(v.normalized().y)>.98 else Vector3.UP)
	var scale=Vector3(size,size,size*(1.2+v.length()*.54))
	sparks.multimesh.set_instance_transform(index,Transform3D(basis.scaled_local(scale),at))
	sparks.multimesh.set_instance_color(index,color)

func _fireworks(dt):
	var index=0
	var shades=[Color("ff1852"),Color("00bdb4"),TINTS[sign.tier]]
	for i in SHELLS.size():
		var age=time-(.54+.52*i)
		if age<-.4 or age>1.3: continue
		var point=SHELLS[i]
		if age<0.:
			var start=Vector3(point.x*.62,.12,point.z*.58)
			for j in 6:
				var t=1.+age*2.5-j*.049
				if t<0.: break
				_streak(index,start.lerp(point,t),point-start,.12-.016*j,TINTS[0])
				index+=1
			continue
		if age<dt: get_parent().sound.emit("plopp")
		# A Fibonacci sphere gives even bursts from above and from the ground.
		# Trailing embers follow the same gravitational arc as the bright tips.
		for j in SPARKS:
			var y=2.*(j+.5)/SPARKS-1.
			var r=sqrt(1.-y*y)
			var angle=j*2.39996+i
			var v=Vector3(r*cos(angle),y,r*sin(angle))*(2.1+.44*(j%4))
			var fade=1.-smoothstep(.45,1.+.1*(j%4),age)
			if fade==0.: continue
			for k in TAIL:
				var t=age-k*.042
				if t<0.: break
				var at=point+v*t-Vector3.UP*(2.2*t*t)
				if at.y<.14: continue
				var color=Color("fff6bb") if k==0 and j%2==0 else shades[i]
				_streak(index,at,v-Vector3.UP*(4.4*t),(.099-.028*k)*fade,color)
				index+=1
	sparks.multimesh.visible_instance_count=index

class Insignia extends Control:
	const INK=Color("122533")
	var tier:int
	var heading:String
	var caption:String
	var font=FontVariation.new()

	func present(rank,top,bottom):
		tier=rank
		heading=top
		caption=bottom
		font.base_font=ThemeDB.fallback_font
		font.variation_embolden=.78
		modulate.a=0.
		show()
		queue_redraw()

	func _draw():
		var width=maxf(font.get_string_size(heading,HORIZONTAL_ALIGNMENT_LEFT,-1,33).x,
			font.get_string_size(caption,HORIZONTAL_ALIGNMENT_LEFT,-1,21).x)+10.
		var x=44. if tier else 0.
		_text(heading,Vector2(x-width*.5,-1),width,33,Color("fff7de"))
		if caption: _text(caption,Vector2(x-width*.5,29),width,21,TINTS[tier])
		if tier:
			draw_set_transform(Vector2(-width*.5-6,-6))
			_medal()
		elif not caption:
			for s in [-1,1]:
				_sparkle(Vector2((width*.5+19)*s,-13),15.,INK)
				_sparkle(Vector2((width*.5+19)*s,-13),11.,TINTS[0])

	func _sparkle(at,radius,color):
		var star=PackedVector2Array()
		for i in 8:
			star.append(at+Vector2.UP.rotated(i*PI/4.)*radius*(1. if i%2==0 else .32))
		draw_colored_polygon(star,color)

	func _text(value,at,width,px,color):
		draw_string_outline(font,at+Vector2.DOWN*2,value,HORIZONTAL_ALIGNMENT_CENTER,width,px,8,Color("00000055"))
		draw_string_outline(font,at,value,HORIZONTAL_ALIGNMENT_CENTER,width,px,5,INK)
		draw_string(font,at,value,HORIZONTAL_ALIGNMENT_CENTER,width,px,color)

	func _disc(at,radius,color):
		draw_circle(at,radius,color,true,-1.,true)

	func _medal():
		var enamel=TINTS[tier]
		var shadow=enamel.darkened(.43)
		# Notched ribbons, a cut metal rim and the cherry pair from the bowl.
		for s in [-1,1]:
			var ribbon=PackedVector2Array([Vector2(2*s,20),Vector2(18*s,10),
				Vector2(31*s,42),Vector2(19*s,39),Vector2(13*s,49)])
			draw_colored_polygon(ribbon,Color("d82e54"))
			ribbon.append(ribbon[0])
			draw_polyline(ribbon,INK,3.,true)
			draw_line(Vector2(15*s,24),Vector2(21*s,37),enamel,3.,true)
		_disc(Vector2.DOWN,36.,INK)
		_disc(Vector2.ZERO,33.,shadow)
		_disc(Vector2.UP*2,31.,enamel)
		draw_arc(Vector2.ZERO,29.,PI,PI*1.7,24,Color("fff9e6"),3.,true)
		_disc(Vector2.ZERO,25.,INK)
		_disc(Vector2.ZERO,22.,shadow)
		_disc(Vector2.UP,21.,enamel.darkened(.17))
		for s in [-1,1]:
			var cherry=Vector2(8*s,6)
			draw_line(cherry,Vector2(3,-11),INK,3.,true)
			_disc(cherry,8.5,INK)
			_disc(cherry,6.6,Color("ef3056"))
			_disc(cherry-Vector2(2,2),1.9,Color.WHITE)
		draw_colored_polygon(PackedVector2Array([Vector2(3,-11),Vector2(-3,-16),
			Vector2(-13,-15),Vector2(-7,-9)]),Color("99e44f"))
		for s in [-1,1]:
			_sparkle(Vector2(27*s,-18*s),10.,Color("fffee0"))
		if tier==5:
			var crown=PackedVector2Array([Vector2(-14,-28),Vector2(-19,-46),Vector2(-7,-40),
				Vector2(0,-52),Vector2(7,-40),Vector2(19,-46),Vector2(14,-28)])
			draw_colored_polygon(crown,Color("ffcb44"))
			crown.append(crown[0])
			draw_polyline(crown,INK,3.,true)
			_disc(Vector2(0,-37),3.,Color("cf2e86"))
