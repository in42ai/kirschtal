extends CanvasLayer

const INK=Color("173635")
const DARK=Color("102c2df4")
const LEAF=Color("27544e")
const PAPER=Color("fff0cc")
const MINT=Color("b8e4ae")
const YELLOW=Color("ffd46c")
const RED=Color("bf2947")
const PINK=Color("ff9093")
const ICONS=["kirsche","graben","muehle","gelee","brause","besen","kern"]
const USAGE=["Links schießen · Rechts ein Ei werfen","Links graben · Rechts aufschütten · B für Holzstütze",
	"Links graben · Rechts aufschütten · B für Holzstütze","Trifft einzelne Bodendiebe","Bremst Gruppen",
	"Fängt Deckelsegler ab","Sprengt Krater · Vorsicht bei eigenen Bauten","Ein Riesenkern pro Welle"]

var workshop
var tower_prompt
var egg_time
var main
var root
var stack
var status
var tools=[]
var cash
var help
var phase
var market_view
var dog_meter
var dog_status
var boss_bar
var gift_row
var gift_wave=0
var wave_banner
var banner_fade
var wave_title
var wave_count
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
var game_rows
var game_scroll
var search_status
var empty_list
var empty_title
var empty_hint
var match_count
var clear_filters
var search_query=""
var network_filter="Alle"
var free_only=false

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
	workshop=null
	mute_button=null
	game_rows=null
	search_status=null
	empty_list=null
	for n in root.get_children():
		root.remove_child(n)
		n.queue_free()
	Input.mouse_mode=Input.MOUSE_MODE_VISIBLE
	tools.clear()
	timer=0

func menu(title,sub,width=442):
	reset()
	var panel=PanelContainer.new()
	var bg=style(DARK,34,36)
	bg.shadow_color=Color(0,0,0,.24)
	bg.shadow_size=24
	panel.add_theme_stylebox_override("panel",bg)
	root.add_child(panel)
	panel.custom_minimum_size.x=width
	panel.grow_vertical=Control.GROW_DIRECTION_BOTH
	fill(panel,Vector2(0,.5),Vector2(68,0),Vector2(width,1))
	stack=VBoxContainer.new()
	stack.add_theme_constant_override("separation",13)
	panel.add_child(stack)
	label(stack,"K I R S C H T A L     /     D O R F F E S T",15,MINT,true)
	var header=row(stack,12)
	var heading=label(header,title,51 if title.contains("\n") else 36,PAPER,true)
	heading.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	heading.add_theme_constant_override("line_spacing",-8)
	if sub:
		var tagline=label(stack,sub,18,MINT)
		tagline.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
	status=label(stack,"",17,PINK)
	status.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
	status.visible=false
	return header

func home():
	search_query=""
	network_filter="Alle"
	free_only=false
	menu("Kirschen\nfür Knödel","Wie lange hält Knödels Schüssel?")
	if main.save_path and main.SaveGame.exists(main.save_path):
		var save=main.SaveGame.summary(main.save_path)
		if save:
			button(stack,tr("Fortsetzen   ·   Welle %d")%save.wave,main.continue_solo,true)
		else: note("Spielstand konnte nicht geladen werden.")
		button(stack,"Neue Solopartie",confirm_solo)
	else:
		button(stack,"Solo spielen",main.solo,true)
	button(stack,"Mit KI spielen",main.local_party)
	button(stack,"Multiplayer",multiplayer_menu)
	var options=row(stack)
	button(options,"Rekorde",records).size_flags_horizontal=3
	button(options,"Einstellungen",settings).size_flags_horizontal=3
	var buttons=row(stack)
	button(buttons,"Steuerung",guide).size_flags_horizontal=3
	button(buttons,"Beenden",main.close_game).size_flags_horizontal=3

func confirm_solo():
	menu("Neu anfangen?","Eine neue Solopartie ersetzt deinen Spielstand. Deine Rekorde bleiben erhalten.",535)
	button(stack,"Zurück",home,true)
	button(stack,"Spielstand ersetzen",main.solo)

func records(category="Solo"):
	menu("Rekorde","Deine Bestwerte aus einzelnen Partien",556)
	var tabs=row(stack)
	for mode_name in ["Solo","Koop","Teamduell"]:
		button(tabs,mode_name,records.bind(mode_name),category==mode_name).size_flags_horizontal=3
	var high=main.records.best(category)
	if high.is_empty():
		var blank=label(stack,"Noch keine Welle gespielt",21,MINT)
		blank.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
		blank.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
		blank.custom_minimum_size.y=128
	else:
		var head=row(stack)
		label(head,tr("Welle %d")%high.wave,35,YELLOW,true).size_flags_horizontal=3
		var medal=main.Celebration.title(high.cleared)
		if medal: label(head,medal,28,YELLOW,true)
		_record_line("Überlebenszeit",main.records.duration(high.seconds))
		_record_line("Diebe erwischt",str(high.kills))
		_record_line("Schaden",str(high.damage))
		_record_line("Erde ausgehoben","%.1f m³"%high.dug)
		if high.tower:
			_record_line("Bester Turm",tr(high.tower))
			_record_line("Turmschaden",str(high.tower_damage))
	button(stack,"Zurück",home)

func _record_line(title,value):
	var line=row(stack)
	label(line,title,19,MINT).size_flags_horizontal=3
	label(line,value,20,PAPER,true)

func multiplayer_menu():
	var header=menu("Spiele finden","",780)
	var direct=button(header,"Direkt mit IP verbinden",direct_ip)
	direct.add_theme_font_size_override("font_size",16)
	direct.custom_minimum_size=Vector2(210,44)
	button(header,"Spiel erstellen",create_game,true).custom_minimum_size=Vector2(176,44)
	game_filters()
	var info=row(stack)
	match_count=label(info,"",16,MINT,true)
	search_status=label(info,"",16,MINT)
	search_status.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	search_status.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
	info.add_child(clear_filters)
	game_scroll=ScrollContainer.new()
	game_scroll.custom_minimum_size.y=410
	game_scroll.horizontal_scroll_mode=ScrollContainer.SCROLL_MODE_DISABLED
	game_scroll.follow_focus=true
	stack.add_child(game_scroll)
	var content=VBoxContainer.new()
	content.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	content.size_flags_vertical=Control.SIZE_EXPAND_FILL
	game_scroll.add_child(content)
	empty_list=VBoxContainer.new()
	empty_list.alignment=BoxContainer.ALIGNMENT_CENTER
	empty_list.size_flags_vertical=Control.SIZE_EXPAND_FILL
	empty_list.add_theme_constant_override("separation",10)
	content.add_child(empty_list)
	var cherries=TextureRect.new()
	cherries.texture=preload("res://icon.png")
	cherries.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
	cherries.stretch_mode=TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	cherries.custom_minimum_size.y=90
	empty_list.add_child(cherries)
	empty_title=label(empty_list,"",23,PAPER,true)
	empty_title.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
	empty_hint=label(empty_list,"",17,MINT)
	empty_hint.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
	game_rows=VBoxContainer.new()
	game_rows.add_theme_constant_override("separation",8)
	content.add_child(game_rows)
	button(stack,"Zurück",main.leave)
	main.browse_games()

func game_filters():
	var filters=row(stack,10)
	var search=LineEdit.new()
	search.placeholder_text=tr("Spielname suchen …")
	search.accessibility_name=tr("Spielname suchen …")
	search.clear_button_enabled=true
	search.text=search_query
	search.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	search.custom_minimum_size.y=46
	search.add_theme_font_size_override("font_size",18)
	search.add_theme_color_override("font_color",PAPER)
	search.add_theme_color_override("font_placeholder_color",MINT)
	search.add_theme_stylebox_override("normal",style(INK,12,12))
	filters.add_child(search)
	search.text_changed.connect(func(value):
		search_query=value
		filter_games(true))
	var networks=row(filters,4)
	var group=ButtonGroup.new()
	for source in ["Alle","LAN","Internet"]:
		var choice=button(networks,source,func():
			network_filter=source
			filter_games(true))
		choice.custom_minimum_size=Vector2(62,44)
		choice.add_theme_font_size_override("font_size",17)
		choice.toggle_mode=true
		choice.button_group=group
		for state in ["pressed","hover_pressed"]:
			choice.add_theme_stylebox_override(state,style(MINT,12,9))
			choice.add_theme_color_override("font_"+state+"_color",INK)
		choice.button_pressed=source==network_filter
	var available=CheckBox.new()
	available.text=tr("Nur freie Plätze")
	available.button_pressed=free_only
	available.mouse_default_cursor_shape=Control.CURSOR_POINTING_HAND
	available.add_theme_font_size_override("font_size",17)
	for state in ["normal","hover","pressed","hover_pressed"]:
		available.add_theme_stylebox_override(state,style(Color("387065") if state.begins_with("hover") else LEAF,12,9))
		available.add_theme_color_override("font_"+state+"_color" if state!="normal" else "font_color",PAPER)
	filters.add_child(available)
	available.pressed.connect(func():
		free_only=available.button_pressed
		filter_games(true))
	clear_filters=LinkButton.new()
	clear_filters.text=tr("Filter zurücksetzen")
	clear_filters.add_theme_color_override("font_color",YELLOW)
	clear_filters.add_theme_font_size_override("font_size",16)
	clear_filters.pressed.connect(func():
		search_query=""
		network_filter="Alle"
		free_only=false
		search.clear()
		networks.get_child(0).button_pressed=true
		available.button_pressed=false
		filter_games(true))

func filter_games(from_input=false):
	var query=search_query.strip_edges()
	var shown=0
	for card in game_rows.get_children():
		var entry=card.get_meta("entry")
		card.visible=(query.is_empty() or entry.title.findn(query)>=0) \
			and (network_filter=="Alle" or entry.lan==(network_filter=="LAN")) \
			and (not free_only or entry.players<16)
		if card.visible: shown+=1
	var total=game_rows.get_child_count()
	clear_filters.visible=not search_query.is_empty() or network_filter!="Alle" or free_only
	match_count.text=tr("Spiele: %d / %d")%[shown,total] if clear_filters.visible else tr("Spiele: %d")%total
	empty_list.visible=shown==0
	if shown==0:
		empty_title.text=tr("Keine passenden Spiele" if total else "Noch keine Spiele gefunden")
		empty_hint.text=tr("Ändere die Suche oder setze die Filter zurück." if total else "Neue Partien erscheinen hier automatisch.")
	if from_input: game_scroll.scroll_vertical=0

func update_games(entries:Array,status_text:String):
	if not game_rows: return
	search_status.text=status_text
	# Keep the scroll position and keyboard focus when another host updates.
	var old={}
	for card in game_rows.get_children():
		var previous=card.get_meta("entry")
		old[[previous.lan,previous.id]]=card
	for i in entries.size():
		var entry=entries[i]
		var key=[entry.lan,entry.id]
		var card=old.get(key)
		if card and card.get_meta("entry")==entry:
			old.erase(key)
		else:
			entry=entry.duplicate()
			card=game_card(entry)
			card.set_meta("entry",entry)
		game_rows.move_child(card,i)
	for card in old.values():
		game_rows.remove_child(card)
		card.queue_free()
	filter_games()

func game_name(parent,title):
	var text=label(parent,"",20,PAPER,true)
	text.auto_translate_mode=Node.AUTO_TRANSLATE_MODE_DISABLED
	text.clip_text=true
	text.max_lines_visible=1
	text.text_overrun_behavior=TextServer.OVERRUN_TRIM_ELLIPSIS
	text.text=title
	text.tooltip_text=title
	text.mouse_filter=Control.MOUSE_FILTER_PASS
	return text

func game_card(entry):
	var card=PanelContainer.new()
	card.add_theme_stylebox_override("panel",style(Color("1d4340"),14,11))
	game_rows.add_child(card)
	var line=row(card,16)
	var network=label(line,"LAN" if entry.lan else "Internet",15,INK,true)
	network.custom_minimum_size.x=85
	network.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
	network.add_theme_stylebox_override("normal",style(MINT if entry.lan else YELLOW,10,6))
	var info=VBoxContainer.new()
	info.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	info.add_theme_constant_override("separation",1)
	line.add_child(info)
	game_name(info,entry.title)
	var progress=tr("Lobby")
	if entry.wave>0:
		progress=tr("Baupause vor Welle %d" if entry.building else "Welle %d")%entry.wave
	var summary=tr("Duell" if entry.duel else "Koop")+"   ·   "+progress
	if entry.locked: summary+="   ·   "+tr("Mit Passwort")
	label(info,summary,16,MINT)
	var slots=label(line,"%d / 16"%entry.players,18,PAPER,true)
	slots.custom_minimum_size.x=74
	slots.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
	var full=entry.players>=16
	var join=button(line,"Voll" if full else "Beitreten",join_entry.bind(entry))
	join.custom_minimum_size=Vector2(118,44)
	join.add_theme_font_size_override("font_size",18)
	join.disabled=full
	return card

func field(caption,limit,secret=false):
	label(stack,caption,17,MINT,true)
	var input=LineEdit.new()
	input.accessibility_name=tr(caption)
	input.max_length=limit
	input.secret=secret
	input.custom_minimum_size.y=48
	input.add_theme_font_size_override("font_size",20)
	input.add_theme_color_override("font_color",PAPER)
	input.add_theme_stylebox_override("normal",style(INK,12,12))
	stack.add_child(input)
	return input

func create_game():
	menu("Spiel erstellen","Der Spielname ist im gewählten Netz für alle sichtbar. Modus und KI wählst du in der Lobby.")
	var title=field("Spielname",32)
	title.text=tr("Knödels Picknick")
	title.grab_focus()
	title.select_all()
	var password=field("Passwort (optional)",64,true)
	var open_game=func(lan):
		var value=title.text.strip_edges()
		if value.is_empty():
			note("Gib deinem Spiel einen Namen.")
			title.grab_focus()
			return
		if lan: main.host_lan(value,password.text)
		else: main.host_nostr(value,password.text)
	button(stack,"Internetspiel eröffnen",open_game.bind(false),true)
	button(stack,"LAN-Spiel eröffnen",open_game.bind(true))
	title.text_submitted.connect(func(_value): password.grab_focus())
	button(stack,"Zurück",multiplayer_menu)

func direct_ip():
	menu("LAN-Spiel beitreten","Gib die lokale IPv4-Adresse aus der Lobby des Hosts ein.")
	var ip=field("IP des Hosts",0)
	ip.grab_focus()
	var password=field("Passwort (optional)",64,true)
	var join=button(stack,"Beitreten",func():
		if not main.room.local_ip(ip.text.strip_edges()):
			note("Gib die lokale IPv4-Adresse aus der Lobby des Hosts ein.")
			ip.grab_focus()
			return
		main.join_lan(ip.text.strip_edges(),password.text)
	,true)
	ip.text_submitted.connect(func(_value): join.pressed.emit())
	password.text_submitted.connect(func(_value): join.pressed.emit())
	button(stack,"Zurück",multiplayer_menu)

func join_entry(entry):
	if not entry.locked:
		main.join_game(entry,"")
		return
	menu("Spiel beitreten","")
	game_name(stack,entry.title)
	var password=field("Passwort",64,true)
	password.grab_focus()
	var join=button(stack,"Beitreten",func():
		if password.text.is_empty():
			note("Gib das Passwort der Partie ein.")
			password.grab_focus()
			return
		main.join_game(entry,password.text)
	,true)
	password.text_submitted.connect(func(_value): join.pressed.emit())
	button(stack,"Zurück",multiplayer_menu)

func loading():
	menu("Laufende Partie","Lade Gelände, Gebäude und den aktuellen Stand der Welle …")
	button(stack,"Abbrechen",main.leave)

func connecting():
	menu("Verbinden …","Warte auf die Verbindung zur Lobby.")
	button(stack,"Abbrechen",main.leave)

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
	volume_control("Regen und Donner","Weather")
	volume_control("Schüsse und Treffer","Hits")
	volume_control("Andere Geräusche","Effects")
	mute_button=button(stack,"",main.mute)
	update_mute()
	label(stack,"Musik und Geräusche mit Codex von OpenAI",15,MINT)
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
	stack.add_theme_constant_override("separation",6)
	for text in ["WASD    Laufen oder Karte bewegen","Leertaste    Springen / Auftauchen","Umschalt    Tauchen","V    Bauansicht  ·  Q / C    Drehen","Mausrad    Werkzeug am Boden","Draufsicht    Rad zoomt · Icon wählt","Leertaste oben    Zur Schüssel","1    Pistole · Links schießen, rechts Ei","2    Links graben, rechts aufschütten","3 – 6    Türme bauen","7    Riesenkern rollen","G    Festladen  ·  F1 – F3    Bonus","E    Turm öffnen, aufhelfen, reparieren","Draufsicht    Turm direkt anklicken","F    Team markieren  ·  M    Ton","Enter    Start / bereit  ·  T    Auto","Esc    Menü"]:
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
	label(box,"Mit Passwort" if main.room.locked else "Ohne Passwort",16,YELLOW,true)
	game_name(box,main.room.title)
	var help_text=label(box,"Deine Gäste wählen diese Partie unter „Multiplayer“.",17,MINT)
	help_text.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
	if not main.room.lan: return
	var ips=main.room.addresses
	if ips.is_empty():
		help_text.text=tr("Keine private IPv4-Adresse gefunden. Verbinde dich mit dem Heimnetz und öffne das Spiel erneut.")
	else:
		help_text.text=tr("Fehlt die Partie unter „Multiplayer“? Teile die IP aus dem Netz deiner Gäste für „Direkt mit IP verbinden“.")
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
	var title="Lokale Partie"
	if main.online: title="LAN-Spiel" if main.room.lan else "Internetspiel"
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

func plate(parent,text,size,color=PAPER):
	var l=label(parent,text,size,color,true)
	l.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
	l.add_theme_stylebox_override("normal",style(DARK,15,10))
	return l

func badge(anchor,at,extent,text,size=18,color=PAPER):
	var l=plate(root,text,size,color)
	fill(l,anchor,at,extent)
	return l

func hud_button(parent,text,action,width):
	var b=button(parent,text,action)
	b.focus_mode=Control.FOCUS_NONE
	b.mouse_entered.connect(main.camera.cancel_stroke)
	b.add_theme_font_size_override("font_size",16)
	b.custom_minimum_size=Vector2(width,44)
	return b

func wave_text(parent,size,color=PAPER):
	var text=label(parent,"",size,color)
	text.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
	text.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
	text.add_theme_color_override("font_outline_color",Color("0c2426e6"))
	text.add_theme_constant_override("outline_size",4 if size<30 else 6)
	text.add_theme_color_override("font_shadow_color",Color(0,0,0,.6))
	text.add_theme_constant_override("shadow_offset_y",2)
	return text

func game():
	reset()
	life=hud_button(root,"",main.camera.center_bowl,254)
	life.add_theme_stylebox_override("normal",style(DARK,15,8))
	life.add_theme_font_size_override("font_size",17)
	fill(life,Vector2.ZERO,Vector2(22,18),Vector2(254,46))
	cash=badge(Vector2(1,0),Vector2(-302,18),Vector2(280,46),"",17,YELLOW)
	lineup=badge(Vector2(1,0),Vector2(-302,71),Vector2(280,33),"",14)
	lineup.grow_horizontal=Control.GROW_DIRECTION_BEGIN
	stats=badge(Vector2.ZERO,Vector2(22,71),Vector2(254,33),"",14)
	dog_status=badge(Vector2.ZERO,Vector2(22,118),Vector2(254,46),"",14,YELLOW)
	dog_status.get_theme_stylebox("normal").content_margin_bottom=16
	dog_meter=ProgressBar.new()
	dog_meter.show_percentage=false
	dog_meter.mouse_filter=Control.MOUSE_FILTER_IGNORE
	dog_meter.add_theme_stylebox_override("background",style(INK,5,0))
	dog_meter.add_theme_stylebox_override("fill",style(YELLOW,5,0))
	root.add_child(dog_meter)
	fill(dog_meter,Vector2.ZERO,Vector2(36,150),Vector2(226,6))
	var shop=hud_button(root,"Festladen   G",main.shop,142)
	fill(shop,Vector2(1,0),Vector2(-164,118),Vector2(142,44))
	boss_bar=badge(Vector2(.5,0),Vector2(-190,118),Vector2(380,33),"",16,PINK)
	boss_bar.grow_horizontal=Control.GROW_DIRECTION_BOTH
	gift_row=row(root,7)
	gift_row.mouse_filter=Control.MOUSE_FILTER_IGNORE
	gift_row.grow_horizontal=Control.GROW_DIRECTION_BOTH
	fill(gift_row,Vector2(.5,0),Vector2(0,167),Vector2(0,0))
	gift_wave=0
	for l in [cash,stats]: l.mouse_filter=Control.MOUSE_FILTER_STOP

	var controls=row(root,6)
	controls.alignment=BoxContainer.ALIGNMENT_CENTER
	controls.mouse_filter=Control.MOUSE_FILTER_IGNORE
	fill(controls,Vector2(.5,0),Vector2(-310,18),Vector2(620,46))
	phase=plate(controls,"",17)
	phase.custom_minimum_size.x=312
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
		var action=main.camera.SHORTCUTS[i]
		var b=hud_button(ribbon,"",main.camera.select.bind(action),76)
		b.icon_alignment=HORIZONTAL_ALIGNMENT_RIGHT
		b.expand_icon=true
		b.add_theme_constant_override("icon_max_width",38)
		b.add_theme_constant_override("h_separation",2)
		b.add_theme_font_size_override("font_size",14)
		b.add_theme_stylebox_override("pressed",style(YELLOW,10,5))
		b.add_theme_color_override("font_pressed_color",INK)
		b.add_theme_stylebox_override("disabled",style(INK,10,5))
		b.add_theme_color_override("font_disabled_color",MINT)
		b.accessibility_name=tr(main.mine.TOOLS[action])
		tools.append(b)
		_face(i)
	wheel=label(ribbon,"",14,MINT,true)
	wheel.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
	wheel.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
	wheel.custom_minimum_size.x=124
	help=badge(Vector2(.5,1),Vector2(0,-110),Vector2(0,32),"",15)
	help.add_theme_stylebox_override("normal",style(DARK,11,7))
	help.grow_horizontal=Control.GROW_DIRECTION_BOTH
	status=badge(Vector2(.5,0),Vector2(-265,72),Vector2(530,36),"",16,YELLOW)
	status.grow_horizontal=Control.GROW_DIRECTION_BOTH
	status.hide()
	wave_banner=VBoxContainer.new()
	wave_banner.mouse_filter=Control.MOUSE_FILTER_IGNORE
	wave_banner.add_theme_constant_override("separation",-4)
	root.add_child(wave_banner)
	fill(wave_banner,Vector2(.5,0),Vector2(-320,148),Vector2(640,0))
	wave_title=wave_text(wave_banner,46,YELLOW)
	wave_count=wave_text(wave_banner,24)
	wave_banner.hide()
	marker=label(root,"+",27,PAPER,true)
	marker.add_theme_color_override("font_outline_color",INK)
	marker.add_theme_constant_override("outline_size",5)
	marker.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
	fill(marker,Vector2(.5,.5),Vector2(-16,-20),Vector2(32,40))
	tower_prompt=badge(Vector2(.5,.5),Vector2(-90,36),Vector2(180,33),"",16,YELLOW)
	tower_prompt.grow_horizontal=Control.GROW_DIRECTION_BOTH
	egg_time=badge(Vector2(.5,1),Vector2(-70,-157),Vector2(140,33),"",14,YELLOW)
	pick(main.camera.slot)

func inspect_tower(uid):
	main.camera.cancel_stroke()
	main.camera.player.move=Vector3.ZERO
	main.camera.player.jump=false
	Input.mouse_mode=Input.MOUSE_MODE_VISIBLE
	workshop=preload("res://workshop.gd").new()
	root.add_child(workshop)
	workshop.setup(self,uid)

func close_workshop():
	workshop.hide()
	workshop.queue_free()
	workshop=null
	Input.mouse_mode=Input.MOUSE_MODE_VISIBLE if main.camera.overhead else Input.MOUSE_MODE_CAPTURED

## A closed tower only shows the wave which brings it.
func _face(i):
	var first=main.camera.opens(main.camera.SHORTCUTS[i])
	tools[i].disabled=first>0
	tools[i].text=tr("Welle %d")%first if first else str(i+1)
	tools[i].icon=null if first else load("res://icons/%s.png"%ICONS[i])

func pick(slot):
	var selected=main.camera.SHORTCUTS.find(1 if slot==2 else slot)
	for i in tools.size():
		var b=tools[i]
		b.add_theme_stylebox_override("normal",style(YELLOW if selected==i else LEAF,10,5))
		b.add_theme_stylebox_override("hover",style(Color("ffe49d") if selected==i else Color("40776c"),10,5))
		b.add_theme_color_override("font_color",INK if selected==i else PAPER)
		b.add_theme_color_override("font_hover_color",INK if selected==i else PAPER)

func note(text):
	if not is_instance_valid(status): return
	status.text=tr(text)
	status.visible=true
	timer=3.

func announce_wave(number,count):
	var detail=tr("%d Gegner")%count
	if main.Waves.special(number): detail+="   ·   "+tr(main.Waves.title(number))
	_announce(tr("Welle %d")%number,detail,1.7)

func announce_tower(base):
	var text=_introduction(base)
	_announce(text[0],text[1],6.)

func remind_tower(base):
	note("   ·   ".join(_introduction(base)))

## A new tower, how to pick it and what it is good for.
func _introduction(base):
	var number=main.camera.SHORTCUTS.find(main.mine.TOWER_ACTIONS[base])+1
	return [tr("Neu: %s")%tr(main.mine.Towers.NAMES[base]),
		tr("Taste %d   ·   %s")%[number,tr(main.mine.Towers.HINTS[base])]]

func _announce(title,detail,seconds):
	wave_title.text=title
	wave_count.text=detail
	wave_banner.modulate.a=1.
	wave_banner.show()
	if banner_fade: banner_fade.kill()
	banner_fade=wave_banner.create_tween()
	banner_fade.tween_interval(seconds)
	banner_fade.tween_property(wave_banner,"modulate:a",0.,.8)
	banner_fade.tween_callback(wave_banner.hide)

func update(dt):
	if timer>0:
		timer-=dt
		if timer<=0: status.hide()
	if main.state!="play": return
	var a=main.mine
	if timer<=0:
		status.visible=a.unguarded_sky()
		if status.visible: status.text=tr("Keine Luftabwehr! Baue mit 6 einen Schneebesen")
	var p=main.camera.player
	var slot=main.camera.slot
	life.text=tr("Kirschschüssel    %d / %d")%[a.hp,a.bowl_limit]
	life.add_theme_color_override("font_color",PINK if a.hp<200 else PAPER)
	stats.text=tr("Kraft %d     ·     Diebe erwischt %d")%[maxi(0,p.hp),a.defeats]
	if p.hp<100 and p.down<=0 and a.village.warm(p.at): stats.text=tr("Kraft %d     ·     Die Backstube stärkt dich")%maxi(0,p.hp)
	if main.duel: stats.text=tr("Kraft %d   ·   Rivale %d")%[maxi(0,p.hp),main.opponent]
	cash.text=tr("Marken %d    ·    %.1f m³ Erde")%[p.gold,p.earth]
	mode.text="V   Zurück" if main.camera.overhead else "V   Draufsicht"
	wheel.text="Rad   Zoom" if main.camera.overhead else "Rad   Werkzeug"
	_combat_info(a,p)
	for i in tools.size():
		if tools[i].disabled!=(main.camera.opens(main.camera.SHORTCUTS[i])>0): _face(i)
	phase.text=tr("Welle %d   ·   ")%a.wave
	var next=main.available_wave(a)
	launch.visible=next>0
	if launch.visible:
		launch.text="Starten   ↵" if main.building else "Vorziehen   ↵"
		if main.online: launch.text="✓ Bereit" if p.ready else "Bereit   ↵"
		launch.disabled=p.ready
	automatic.set_pressed_no_signal(main.auto_wave)
	automatic.text="Auto an   T" if main.auto_wave else "Auto aus   T"
	lineup.visible=next>0
	if main.building:
		lineup.text=tr("%d Gegner")%a.wave_size(a.wave)+"  ·  "+tr(main.Waves.title(a.wave))
		var lanes=a.village.approach()
		var approach=tr("Richtung unbekannt") if lanes.is_empty() else (tr("Alle drei Wege") if lanes.size()==3 else
			"  +  ".join(lanes.map(func(i): return tr(a.village.LANES[i]))))
		phase.text+=tr("%s   ·   %d s")%[approach,ceili(main.remaining)]
	else:
		phase.text+=tr("Diebe übrig  ·  %d")%(a.waiting+a.enemies.size())
		if next: lineup.text=tr("Danach   ·   %s")%tr(main.Waves.title(next))
	if workshop: workshop.refresh(dt)
	marker.visible=not main.camera.overhead and not workshop
	egg_time.visible=slot==0 and p.next_egg>a.age and not workshop
	if egg_time.visible: egg_time.text=tr("Ei in %.1f s")%(ceilf((p.next_egg-a.age)*10.)*.1)
	var plot=a.village.plot(p.at) if p.down<=0 and not main.camera.overhead and not workshop else -1
	tower_prompt.visible=plot>=0
	if plot>=0:
		var kind=a.village.sites[plot].kind
		tower_prompt.text=tr("E   ·   %s aufbauen   ·   %d Marken")%[tr(a.village.TITLES[kind]),a.village.PRICE[kind]]
	var hit=slot==0 and p.shooting and p.impact
	marker.text="×" if hit else "+"
	marker.modulate=YELLOW if hit else Color.WHITE
	var hovered=get_viewport().gui_get_hovered_control() if main.camera.overhead else null
	var icon=tools.find(hovered)
	var index=main.camera.SHORTCUTS[icon] if icon>=0 else slot
	var info=tr(a.TOOLS[index])
	if index==0 and p.worn.z: info=tr(a.fair.TITLES[p.worn.z-1])
	var affordable=true
	var tower=a.TOWER_ACTIONS.find(index)
	var first=main.camera.opens(index)
	if first: info+="  ·  "+tr("Ab Welle %d")%first
	elif tower>=0:
		var cost=a.COST[tower]
		info+=tr("  ·  %d Marken")%cost
		affordable=p.gold>=cost
		if not affordable: info+=tr(" (es fehlen %d)")%(cost-p.gold)
	var tip=USAGE[index]
	if not hovered:
		if main.camera.overhead and main.camera.break_in: tip="Bei der Diebesfratze brechen sie durch"
		if main.camera.foundation: tip="Achtung, hier könnte ein Fundament wegbrechen"
		if main.camera.error and affordable: tip=main.camera.error
	if index in [1,2] and not hovered and main.camera.overhead and not main.camera.break_in:
		var lengths=main.camera.detours.map(func(d): return "%d m"%d.y if d.x==d.y else "%d → %d m"%[d.x,d.y])
		if lengths: info+="  ·  "+tr("Weg %s")%" / ".join(lengths)
	info+="  ·  "+tr(tip)
	if typeof(main.camera.aim)==TYPE_OBJECT and is_instance_valid(main.camera.aim) and main.camera.aim.has_meta("uid"):
		var obj=a.props.get(main.camera.aim.get_meta("uid"))
		if obj and obj.tower>=0:
			info=tr("%s  ·  Stufe %d  ·  %d / %d")%[tr(a.Towers.name_of(obj)),obj.level,ceili(obj.hp),obj.maxhp]
			if obj.owner!=multiplayer.get_unique_id(): info+="  ·  "+tr("Gehört einem Mitspieler")
			elif main.camera.overhead: info+="  ·  "+tr("Anklicken zum Ausbauen")
			elif obj.at.distance_to(p.at)<=main.camera.INTERACT_RANGE:
				tower_prompt.visible=true
				tower_prompt.text=tr("E   ·   Interagieren")
		elif obj and slot==0 and obj.has("parts"):
			var key=a.Structure.nearest(obj,main.camera.ray_at)
			info=tr("%s  ·  %d / %d  ·  Zum Durchbrechen schießen")%[tr(a.Structure.NAMES[key[0]]),obj.parts[key].hp,a.Structure.STRENGTH[key[0]]]
		elif obj and slot==0:
			info=tr("Haltbarkeit %d / %d   ·   Zum Zerstören schießen")%[obj.hp,obj.maxhp]
	if hovered==life: info="Zur Kirschschüssel  ·  Leertaste"
	elif hovered==mode: info="Zurück zur Figur  ·  V"
	elif hovered==automatic:
		info="Meldet dich bei jeder Welle automatisch bereit" if main.online else "Überspringt alle Baupausen bis zum Ausschalten"
	elif hovered==launch:
		if main.building:
			info="Start, sobald alle bereit sind oder die Zeit abläuft" if main.online else "Diese Welle jetzt starten  ·  Enter"
		else:
			info=tr("Wenn alle bereit sind, kommen %d Gegner dazu" if main.online else "Sofort %d weitere Gegner rufen  ·  Enter")%a.wave_size(next)
	elif a.swimming(p.at) and not main.camera.overhead and slot==0:
		info="Mühlbach    ·    Umschalt zum Tauchen    ·    Leertaste zum Auftauchen"
	if p.down>0: info=tr("Du bist umgekippt! Rückkehr in %d s")%ceili(p.down)
	if help.text!=info:
		help.text=info
		help.reset_size()
		help.position.x=(root.size.x-help.size.x)*.5

func _combat_info(a,p):
	var dog=a.guard
	dog_meter.value=dog.rage
	dog_status.text=tr("Knödels Wut   %d %%")%roundi(dog.rage)
	if dog.phase==dog.CHASE:
		dog_meter.value=clampf((dog.ends-a.age)*10.,0.,100.)
		dog_status.text=tr("Knödel jagt!   %d s")%maxi(0,ceili(dog.ends-a.age))
	elif dog.phase==dog.RETURN: dog_status.text=tr("Knödel kommt zurück")
	elif dog.phase==dog.NAP: dog_status.text=tr("Knödel schnauft durch")
	boss_bar.text=""
	for e in a.enemies.values():
		if a.big_enemy(e.kind):
			var title=tr("Kirschriese") if e.kind==10 else tr("Tante Einmach")
			boss_bar.text=title+("    "+tr("Phase %d")%(1+e.stage) if e.kind==10 else "")+"    %d / %d"%[ceili(e.hp),e.full]
			break
	boss_bar.visible=boss_bar.text!=""
	var due=p.next_bonus if a.cleared>=p.next_bonus else 0
	if gift_wave!=due:
		gift_wave=due
		for child in gift_row.get_children():
			gift_row.remove_child(child)
			child.queue_free()
		var items=a.fair.offers(p)
		for i in items.size():
			var item=items[i]
			var text="F%d   "%(i+1)+tr(a.fair.PERKS[item])+"\n"+tr(a.fair.BENEFITS[item])
			var b=hud_button(gift_row,text,select_gift.bind(i),201)
			b.add_theme_font_size_override("font_size",15)
	gift_row.visible=due>0 and not wave_banner.visible

func select_gift(index):
	var a=main.mine
	var p=main.camera.player
	var available=a.fair.offers(p)
	if index<available.size(): main.sync.choose(available[index],p.next_bonus)

func market():
	reset()
	market_view=preload("res://market.gd").new()
	root.add_child(market_view)
	market_view.setup(self)
	status=null

func menu_pause():
	menu("Pause" if not main.online else "Spiel läuft weiter","V wechselt die Ansicht. In der Draufsicht wählst du Werkzeuge per Klick und zoomst mit dem Mausrad. Die Leertaste führt zur Schüssel.")
	if main.online and multiplayer.is_server(): invite_panel()
	button(stack,"Weiterspielen",main.resume,true)
	button(stack,"Einstellungen",settings)
	if main.can_save():
		button(stack,"Speichern und zurück",main.save_and_leave)
		button(stack,"Ohne Speichern verlassen",confirm_leave)
	else:
		button(stack,"Zurück zum Hauptmenü",main.leave)

func confirm_leave():
	menu("Partie verlassen?","Dein letzter Spielstand bleibt erhalten. Der Fortschritt seitdem geht verloren.",532)
	button(stack,"Weiterspielen",main.resume,true)
	button(stack,"Ohne Speichern verlassen",main.leave)

func result(title,detail,report):
	menu(title,detail,532)
	var high=main.records.best(main.records.mode)
	if high:
		var medal=main.Celebration.title(main.mine.cleared)
		var heading=tr("Rekord   ·   Welle %d")%high.wave
		if medal: heading=tr(medal)+"    ·    "+heading
		label(stack,heading,20,YELLOW,true)
	var stats=main.mine.roster[multiplayer.get_unique_id()].stats
	var duration=main.records.duration(floori(main.mine.age-stats.joined))
	label(stack,tr("%s überlebt   ·   %.1f m³ gegraben")%[duration,stats.dug],17,MINT)
	label(stack,tr("Du   ·   %d Schaden   ·   %d besiegt")%[roundi(stats.damage),stats.kills],17,PAPER,true)
	label(stack,tr("Schaden insgesamt    %d")%report[2],21,YELLOW,true)
	if not report[3].is_empty():
		label(stack,"Beste Türme nach Schaden",17,MINT,true)
		for result in report[3]:
			var line=row(stack)
			label(line,main.mine.Towers.name_of(result),16,PAPER,true).size_flags_horizontal=3
			label(line,tr("%d Schaden  ·  %d besiegt")%[roundi(result.damage),result.kills],15,MINT)
	if multiplayer.is_server():
		button(stack,"Zurück in den Raum" if main.online else "Revanche",main.replay,true)
	button(stack,"Hauptmenü",main.leave)
