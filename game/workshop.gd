extends ColorRect
## The match continues. This panel reads the live tower and displays a separate
## model for the hovered choice. Only the host spends tokens and applies changes.
const Towers=preload("res://towers.gd")
const TowerArt=preload("res://tower_art.gd")

var ui
var arena
var player
var uid
var header
var purse
var level_name
var levels=[]
var durability
var health
var stage
var eye
var heading
var effect
var values=[]
var kills
var upgrades
var repair
var sell
var choices=[]
var shown_level=0
var preview
var time=0.

func setup(view,id):
	ui=view
	arena=ui.main.mine
	player=ui.main.camera.player
	uid=id
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	color=Color("081e26a3")
	gui_input.connect(_dismiss)
	var card=PanelContainer.new()
	add_child(card)
	ui.fill(card,Vector2(.5,.5),Vector2.ZERO,Vector2.ZERO)
	card.grow_horizontal=Control.GROW_DIRECTION_BOTH
	card.grow_vertical=Control.GROW_DIRECTION_BOTH
	var frame=ui.style(ui.DARK,28,26)
	frame.shadow_size=26
	frame.shadow_color=Color(0,0,0,.24)
	card.add_theme_stylebox_override("panel",frame)
	var content=VBoxContainer.new()
	card.add_child(content)
	content.add_theme_constant_override("separation",17)
	var top=ui.row(content,20)
	header=ui.label(top,"",30,ui.PAPER,true)
	header.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	purse=ui.label(top,"",19,ui.YELLOW,true)
	purse.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
	_button(top,"Schließen   E",ui.close_workshop,144)
	var row=ui.row(content,22)
	var left=VBoxContainer.new()
	left.add_theme_constant_override("separation",10)
	row.add_child(left)
	level_name=ui.label(left,"",17,ui.YELLOW,true)
	level_name.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
	var ladder=ui.row(left,5)
	ladder.alignment=BoxContainer.ALIGNMENT_CENTER
	for i in 5:
		var step=Panel.new()
		step.custom_minimum_size=Vector2(45,6)
		ladder.add_child(step)
		levels.append(step)
	_preview(left)
	kills=ui.label(left,"",16,ui.MINT,true)
	kills.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
	var side=VBoxContainer.new()
	side.custom_minimum_size.x=442
	side.add_theme_constant_override("separation",9)
	row.add_child(side)
	heading=ui.label(side,"",22,ui.MINT,true)
	effect=ui.label(side,"",17)
	var metrics=ui.row(side,7)
	for title in ["Schaden","Schüsse/s","Reichweite"]:
		var panel=PanelContainer.new()
		panel.add_theme_stylebox_override("panel",ui.style(ui.INK,12,10))
		panel.size_flags_horizontal=Control.SIZE_EXPAND_FILL
		metrics.add_child(panel)
		var col=VBoxContainer.new()
		panel.add_child(col)
		ui.label(col,title,15,ui.MINT)
		values.append(ui.label(col,"",19,ui.PAPER,true))
	durability=ui.label(side,"",16,ui.PAPER,true)
	health=ProgressBar.new()
	health.show_percentage=false
	health.custom_minimum_size.y=8
	health.add_theme_stylebox_override("background",ui.style(ui.INK,5,0))
	health.add_theme_stylebox_override("fill",ui.style(ui.MINT,5,0))
	side.add_child(health)
	upgrades=VBoxContainer.new()
	upgrades.add_theme_constant_override("separation",8)
	side.add_child(upgrades)
	var bottom=ui.row(content,12)
	repair=_button(bottom,"",_order.bind(15),220)
	sell=_button(bottom,"",_order.bind(11),220)
	for b in [repair,sell]: b.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	sell.add_theme_color_override("font_color",ui.PINK)
	refresh(0.)

func _dismiss(event):
	if event is InputEventMouseButton and event.pressed and event.button_index==MOUSE_BUTTON_LEFT:
		accept_event()
		ui.close_workshop()

func _button(parent,title,action,width,accent=false):
	var b=ui.button(parent,title,action,accent)
	b.focus_mode=Control.FOCUS_NONE
	b.add_theme_font_size_override("font_size",16)
	b.custom_minimum_size=Vector2(width,42)
	b.add_theme_color_override("font_disabled_color",Color("acc9c3"))
	b.add_theme_stylebox_override("disabled",ui.style(ui.INK,12,9))
	return b

func _preview(parent):
	var view=SubViewportContainer.new()
	view.custom_minimum_size=Vector2(280,274)
	view.stretch=true
	view.size_flags_vertical=Control.SIZE_EXPAND_FILL
	view.mouse_filter=Control.MOUSE_FILTER_IGNORE
	parent.add_child(view)
	stage=SubViewport.new()
	stage.transparent_bg=true
	stage.own_world_3d=true
	stage.msaa_3d=Viewport.MSAA_4X
	view.add_child(stage)
	eye=Camera3D.new()
	stage.add_child(eye)
	eye.fov=36.
	for side in [1,-1]:
		var sun=DirectionalLight3D.new()
		sun.rotation=Vector3(-.72,.8*side,0.)
		sun.light_energy=1.38 if side>0 else .58
		stage.add_child(sun)

func _show_model(p):
	if preview: preview.art.queue_free()
	preview=p.duplicate()
	preview.at=Vector3.ZERO
	preview.art=Node3D.new()
	stage.add_child(preview.art)
	TowerArt.evolve(arena,preview)
	var h=[1.54,1.77,1.84,1.93,2.24][p.level-1]
	eye.position=Vector3(0,h*2.6,h*3.9)
	eye.look_at(Vector3.UP*h)
	var ahead=p.level>shown_level
	level_name.text=tr("Vorschau   ·   Stufe %d" if ahead else "Stufe %d von 5")%p.level
	for i in 5:
		var tint=ui.YELLOW if i<shown_level else (ui.MINT if i<p.level else ui.LEAF)
		levels[i].add_theme_stylebox_override("panel",ui.style(tint,3,0))
	heading.text=tr(Towers.name_of(p)) if ahead else tr("Aktuelle Werte")
	effect.text=tr(Towers.description(p))
	var current=arena.props[uid]
	var now=_metrics(current)
	var after=_metrics(p)
	for i in values.size():
		var changes=now[i]!=after[i]
		values[i].text=(now[i]+" → " if changes else "")+after[i]+(" m" if i==2 else "")
		values[i].add_theme_color_override("font_color",ui.YELLOW if changes else ui.PAPER)

func _metrics(p):
	return [str(roundi(Towers.damage(p)*(1.+player.perks[1]*.2))),"%.2f"%(1./Towers.delay(p)),str(Towers.reach(p))]

func _options(tower):
	shown_level=tower.level
	header.text=tr(Towers.name_of(tower))
	choices.clear()
	for child in upgrades.get_children():
		upgrades.remove_child(child)
		child.queue_free()
	_show_model(tower)
	if tower.level==5:
		ui.label(upgrades,"Voll ausgebaut",20,ui.YELLOW,true)
		return
	var prompt="Spezialisierung wählen" if tower.level==2 else "Nächste Stufe"
	ui.label(upgrades,tr(prompt)+"   ·   "+tr("%d Marken")%Towers.upgrade_cost(tower),16,ui.YELLOW,true)
	for branch in ([1,2] if tower.level==2 else [0]):
		var next=Towers.next(tower,branch)
		var text=tr(Towers.name_of(next)) if branch else tr("Auf Stufe %d ausbauen")%next.level
		var b=_button(upgrades,text,_order.bind(12+branch if branch else 10),0,not branch)
		b.icon=load("res://icons/%s.png"%next.kind)
		b.expand_icon=true
		b.add_theme_constant_override("icon_max_width",40)
		b.custom_minimum_size.y=62
		b.mouse_entered.connect(_show_model.bind(next))
		b.mouse_exited.connect(_restore)
		choices.append(b)

func _restore():
	if arena.props.has(uid): _show_model(arena.props[uid])

func _order(action):
	if arena.props.has(uid): ui.main.sync.action(action,arena.props[uid].at)

func refresh(dt):
	var tower=arena.props.get(uid)
	if not tower or player.down>0 or player.at.distance_to(tower.at)>45.:
		ui.close_workshop()
		return
	if shown_level!=tower.level: _options(tower)
	time+=dt
	preview.art.rotation.y=-.52+.45*sin(time*1.12)
	TowerArt.idle(preview,dt,time)
	purse.text=tr("%d Marken")%player.gold
	var record=arena.tower_results.get(uid,{})
	kills.text=tr("%d besiegt   ·   %d Schaden")%[record.get("kills",0),roundi(record.get("damage",0))]
	durability.text=tr("Haltbarkeit   %d / %d")%[ceili(tower.hp),tower.maxhp]
	health.value=100.*tower.hp/tower.maxhp
	var price=arena.village.repair_cost(tower)
	repair.text=tr("Reparieren   ·   %d Marken")%price if price else tr("Unbeschädigt")
	repair.disabled=not price or player.gold<price
	sell.text=tr("Verkaufen   ·   +%d Marken")%Towers.refund(tower)
	for b in choices: b.disabled=player.gold<Towers.upgrade_cost(tower)
