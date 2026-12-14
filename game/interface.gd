extends CanvasLayer

const INK=Color("173635")
const DARK=Color("102c2df4")
const LEAF=Color("27544e")
const PAPER=Color("fff0cc")
const MINT=Color("b8e4ae")
const YELLOW=Color("ffd46c")
const RED=Color("bf2947")
const PINK=Color("ff9093")
const ICONS=["pfluecker","graben","erdwall","muehle","gelee","besen","brause","kern","apfel","ei"]
const USAGE=["Diebe und Hindernisse treffen","Ziehen zum Graben · B für Holzstütze · Rechtsklick für Erdwall",
	"Ziehen zum Formen · Rechtsklick zum Graben","Trifft einzelne Bodendiebe","Bremst Gruppen",
	"Fängt Deckelsegler ab","Sprengt Krater · Vorsicht bei eigenen Bauten","Ein Riesenkern pro Welle",
	"∞  Halten für Dauerfeuer · Rechts halten zum Auffüllen mit Erde",
	"∞  Halten zum Rollen · Platzt bei Feindkontakt und hinterlässt eine Delle"]

var main
var root
var stack
var status
var tools=[]
var cash
var help
var phase
var launch
var automatic
var mode
var wheel
var life
var timer=0.
var marker
var stats
var lineup
var mute_button

func _ready():
	main=get_parent()
	root=Control.new()
	add_child(root)
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter=Control.MOUSE_FILTER_IGNORE

static func style(color:Color,radius:int=18,pad:int=12):
	var s=StyleBoxFlat.new()
	s.bg_color=color
	s.set_corner_radius_all(radius)
	s.set_content_margin_all(pad)
	return s

func fill(node:Control,anchor:Vector2,offset:Vector2,extent:Vector2):
	node.anchor_left=anchor.x
	node.anchor_top=anchor.y
	node.anchor_right=anchor.x
	node.anchor_bottom=anchor.y
	node.offset_left=offset.x
	node.offset_top=offset.y
	node.offset_right=offset.x+extent.x
	node.offset_bottom=offset.y+extent.y

func label(parent,text,font_size=20,color=PAPER,bold=false):
	var l=Label.new()
	l.text=tr(text)
	l.add_theme_font_size_override("font_size",font_size)
	l.add_theme_color_override("font_color",color)
	if bold:
		var font=FontVariation.new()
		font.base_font=ThemeDB.fallback_font
		font.variation_embolden=.65
		l.add_theme_font_override("font",font)
	l.mouse_filter=Control.MOUSE_FILTER_IGNORE
	parent.add_child(l)
	return l

func button(parent,text,callable,accent=false):
	var b=Button.new()
	b.text=tr(text)
	b.mouse_default_cursor_shape=Control.CURSOR_POINTING_HAND
	b.custom_minimum_size.y=52
	b.add_theme_font_size_override("font_size",20)
	var colors=[YELLOW,Color("ffe5a0"),Color("e7a640")] if accent else [LEAF,Color("387065"),INK]
	for i in 3:
		b.add_theme_stylebox_override(["normal","hover","pressed"][i],style(colors[i],13,9))
		b.add_theme_color_override(["font_color","font_hover_color","font_pressed_color"][i],INK if accent else PAPER)
	b.pressed.connect(callable)
	parent.add_child(b)
	return b

func row(parent,gap=10):
	var line=HBoxContainer.new()
	line.add_theme_constant_override("separation",gap)
	parent.add_child(line)
	return line

func reset():
	mute_button=null
	for n in root.get_children():
		root.remove_child(n)
		n.queue_free()
	Input.mouse_mode=Input.MOUSE_MODE_VISIBLE
	tools.clear()
	timer=0

func menu(title,sub):
	reset()
	var panel=PanelContainer.new()
	var bg=style(DARK,34,36)
	bg.shadow_color=Color(0,0,0,.24)
	bg.shadow_size=24
	panel.add_theme_stylebox_override("panel",bg)
	root.add_child(panel)
	panel.custom_minimum_size.x=442
	panel.grow_vertical=Control.GROW_DIRECTION_BOTH
	fill(panel,Vector2(0,.5),Vector2(68,0),Vector2(442,1))
	stack=VBoxContainer.new()
	stack.add_theme_constant_override("separation",13)
	panel.add_child(stack)
	label(stack,"K I R S C H T A L     /     D O R F F E S T",15,MINT,true)
	var heading=label(stack,title,51 if title.contains("\n") else 36,PAPER,true)
	heading.add_theme_constant_override("line_spacing",-8)
	if sub:
		var tagline=label(stack,sub,18,MINT)
		tagline.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
	status=label(stack,"",17,PINK)
	status.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
	status.visible=false

func home():
	menu("Kirschen\nfür Knödel","Neun Wellen. Eine Schüssel. Ein sehr hungriger Hund.")
	button(stack,"Solo spielen",main.solo,true)
	button(stack,"Mit KI spielen",main.local_party)
	button(stack,"Multiplayer",multiplayer_menu)
	button(stack,"Einstellungen",settings)
	var buttons=row(stack)
	button(buttons,"Steuerung",guide).size_flags_horizontal=Control.SIZE_EXPAND_FILL
	button(buttons,"Beenden",main.close_game).size_flags_horizontal=Control.SIZE_EXPAND_FILL

func multiplayer_menu():
	menu("Multiplayer","Bis zu 16 Spieler im Koop oder im Duell. Die KI kann freie Plätze übernehmen.")
	label(stack,"Internet über Nostr",18,YELLOW,true)
	button(stack,"Internetspiel eröffnen",main.host_nostr,true)
	button(stack,"Mit Code beitreten",nostr_join)
	label(stack,"Im selben WLAN oder LAN",18,YELLOW,true)
	button(stack,"LAN-Spiel eröffnen",main.host_lan)
	var line=row(stack)
	var ip=LineEdit.new()
	ip.placeholder_text=tr("IP des Hosts")
	ip.add_theme_font_size_override("font_size",19)
	ip.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	line.add_child(ip)
	var join=button(line,"Beitreten",func():
		if not main.room.local_ip(ip.text.strip_edges()):
			note("Gib die lokale IPv4-Adresse aus der Lobby des Hosts ein.")
			ip.grab_focus()
			return
		main.join_lan(ip.text))
	ip.text_submitted.connect(func(_value): join.pressed.emit())
	button(stack,"Eigener Raumdienst …",private_room).add_theme_font_size_override("font_size",17)
	button(stack,"Zurück",home)

func nostr_join():
	menu("Mit Code beitreten","Füge den Einladungscode aus der Lobby des Hosts ein. Groß- und Kleinschreibung zählen.")
	var line=row(stack)
	var field=LineEdit.new()
	field.placeholder_text=tr("Einladungscode")
	field.add_theme_font_size_override("font_size",18)
	field.custom_minimum_size.y=50
	field.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	line.add_child(field)
	button(line,"Einfügen",func():
		field.text=DisplayServer.clipboard_get().strip_edges()
		field.grab_focus()
		field.caret_column=field.text.length())
	field.grab_focus()
	var join=button(stack,"Beitreten",func():
		var token=field.text.strip_edges()
		if not preload("res://net/envelope.gd").valid_code(token):
			note("Der Code muss alle 43 Zeichen enthalten.")
			field.grab_focus()
			field.select_all()
			return
		main.join_nostr(token)
	,true)
	field.text_submitted.connect(func(_value): join.pressed.emit())
	button(stack,"Zurück",multiplayer_menu)

func private_room():
	menu("Eigener Raumdienst","Für Gruppen mit eigenem Server und sechsstelligen Raumcodes.")
	button(stack,"Raum eröffnen",func(): network(true))
	button(stack,"Mit Code beitreten",func(): network(false))
	button(stack,"Zurück",multiplayer_menu)

func loading():
	menu("Laufende Partie","Lade Gelände, Gebäude und den aktuellen Stand der Welle …")
	button(stack,"Abbrechen",main.leave)

func connecting():
	menu("Verbinden …","Warte auf die Verbindung zur Lobby.")
	button(stack,"Abbrechen",main.leave)

func network(host):
	var tip="Du brauchst einen laufenden Raumdienst. Nach dem Öffnen teilst du seine Adresse und den Raumcode mit deinen Gästen." if host else "Gib den sechsstelligen Raumcode und die Adresse des Raumdienstes ein. Beides bekommst du vom Host."
	menu("Raum eröffnen" if host else "Mit Code beitreten",tip)
	var code=LineEdit.new()
	stack.add_child(code)
	if not host:
		code.placeholder_text=tr("Raumcode")
		code.max_length=6
		code.add_theme_font_size_override("font_size",24)
		code.custom_minimum_size.y=52
		code.grab_focus()
	label(stack,"Adresse des Raumdienstes",16,MINT)
	var url=LineEdit.new()
	url.text=main.url
	url.placeholder_text=tr("wss://…")
	url.custom_minimum_size.y=47
	url.add_theme_font_size_override("font_size",19)
	stack.add_child(url)
	var enter=button(stack,"Öffnen" if host else "Beitreten",func():
		if not host and code.text.strip_edges().length()!=6:
			note("Der Raumcode hat sechs Zeichen.")
			return
		if url.text.strip_edges().is_empty():
			note("Gib die Adresse des Raumdienstes ein.")
			return
		main.connect_room(url.text,"" if host else code.text)
	,true)
	if not host: code.text_submitted.connect(func(_value): enter.pressed.emit())
	else:
		code.hide()
		url.grab_focus()
	url.text_submitted.connect(func(_value): enter.pressed.emit())
	button(stack,"Zurück",private_room)

func settings():
	menu("Einstellungen","Der Blutmodus gilt nur für dich. Ausgeschaltet gibt es Konfetti und Feuerwerk.")
	label(stack,"Sprache",18,MINT,true)
	var languages=row(stack,6)
	var names={"system":"System","en":"English","de":"Deutsch"}
	for id in names:
		var choice=button(languages,names[id],main.set_language.bind(id),main.language==id)
		choice.size_flags_horizontal=Control.SIZE_EXPAND_FILL
		choice.add_theme_font_size_override("font_size",17)
	button(stack,"Sound",sound_menu)
	button(stack,"Blutmodus an" if main.blood else "Blutmodus aus",func():
		var before=main.blood
		main.toggle_blood()
		if before!=main.blood: settings()
	,main.blood)
	button(stack,"Zurück",menu_pause if main.paused else home,true)

func sound_menu():
	menu("Sound","")
	volume_control("Musik","Music")
	volume_control("Soundeffekte","Effects")
	mute_button=button(stack,"",main.mute)
	update_mute()
	label(stack,"Musik mit Eleven Music von ElevenLabs",15,MINT)
	button(stack,"Zurück",settings,true)

func update_mute():
	if mute_button:
		mute_button.text=tr("Gesamtton einschalten   ·   M" if AudioServer.is_bus_mute(0) else "Alles stummschalten   ·   M")

func volume_control(title,channel):
	var bus=AudioServer.get_bus_index(channel)
	var heading=row(stack)
	label(heading,title,21,PAPER,true).size_flags_horizontal=Control.SIZE_EXPAND_FILL
	var level=label(heading,"",20,PAPER,true)
	var controls=row(stack,18)
	var slider=HSlider.new()
	slider.accessibility_name=tr(title)
	slider.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	slider.custom_minimum_size.y=42
	slider.mouse_default_cursor_shape=Control.CURSOR_POINTING_HAND
	slider.add_theme_stylebox_override("slider",style(LEAF,5,5))
	slider.add_theme_stylebox_override("grabber_area",style(YELLOW,5,5))
	slider.add_theme_stylebox_override("grabber_area_highlight",style(PAPER,5,5))
	for key in ["grabber","grabber_highlight"]:
		slider.add_theme_icon_override(key,preload("res://icons/volume.svg"))
	controls.add_child(slider)
	var toggle=button(controls,"",func():
		slider.value=main.volume_percent(bus) if slider.value==0 else 0)
	toggle.custom_minimum_size=Vector2(126,42)
	toggle.add_theme_font_size_override("font_size",17)
	var show_level=func(value):
		level.text="%d %%"%value
		level.add_theme_color_override("font_color",PINK if value==0 else YELLOW)
		toggle.text=tr("Einschalten" if value==0 else "Stumm")
	slider.value=0 if AudioServer.is_bus_mute(bus) else main.volume_percent(bus)
	show_level.call(slider.value)
	slider.value_changed.connect(show_level)
	slider.value_changed.connect(func(value): main.set_volume(bus,int(value)))

func guide():
	menu("Steuerung","Mit B stützt du eine Höhle ab. Halte die Maustaste für Dauerfeuer oder zum Graben.")
	stack.add_theme_constant_override("separation",8)
	for text in ["WASD    Laufen oder Karte bewegen","Leertaste    Springen / Auftauchen","Umschalt    Tauchen","V    Bauansicht  ·  Q / C    Drehen","Mausrad    Werkzeug am Boden","Draufsicht    Rad zoomt · Icon wählt","Leertaste oben    Zur Schüssel","1 – 8    Pflücker, Erde, Türme, Riesenkern","9    Apfelwirbel · Rechts füllt Erde auf","0    Bowling-Eier rollen","Rechtsklick    Schaufel umdrehen","R / X    Turm verbessern / verkaufen","E    Aufhelfen oder Napf reparieren","F    Team markieren  ·  M    Ton","Enter    Start / bereit  ·  T    Auto","Esc    Menü"]:
		label(stack,text,17)
	button(stack,"Zurück",home,true)

func invite_entry(parent,value,detail=""):
	var line=row(parent)
	var entry=VBoxContainer.new()
	entry.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	line.add_child(entry)
	if detail:
		var adapter=label(entry,detail,14,MINT)
		adapter.clip_text=true
		adapter.text_overrun_behavior=TextServer.OVERRUN_TRIM_ELLIPSIS
		adapter.tooltip_text=detail
		adapter.mouse_filter=Control.MOUSE_FILTER_PASS
	var address=label(entry,value,20,YELLOW,true)
	address.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
	address.size_flags_vertical=Control.SIZE_EXPAND_FILL
	address.clip_text=true
	address.text_overrun_behavior=TextServer.OVERRUN_TRIM_ELLIPSIS
	address.tooltip_text=value
	address.mouse_filter=Control.MOUSE_FILTER_PASS
	var copy=button(line,"Kopieren",func():
		DisplayServer.clipboard_set(value)
		note("Kopiert"))
	copy.add_theme_font_size_override("font_size",16)
	copy.custom_minimum_size.y=48

func invite_panel():
	var panel=PanelContainer.new()
	panel.add_theme_stylebox_override("panel",style(DARK,26,26))
	root.add_child(panel)
	fill(panel,Vector2(1,0),Vector2(-450,60),Vector2(390,1))
	var box=VBoxContainer.new()
	box.add_theme_constant_override("separation",10)
	panel.add_child(box)
	label(box,"Mitspieler einladen",24,PAPER,true)
	var help_text=label(box,"Teile die IP im Netz deiner Gäste. Erlaube Kirschtal den Zugriff aufs lokale Netzwerk.",17,MINT)
	help_text.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
	if main.room.nostr:
		help_text.text="Schick den Code nur an deine Mitspieler. Sie wählen „Multiplayer“ und dann „Mit Code beitreten“."
		label(box,"Einladungscode",16,MINT)
		var token=main.code
		var value=label(box,token,19,YELLOW,true)
		value.autowrap_mode=TextServer.AUTOWRAP_ARBITRARY
		button(box,"Code kopieren",func():
			DisplayServer.clipboard_set(token)
			note("Einladungscode kopiert")
		,true)
		return
	if not main.room.lan:
		help_text.text="Deine Gäste wählen „Eigener Raumdienst …“ → „Mit Code beitreten“ und geben beides ein."
		label(box,"Raumcode",16,MINT)
		invite_entry(box,main.code)
		label(box,"Adresse des Raumdienstes",16,MINT)
		invite_entry(box,main.url)
		return
	var ips=main.room.addresses
	if ips.is_empty():
		help_text.text="Keine private IPv4-Adresse gefunden. Verbinde dich mit dem Heimnetz und öffne das Spiel erneut."
	else:
		var list=ScrollContainer.new()
		list.custom_minimum_size.y=mini(ips.size(),6)*61
		list.horizontal_scroll_mode=ScrollContainer.SCROLL_MODE_DISABLED
		box.add_child(list)
		var entries=VBoxContainer.new()
		entries.size_flags_horizontal=Control.SIZE_EXPAND_FILL
		entries.add_theme_constant_override("separation",6)
		list.add_child(entries)
		var addresses=ips.keys()
		addresses.sort_custom(func(a,b): return ips[a].naturalnocasecmp_to(ips[b])<0)
		for ip in addresses: invite_entry(entries,ip,ips[ip])
	label(box,"Nur auf diesem Rechner    127.0.0.1",15,MINT)

func lobby():
	var host=multiplayer.is_server()
	var title=tr("Raum %s")%main.code if main.online else "Lokale Partie"
	if main.room.nostr: title="Internetspiel"
	if main.room.lan: title="LAN-Spiel"
	menu(title,"Wählt eure Seite und macht euch bereit.")
	if main.online and host: invite_panel()
	var count=main.humans.size()
	if count>10: stack.add_theme_constant_override("separation",8)
	if host:
		var opts=row(stack)
		button(opts,"✓  Koop" if not main.duel else "Koop",func(): main.set_mode(false)).size_flags_horizontal=3
		button(opts,"✓  Duell" if main.duel else "Duell",func(): main.set_mode(true)).size_flags_horizontal=3
		var bots=row(stack,16)
		button(bots,"  −  ",func(): main.set_bots(-1))
		var number=label(bots,tr("%d KI-Spieler") % main.bots,19,MINT)
		number.size_flags_horizontal=3
		number.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
		number.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
		button(bots,"  +  ",func(): main.set_bots(1))
	label(stack,tr("%d / 16 Plätze   ·   %s") % [count+main.bots,tr("Teamduell" if main.duel else "Koop")],19,YELLOW,true)
	var grid=GridContainer.new()
	grid.columns=2
	grid.add_theme_constant_override("h_separation",15)
	stack.add_child(grid)
	for id in main.humans:
		var info=main.humans[id]
		var text=("✓ " if info.ready else "○ ")+main.Arena.NAMES[main.humans.keys().find(id)]+(tr(" (du)") if id==multiplayer.get_unique_id() else "")
		if main.duel: text+=tr("  Rot" if info.side==0 else "  Grün")
		label(grid,text,16,MINT if info.ready else PAPER)
	if main.duel:
		button(stack,"Seite wechseln",main.change_side)
	var mine=main.humans[multiplayer.get_unique_id()]
	if host: button(stack,"Partie starten",main.launch,true)
	else: button(stack,"Warten auf den Host" if mine.ready else "Bereit",main.ready_lobby,true)
	button(stack,"Verlassen",main.leave)

func badge(anchor,at,extent,text,size=18,color=PAPER):
	var l=label(root,text,size,color,true)
	l.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
	l.add_theme_stylebox_override("normal",style(DARK,15,10))
	fill(l,anchor,at,extent)
	return l

func hud_button(parent,text,action,width):
	var b=button(parent,text,action)
	b.focus_mode=Control.FOCUS_NONE
	b.mouse_entered.connect(main.camera.cancel_stroke)
	b.add_theme_font_size_override("font_size",16)
	b.custom_minimum_size=Vector2(width,44)
	return b

func game():
	reset()
	life=hud_button(root,"",main.camera.center_bowl,254)
	life.add_theme_stylebox_override("normal",style(DARK,15,8))
	life.add_theme_font_size_override("font_size",17)
	fill(life,Vector2.ZERO,Vector2(22,18),Vector2(254,46))
	cash=badge(Vector2(1,0),Vector2(-302,18),Vector2(280,46),"",17,YELLOW)
	lineup=badge(Vector2(1,0),Vector2(-302,71),Vector2(280,33),"",14,MINT)
	stats=badge(Vector2.ZERO,Vector2(22,71),Vector2(254,33),"",14)
	for l in [cash,stats,lineup]: l.mouse_filter=Control.MOUSE_FILTER_STOP

	var controls=row(root,6)
	controls.alignment=BoxContainer.ALIGNMENT_CENTER
	controls.mouse_filter=Control.MOUSE_FILTER_IGNORE
	fill(controls,Vector2(.5,0),Vector2(-310,18),Vector2(620,46))
	phase=label(controls,"",18,MINT,true)
	phase.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
	phase.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
	phase.mouse_filter=Control.MOUSE_FILTER_STOP
	phase.add_theme_stylebox_override("normal",style(DARK,13,10))
	phase.custom_minimum_size.x=288
	launch=hud_button(controls,"",main.ready_for_wave,139)
	for state in ["normal","hover","pressed"]:
		launch.add_theme_stylebox_override(state,style(YELLOW if state=="normal" else Color("ffe6a3"),13,8))
		launch.add_theme_color_override("font_color" if state=="normal" else "font_"+state+"_color",INK)
	launch.add_theme_stylebox_override("disabled",style(DARK,13,8))
	launch.add_theme_color_override("font_disabled_color",MINT)
	automatic=hud_button(controls,"",main.toggle_auto_wave,116)
	automatic.toggle_mode=true
	automatic.add_theme_stylebox_override("normal",style(DARK,13,8))
	for state in ["pressed","hover_pressed"]:
		automatic.add_theme_stylebox_override(state,style(MINT,13,8))
		automatic.add_theme_color_override("font_"+state+"_color",INK)

	var dock=PanelContainer.new()
	dock.add_theme_stylebox_override("panel",style(DARK,17,5))
	root.add_child(dock)
	dock.grow_horizontal=Control.GROW_DIRECTION_BOTH
	fill(dock,Vector2(.5,1),Vector2(0,-70),Vector2(0,54))
	var ribbon=row(dock,4)
	mode=hud_button(ribbon,"",main.camera.toggle,119)
	for i in ICONS.size():
		var b=hud_button(ribbon,str((i+1)%10),main.camera.select.bind(i),60)
		b.icon=load("res://icons/%s.svg"%ICONS[i])
		b.icon_alignment=HORIZONTAL_ALIGNMENT_RIGHT
		b.expand_icon=true
		b.add_theme_constant_override("icon_max_width",35)
		b.add_theme_constant_override("h_separation",2)
		b.add_theme_font_size_override("font_size",14)
		b.add_theme_stylebox_override("pressed",style(YELLOW,10,5))
		b.add_theme_color_override("font_pressed_color",INK)
		b.accessibility_name=tr(main.mine.TOOLS[i])
		tools.append(b)
	wheel=label(ribbon,"",14,MINT,true)
	wheel.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
	wheel.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
	wheel.custom_minimum_size.x=124
	help=badge(Vector2(.5,1),Vector2(0,-110),Vector2(0,32),"",15)
	help.add_theme_stylebox_override("normal",style(DARK,11,7))
	help.grow_horizontal=Control.GROW_DIRECTION_BOTH
	status=badge(Vector2(.5,0),Vector2(-265,72),Vector2(530,36),"",16,YELLOW)
	status.hide()
	marker=label(root,"+",27,PAPER,true)
	marker.add_theme_color_override("font_outline_color",INK)
	marker.add_theme_constant_override("outline_size",5)
	marker.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
	fill(marker,Vector2(.5,.5),Vector2(-16,-20),Vector2(32,40))
	pick(main.camera.slot)

func pick(slot):
	for i in tools.size():
		var b=tools[i]
		b.add_theme_stylebox_override("normal",style(YELLOW if slot==i else LEAF,10,5))
		b.add_theme_stylebox_override("hover",style(Color("ffe49d") if slot==i else Color("40776c"),10,5))
		b.add_theme_color_override("font_color",INK if slot==i else PAPER)
		b.add_theme_color_override("font_hover_color",INK if slot==i else PAPER)

func note(text):
	if not is_instance_valid(status): return
	status.text=tr(text)
	status.visible=true
	timer=3.

func update(dt):
	if timer>0:
		timer-=dt
		if timer<=0: status.hide()
	if main.state!="play": return
	var a=main.mine
	var p=main.camera.player
	var slot=main.camera.slot
	life.text=tr("Kirschschüssel    %d / %d")%[a.hp,a.START_HP]
	life.add_theme_color_override("font_color",PINK if a.hp<200 else PAPER)
	stats.text=tr("Kraft %d     ·     Diebe erwischt %d")%[maxi(0,p.hp),a.defeats]
	if main.duel: stats.text=tr("Kraft %d   ·   Rivale %d / 600")%[maxi(0,p.hp),main.opponent]
	cash.text=tr("Marken %d    ·    %.1f m³ Erde")%[p.gold,p.earth]
	mode.text="V   Zurück" if main.camera.overhead else "V   Draufsicht"
	wheel.text="Rad   Zoom" if main.camera.overhead else "Rad   Werkzeug"
	phase.text=tr("Welle %d / 9   ·   ")%a.wave
	launch.visible=main.building
	automatic.visible=main.building or a.wave<9
	automatic.set_pressed_no_signal(main.auto_wave)
	automatic.text="Auto an   T" if main.auto_wave else "Auto aus   T"
	lineup.visible=main.building
	if main.building:
		lineup.text=["Löffelfüße","Neu im Dorf · Siebträger","Siebträger · Löffelfüße","Luftangriff · Deckelsegler","Heiler · Sahneschläger","Luftangriff und Heiler","Drei Eingänge · Alle Typen","Drei Eingänge · Alle Typen","Finale · Tante Einmach"][a.wave-1]
		var approach=["Hohlweg","Dorf","Kirschhang"][a.lane] if a.gate_count()==1 else tr("%d Wege")%a.gate_count()
		phase.text+=tr("%s   ·   %d s")%[tr(approach),ceili(main.remaining)]
		launch.text="✓ Bereit" if p.ready else ("Bereit   ↵" if main.online else "Starten   ↵")
		launch.disabled=p.ready
	else: phase.text+=tr("Diebe übrig  ·  %d")%(a.waiting+a.enemies.size())
	marker.visible=not main.camera.overhead
	var hit=slot==8 and p.shooting and p.impact
	marker.text="×" if hit else "+"
	marker.modulate=YELLOW if hit else Color.WHITE
	var hovered=get_viewport().gui_get_hovered_control() if main.camera.overhead else null
	var index=tools.find(hovered)
	if index<0: index=slot
	var info=tr(a.TOOLS[index])
	var affordable=true
	if index in [3,4,5,6]:
		var cost=a.COST[index-3]
		info+=tr("  ·  %d Marken")%cost
		affordable=p.gold>=cost
		if not affordable: info+=tr(" (es fehlen %d)")%(cost-p.gold)
	var tip=USAGE[index]
	if not hovered:
		if main.camera.overhead and main.camera.break_in: tip="Am roten Punkt brechen die Diebe durch"
		if main.camera.foundation: tip="Achtung, hier könnte ein Fundament wegbrechen"
		if main.camera.error and affordable: tip=main.camera.error
	info+="  ·  "+tr(tip)
	if typeof(main.camera.aim)==TYPE_OBJECT and is_instance_valid(main.camera.aim) and main.camera.aim.has_meta("uid"):
		var obj=a.props.get(main.camera.aim.get_meta("uid"))
		if obj and obj.tower>=0 and obj.owner==multiplayer.get_unique_id():
			var price=a.COST[obj.tower]
			info=tr("%s  ·  Stufe %d  ·  %d / %d  ·  %sX Verkauf +%d")%[tr(a.TOOLS[obj.tower+3]),obj.level,obj.hp,obj.maxhp,tr("R Verbessern −%d  ·  ")%price if obj.level==1 else "",floori(price*.6*obj.level)]
		elif obj and slot==0 and obj.has("parts"):
			var key=a.Structure.nearest(obj,main.camera.ray_at)
			info=tr("%s  ·  %d / %d  ·  Linksklick zum Herausbrechen")%[tr(a.Structure.NAMES[key[0]]),obj.parts[key].hp,a.Structure.STRENGTH[key[0]]]
		elif obj and slot==0:
			info=tr("Haltbarkeit %d / %d   ·   Linksklick zum Abbauen")%[obj.hp,obj.maxhp]
	if hovered==life: info="Zur Kirschschüssel  ·  Leertaste"
	elif hovered==mode: info="Zurück zur Figur  ·  V"
	elif hovered==automatic:
		info="Meldet dich bei jeder Welle automatisch bereit" if main.online else "Überspringt alle Baupausen bis zum Ausschalten"
	elif hovered==launch:
		info="Start, sobald alle bereit sind oder die Zeit abläuft" if main.online else "Diese Welle jetzt starten  ·  Enter"
	elif a.swimming(p.at) and not main.camera.overhead and slot==0:
		info="Mühlbach    ·    Umschalt zum Tauchen    ·    Leertaste zum Auftauchen"
	if p.down>0: info=tr("Du bist umgekippt! Rückkehr in %d s")%ceili(p.down)
	if help.text!=info:
		help.text=info
		help.reset_size()
		help.position.x=(root.size.x-help.size.x)*.5

func menu_pause():
	menu("Pause" if not main.online else "Spiel läuft weiter","V wechselt die Ansicht. In der Draufsicht wählst du Werkzeuge per Klick und zoomst mit dem Mausrad. Die Leertaste führt zur Schüssel.")
	if main.online and multiplayer.is_server(): invite_panel()
	button(stack,"Weiterspielen",main.resume,true)
	button(stack,"Einstellungen",settings)
	button(stack,"Zurück zum Hauptmenü",main.leave)

func result(title,detail):
	menu(title,detail)
	if multiplayer.is_server():
		button(stack,"Zurück in den Raum" if main.online else "Revanche",main.replay,true)
	button(stack,"Hauptmenü",main.leave)
