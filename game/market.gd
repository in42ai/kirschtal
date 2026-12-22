extends PanelContainer
## Interactive fitting room. The viewport shares meshes, never live player nodes.
const Fair=preload("res://fair.gd")
const Avatar=preload("res://avatar.gd")
const GUN_HINTS=["Schnelles Dauerfeuer","Sieben Kerne pro Schuss","Durchschlägt bis zu drei Diebe","Bremst getroffene Diebe"]
var ui
var hero
var player
var coins
var actions=[]
var hover=-1
var fitted=Vector3i(-1,-1,-1)
var time=0.

func setup(view):
	ui=view
	player=ui.main.camera.player
	var card=ui.style(ui.DARK,31,29)
	card.shadow_size=22
	card.shadow_color=Color(0,0,0,.25)
	add_theme_stylebox_override("panel",card)
	ui.fill(self,Vector2(.5,.5),Vector2.ZERO,Vector2.ZERO)
	grow_horizontal=Control.GROW_DIRECTION_BOTH
	grow_vertical=Control.GROW_DIRECTION_BOTH
	var column=VBoxContainer.new()
	add_child(column)
	column.add_theme_constant_override("separation",14)
	var top=ui.row(column)
	ui.label(top,"Festladen",35,ui.PAPER,true).size_flags_horizontal=Control.SIZE_EXPAND_FILL
	coins=ui.label(top,"",22,ui.YELLOW,true)
	coins.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
	var content=ui.row(column,25)
	var stage=SubViewportContainer.new()
	stage.custom_minimum_size=Vector2(424,460)
	stage.stretch=true
	content.add_child(stage)
	_preview(stage)
	var categories=VBoxContainer.new()
	content.add_child(categories)
	categories.add_theme_constant_override("separation",7)
	for i in Fair.ITEMS.size():
		if i in [0,2,4]:
			ui.label(categories,["Hüte","Kostüme","Pistolen   ·   Rechtsklick wirft ein Ei"][i/2],16,ui.MINT,true)
		var line=ui.row(categories,20)
		var names=VBoxContainer.new()
		line.add_child(names)
		names.custom_minimum_size.x=280
		ui.label(names,Fair.TITLES[i],18,ui.PAPER,true)
		if i>=4:
			ui.label(names,GUN_HINTS[i-4],14,ui.MINT)
		var button=ui.button(line,"",_buy.bind(i))
		button.focus_mode=Control.FOCUS_NONE
		button.mouse_filter=Control.MOUSE_FILTER_PASS
		button.custom_minimum_size=Vector2(160,42)
		button.add_theme_font_size_override("font_size",16)
		line.mouse_entered.connect(_try_on.bind(i))
		line.mouse_exited.connect(_try_on.bind(-1))
		actions.append(button)
	var bottom=ui.row(column,14)
	ui.label(bottom,"Gilt für diese Partie",16,ui.MINT).size_flags_horizontal=Control.SIZE_EXPAND_FILL
	ui.button(bottom,"Weiter   G",ui.main.resume,true).custom_minimum_size.x=160
	refresh(0.)

func _preview(stage):
	var viewport=SubViewport.new()
	viewport.own_world_3d=true
	viewport.transparent_bg=true
	viewport.msaa_3d=Viewport.MSAA_4X
	stage.add_child(viewport)
	var eye=Camera3D.new()
	viewport.add_child(eye)
	eye.fov=38.
	eye.position=Vector3(0,1.51,4.2)
	eye.look_at(Vector3(0,.94,0))
	for side in [1,-1]:
		var sun=DirectionalLight3D.new()
		sun.rotation=Vector3(-.62,side*.8,0.)
		sun.light_energy=1.27 if side>0 else .63
		viewport.add_child(sun)
	hero=Avatar.create(ui.main.mine,0,player.index,"")
	viewport.add_child(hero)
	hero.get_node("Name").hide()
	var podium=Node3D.new()
	viewport.add_child(podium)
	var stage_mesh=CylinderMesh.new()
	stage_mesh.top_radius=.81
	stage_mesh.bottom_radius=.89
	stage_mesh.height=.1
	ui.main.mine.shape(podium,stage_mesh,Vector3(0,-.05,0),ui.LEAF)
	var ring=TorusMesh.new()
	ring.inner_radius=.773
	ring.outer_radius=.806
	ui.main.mine.shape(podium,ring,Vector3.ZERO,ui.YELLOW)

func _try_on(item):
	hover=item

func _buy(item):
	ui.main.sync.choose(item)
	hover=-1
	refresh(0.)

func refresh(dt):
	time+=dt
	var turn=.94+.2*sin(time*1.35) if hover>=4 else -.12+.41*sin(time*1.35)
	hero.rotation.y=lerp_angle(hero.rotation.y,turn,minf(1.,dt*10.))
	hero.get_node("Oberkoerper").position.y=Avatar.WAIST+.012*sin(time*3.)
	var worn=player.worn
	if hover>=0: worn[Fair.category(hover)]=hover+1
	if fitted!=worn:
		fitted=worn
		Avatar.dress(hero,worn,player.index)
		Avatar._pose(hero.get_node("Oberkoerper/Werkzeug"),0.,0,false,0.,0.)
	coins.text=tr("%d Marken")%player.gold
	for i in actions.size():
		var own=bool(player.owned & (1<<i))
		actions[i].disabled=not own and player.gold<Fair.PRICE[i]
		var active=player.worn[Fair.category(i)]==i+1
		if not own: actions[i].text=tr("%d Marken")%Fair.PRICE[i]
		elif active: actions[i].text=tr("Zur Kirschpistole" if i>=4 else "Ablegen")
		else: actions[i].text=tr("Anlegen")
