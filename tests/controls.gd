extends SceneTree
# Play from the HUD and viewport events. Only the time between actions is accelerated.
var game
var failures=0

func _initialize():
	call_deferred("run")

func check(ok,reason):
	if not ok:
		printerr("FAIL  ",reason)
		failures+=1

func key(code,shift=false):
	var k=InputEventKey.new()
	k.keycode=code
	k.physical_keycode=code
	k.shift_pressed=shift
	for down in [true,false]:
		k.pressed=down
		root.push_input(k,true)

func point(pos):
	var move=InputEventMouseMotion.new()
	move.position=pos
	move.global_position=pos
	root.push_input(move,true)

func click(pos,button=MOUSE_BUTTON_LEFT):
	point(pos)
	for down in [true,false]:
		var event=InputEventMouseButton.new()
		event.button_index=button
		event.position=pos
		event.global_position=pos
		event.pressed=down
		root.push_input(event,true)

func choose(text):
	for b in game.ui.stack.find_children("*","Button",true,false):
		if b.text==tr(text):
			click(center(b))
			return
	check(false,"missing button "+text)

func center(node):
	return node.get_global_rect().get_center()

func pan(y):
	var event=InputEventPanGesture.new()
	event.position=root.get_visible_rect().size*.5
	event.delta=Vector2(0,y)
	root.push_input(event,true)

func snapshot(name):
	await process_frame
	# A hidden test window may not receive automatic draws on macOS.
	RenderingServer.force_draw(false)
	var image=root.get_texture().get_image()
	check(image.save_png(ProjectSettings.globalize_path("res://../build/"+name+".png"))==OK,"save "+name)

func battle(number):
	var a=game.mine
	var ticks=0
	while game.state=="play" and a.wave==number and ticks<60*240:
		for i in 35:
			game._physics_process(1./60)
			ticks+=1
			if game.state!="play" or a.wave!=number: break
		await process_frame
		if ticks==35*50: await snapshot("kampf-%d"%number)
	print("WAVE ",number,"   defeats ",a.defeats,"   bowl ",a.hp,"   simulated ",ticks/60.," s")
	check(game.state=="play" and a.wave==number+1,"wave %d completed"%number)

func check_sound():
	var music=AudioServer.get_bus_index("Music")
	var effects=AudioServer.get_bus_index("Effects")
	if music<0 or effects<0:
		check(false,"separate music and effects buses")
		return
	check(game.music.bus=="Music" and game.music.playing,"music routed to Music")
	var original=[]
	for channel in game.SOUND_BUSES:
		var bus=AudioServer.get_bus_index(channel)
		original.append([roundi(100*AudioServer.get_bus_volume_linear(bus)),AudioServer.is_bus_mute(bus)])
	choose("Sound")
	await process_frame
	await process_frame
	var sliders=game.ui.stack.find_children("*","HSlider",true,false)
	check(sliders.size()==4,"a volume control for every bus")
	if sliders.size()!=4: return
	click(center(sliders[0]))
	check(is_equal_approx(AudioServer.get_bus_volume_linear(music),.5),"change music during playback")
	sliders[3].value=73
	choose("Stumm")
	check(AudioServer.is_bus_mute(music) and not AudioServer.is_bus_mute(effects),"mute just music")
	check(is_equal_approx(AudioServer.get_bus_volume_linear(effects),.73),"independent effect volume")
	game._effect("glocke")
	var bell=game.get_child(-1)
	check(bell is AudioStreamPlayer and bell.bus=="Effects" and bell.playing,"bell routed to effects")
	game._effect("treffer")
	check(game.get_child(-1).bus=="Hits","hits have their own volume")
	check(game.mine.weather.shower.bus=="Weather" and game.mine.weather.thunder.bus=="Weather","rain has its own volume")
	check(game.mine.weather.shower.stream.loop and not game.mine.weather.thunder.stream.loop,"only rain repeats")
	for track in ["welle","finale","wiese"]:
		game._track(track)
		check(AudioServer.is_bus_mute(music) and game.music.bus=="Music","quiet track change "+track)
	key(KEY_M)
	check(AudioServer.is_bus_mute(0),"global mute shortcut")
	choose("Gesamtton einschalten   ·   M")
	check(not AudioServer.is_bus_mute(0) and AudioServer.is_bus_mute(music),"global unmute preserves music mute")
	await snapshot("sound-en")
	choose("Zurück")
	await process_frame
	await process_frame
	choose("Deutsch")
	await process_frame
	await process_frame
	var options=ConfigFile.new()
	check(options.load(game.OPTIONS)==OK and options.get_value("sound","Music_muted",false) and options.get_value("sound","Effects_level")==73,"language change preserves sound settings")
	choose("Sound")
	await process_frame
	await process_frame
	choose("Einschalten")
	check(not AudioServer.is_bus_mute(music) and is_equal_approx(AudioServer.get_bus_volume_linear(music),.5),"restore previous music volume")
	sliders=game.ui.stack.find_children("*","HSlider",true,false)
	sliders[3].value=0
	check(AudioServer.is_bus_mute(effects) and not AudioServer.is_bus_mute(music),"zero silences only effects")
	await snapshot("sound-de")
	for i in 4:
		sliders[i].value=original[i][0]
		if original[i][1]: sliders[i].value=0
	choose("Zurück")
	await process_frame
	await process_frame
	choose("English")
	await process_frame
	await process_frame

func type_text(value):
	for character in value:
		var event=InputEventKey.new()
		event.unicode=character.unicode_at(0)
		event.keycode=character.to_upper().unicode_at(0)
		for down in [true,false]:
			event.pressed=down
			root.push_input(event,true)

func check_filters(entries):
	var ui=game.ui
	var search=ui.stack.find_children("*","LineEdit",true,false)[0]
	var available=ui.stack.find_children("*","CheckBox",true,false)[0]
	var cards=ui.game_rows.get_children()
	click(center(search))
	type_text("  kNÖdEL  ")
	await process_frame
	check(cards.filter(func(card): return card.visible)==[cards[1]],"live case-insensitive partial match with umlaut")
	choose("LAN")
	await process_frame
	check(ui.empty_list.visible and ui.empty_title.text==tr("Keine passenden Spiele"),"no matching games distinct from empty list")
	choose("Internet")
	click(center(available))
	await process_frame
	check(cards[1].visible and ui.clear_filters.visible and ui.free_only,"combined filters")
	await snapshot("multiplayer-filter-"+TranslationServer.get_locale())
	entries[1].players=16
	ui.update_games(entries,"")
	check(ui.empty_list.visible and search.text=="  kNÖdEL  ","full game filtered on live update")
	entries[1].players=3
	ui.update_games(entries,"")
	check(not ui.empty_list.visible and ui.game_rows.get_child(1).visible,"slot reopens with active filters")
	click(center(ui.clear_filters))
	await process_frame
	check(search.text=="" and not available.button_pressed and not ui.clear_filters.visible,"reset filters")
	check(ui.game_rows.get_children().all(func(card): return card.visible),"reset shows all games")
	choose("LAN")
	check(ui.game_rows.get_children().filter(func(card): return card.visible).size()==16,"LAN only")
	choose("Alle")
	click(center(available))
	check(ui.game_rows.get_children().filter(func(card): return card.visible).size()==45,"only games with free slots")
	click(center(available))
	await process_frame

func check_browser():
	choose("Multiplayer")
	game.stop_browsing()
	var ui=game.ui
	var entries=[]
	var names=["Feierabendrunde","Knödels letzte Hoffnung","Kartoffelkrieg","Kirschgarten","Mühlbach"]
	for i in 48:
		entries.append({"id":str(i),"title":names[i] if i<names.size() else "Picknick %d"%i,
			"lan":i%3==0,"address":"192.168.1.23" if i%3==0 else "","locked":i%3==0,
			"players":1+i%16,"duel":i%2==0,"wave":i%10,"building":i%3==0})
	entries[-1].title="W".repeat(32)
	var state=""
	entries[1].id=entries[0].id
	ui.update_games(entries,state)
	var first=ui.game_rows.get_child(0)
	entries[1].players=3
	ui.update_games(entries,state)
	check(ui.game_rows.get_child(0)==first and ui.game_rows.get_child(1).get_meta("entry").players==3,"refresh one source without overwriting the other")
	await process_frame
	await process_frame
	var scroll=ui.stack.find_children("*","ScrollContainer",true,false)[0]
	check(ui.game_rows.get_child_count()==48 and not ui.empty_list.visible,"all LAN and online games listed")
	check(ui.game_rows.size.x<=scroll.size.x,"long game names fit the list")
	check(ui.game_rows.get_child(-1).find_children("*","Button",true,false)[0].disabled,"full games disabled")
	await snapshot("multiplayer-list-"+TranslationServer.get_locale())
	await check_filters(entries)
	scroll.scroll_vertical=9999
	await process_frame
	check(scroll.scroll_vertical>0,"many games scroll")
	choose("Direkt mit IP verbinden")
	await process_frame
	await process_frame
	var fields=ui.stack.find_children("*","LineEdit",true,false)
	check(fields.size()==2 and fields[1].secret,"manual IP with optional password above the scrolling list")
	var ip=fields[0]
	ip.text="192.168.1.256"
	choose("Beitreten")
	check(ui.status.visible and not game.room.lan and ip.text=="192.168.1.256","bad address remains editable")
	for valid in ["10.0.0.1","172.16.0.9","172.31.0.9","192.168.2.2","127.0.0.1","169.254.1.2"]:
		check(game.room.local_ip(valid),"local address "+valid)
	for invalid in ["172.15.0.9","172.32.0.9","192.0.2.1","0.0.0.0","::1","10.0.0.1:8765",""]:
		check(not game.room.local_ip(invalid),"invalid LAN address "+invalid)
	await process_frame
	await process_frame
	choose("Zurück")
	game.stop_browsing()
	ui.update_games(entries,state)
	await process_frame
	await process_frame
	choose("Beitreten")
	await process_frame
	await process_frame
	fields=ui.stack.find_children("*","LineEdit",true,false)
	check(fields.size()==1 and fields[0].secret,"protected game prompts for password")
	choose("Beitreten")
	check(ui.status.visible and not game.room.lan,"empty password cannot start a protected connection")
	await process_frame
	await process_frame
	choose("Zurück")
	await process_frame
	await process_frame
	choose("Spiel erstellen")
	await process_frame
	await process_frame
	fields=ui.stack.find_children("*","LineEdit",true,false)
	check(fields.size()==2 and fields[0].text!="" and fields[1].secret and fields[1].text=="","default name and optional password")
	await snapshot("multiplayer-create-"+TranslationServer.get_locale())
	fields[0].text="  "
	choose("LAN-Spiel eröffnen")
	check(ui.status.visible and not game.room.lan,"blank game name rejected")
	await process_frame
	await process_frame
	choose("Zurück")
	await process_frame
	await process_frame
	choose("Zurück")
	await process_frame
	await process_frame

func run():
	game=preload("res://main.tscn").instantiate()
	check(game.blood,"blood enabled by default")
	check(game.display_locale("system","de_AT")=="de" and game.display_locale("system","pt-BR")=="en","system language")
	check(game.display_locale("en","de")=="en" and game.display_locale("de","en")=="de","explicit language")
	game.room.lan_interfaces=PackedStringArray(["127.0.0.1"])
	game.room.nostr_relays=PackedStringArray(["ws://127.0.0.1:28768"])
	root.add_child(game)
	await process_frame
	await process_frame
	var locale=TranslationServer.get_locale()
	for language in ["de","en"]:
		TranslationServer.set_locale(language)
		game.ui.home()
		await process_frame
		await process_frame
		await check_browser()
	TranslationServer.set_locale(locale)
	game.ui.home()
	await process_frame
	await process_frame
	seed(8751)
	choose("Solo spielen")
	await physics_frame
	await physics_frame
	var dir=game.camera
	var middle=root.get_visible_rect().size*.5
	check(dir.slot==0 and dir.player.slot==0,"pistol at start")
	check(game.ui.wave_banner.visible and game.ui.wave_title.text==tr("Neu: %s")%tr("Kernmühle"),"introduce the first tower")
	await snapshot("neuling")
	key(KEY_ESCAPE)
	await process_frame
	await process_frame
	choose("Einstellungen")
	await process_frame
	await process_frame
	var old_language=game.language
	choose("English")
	await process_frame
	await process_frame
	check(root.title=="Cherries for Knödel" and TranslationServer.get_locale()=="en","English in pause menu")
	check(tr("Welle %d   ·   ")%3=="Wave 3   ·   ","formatted HUD in English")
	check(tr("Marken %d    ·    %.1f m³ Erde")%[1,0.]=="Tokens 1    ·    0.0 m³ soil","single token in English")
	await snapshot("settings-en")
	await check_sound()
	var before=game.blood
	for expected in [not before,before]:
		choose("Blutmodus aus" if expected else "Blutmodus an")
		await process_frame
		await process_frame
		var options=ConfigFile.new()
		check(options.load(game.OPTIONS)==OK and options.get_value("effekte","blut")==expected,"saved effect setting")
		check(options.get_value("ui","language")=="en","blood setting preserves language")
		check(game.mine.blood==expected and (game.mine.pools!=null)==expected,"toggle blood while paused")
		if expected: await snapshot("einstellungen")
	choose("Deutsch")
	await process_frame
	await process_frame
	check(root.title=="Kirschen für Knödel" and game.blood==before,"switch language without changing blood setting")
	check(tr("Diebe übrig  ·  %d")%1=="Diebe übrig  ·  1","single thief in German")
	await snapshot("settings-de")
	choose({"system":"System","en":"English","de":"Deutsch"}[old_language])
	await process_frame
	await process_frame
	key(KEY_ESCAPE)
	# Let the new HUD finish layout before sending pointer events to the viewport.
	await process_frame
	await physics_frame
	check(not game.paused and not dir.active_stroke,"resume without firing")
	key(KEY_2)
	for old in [KEY_0,KEY_8,KEY_9]:
		key(old)
		check(dir.slot==1,"unused key leaves shovel selected")
	key(KEY_1)
	for i in [3,4,5]:
		key(KEY_1+i)
		check(dir.slot==0 and game.ui.status.text.contains(tr("Ab Welle %d")%[2,4,3][i-3]),"tower on %d comes later"%(i+1))
	key(KEY_3)
	click(middle,MOUSE_BUTTON_WHEEL_DOWN)
	check(dir.slot==7,"wheel skips the closed towers")
	click(middle,MOUSE_BUTTON_WHEEL_UP)
	check(dir.slot==3,"wheel skips them backwards")
	dir.known=4 # The checks up to the first wave need every tower.
	var slots=[0,1,3,4,6,5,7]
	for i in slots.size():
		key(KEY_1+i,true)
		check(dir.slot==slots[i],"shortcut while holding Shift %d"%(i+1))
	key(KEY_1)
	check(dir.slot==0,"first tool on 1")
	click(middle,MOUSE_BUTTON_WHEEL_UP)
	check(dir.slot==7,"wheel wraps to last tool")
	click(middle,MOUSE_BUTTON_WHEEL_DOWN)
	check(dir.slot==0,"wheel wraps to first tool")
	pan(18.)
	pan(32.)
	check(dir.slot==1,"trackpad scroll advances by one")
	key(KEY_1)
	key(KEY_V)
	await physics_frame
	check(dir.overhead and dir.slot==0,"view change preserves tool")
	if not dir.overhead:
		quit(1)
		return
	var zoom=dir.distance
	click(middle,MOUSE_BUTTON_WHEEL_UP)
	check(dir.distance<zoom and dir.slot==0,"overhead wheel zoom only")
	click(middle,MOUSE_BUTTON_WHEEL_DOWN)
	pan(-40.)
	check(dir.distance<zoom and dir.slot==0,"overhead trackpad zoom only")
	pan(40.)
	var a=game.mine
	var ui=game.ui
	var p=dir.player
	var initial=a.dirt_revision
	check(ui.lineup.text.contains(tr("%d Gegner")%15),"preview includes wave size")
	check(ui.tools.size()==7,"one toolbar with seven slots")
	for i in [1,6,5,4,0,3,2]:
		check(root.get_visible_rect().encloses(ui.tools[i].get_global_rect()),"fully visible tool %d"%i)
		click(center(ui.tools[i]))
		await physics_frame
		check(dir.slot==slots[i],"tool click %d"%i)
		if i in [2,3,4,5]:
			check(dir.ghost and dir.ghost.has_node("Rotor"),"preview for tower %d"%i)
	check(p.gold==140 and a.dirt_revision==initial and a.pit_ready,"no click through toolbar")
	check(dir.focus.z>4.0,"initial focus on player")
	click(center(ui.life))
	check(dir.focus==Vector3.ZERO,"bowl click centers map")
	await physics_frame
	await physics_frame
	await snapshot("auswahl")
	var targets=[Vector2(4,-6),Vector2(-6,-6),Vector2(-8,3)]
	for spot in targets:
		var pos=dir.unproject_position(a.ground(spot.x,spot.y))
		click(pos)
		for i in 14: await physics_frame
		check(a.tower_at(a.ground(spot.x,spot.y))>=0,"tower click at %s"%spot)
	check(p.gold==20,"three purchases from initial budget")
	click(center(ui.tools[1]))
	point(center(ui.tools[5]))
	game.ui.update(0.)
	check(not dir.cursor.visible and dir.aim==null,"no dig preview under UI")
	check(ui.help.text.contains(tr("Schneebesen")) and ui.help.text.contains(tr("  ·  %d Marken")%45) and ui.help.text.contains("25"),"hover names tool, price and shortfall")
	await snapshot("werkzeuge")
	dir.known=0
	game.ui.update(0.)
	check(ui.tools.map(func(b): return b.disabled)==[false,false,false,true,true,true,false],"closed towers in the toolbar")
	check(ui.help.text.contains(tr("Ab Welle %d")%3) and not ui.help.text.contains(tr("  ·  %d Marken")%45),"hover names the wave")
	click(center(ui.tools[5]))
	check(dir.slot==1,"no click on a closed tower")
	await snapshot("neuling-werkzeuge")
	click(center(ui.launch))
	await physics_frame
	await physics_frame
	check(not game.building and a.dirt_revision==initial,"start button, no digging")
	check(ui.wave_banner.visible and ui.wave_title.text==tr("Welle %d")%1,"announce first wave")
	key(KEY_ENTER)
	check(not p.ready,"cannot skip enemies still waiting to spawn")
	key(KEY_1)
	key(KEY_T)
	check(game.auto_wave,"auto enabled in battle")
	game.set_physics_process(false)
	await battle(1)
	if game.state!="play":
		quit(1)
		return
	check(a.roster[1].ready,"auto ready in next build phase")
	game._physics_process(1./60)
	check(not game.building and a.wave==2,"no waiting between waves")
	check(ui.wave_count.text==tr("%d Gegner")%30,"announce automatic wave")
	check(ui.status.text.contains(tr("Neu: %s")%tr("Geleekocher")) and dir.opens(4)==0,"introduce a tower without a build phase")
	await process_frame
	click(center(ui.automatic))
	check(not game.auto_wave,"auto off via HUD")
	await battle(2)
	game._physics_process(1./60)
	check(game.building and not p.ready,"manual build pause returns")
	check(ui.wave_banner.visible and ui.wave_title.text==tr("Neu: %s")%tr("Schneebesen") and dir.opens(5)==0 and dir.opens(6)==4,"introduce the broom before the first glider")
	await process_frame
	click(center(ui.tools[1]))
	point(dir.unproject_position(a.ground(10,-8)))
	dir.preview_time=0.
	dir.update(0.)
	ui.timer=0.
	ui.update(0.)
	var lane=a.routes.path(a.ground(a.ENTRY[2].x,a.ENTRY[2].y)).size()-1
	check(dir.detours.size()==1 and dir.detours[0].x==lane and ui.help.text.contains(tr("Weg %s").get_slice("%s",0)) and ui.help.text.contains("%d m"%dir.detours[0].y),"digging shows the route length")
	check(ui.status.visible and ui.status.text==tr("Keine Luftabwehr! Baue mit 6 einen Schneebesen"),"lasting warning before the first glider")
	click(center(ui.tools[5]))
	click(dir.unproject_position(a.ground(5,0)))
	check(a.tower_at(a.ground(5,0))>=0,"buy a broom")
	ui.timer=0.
	ui.update(0.)
	check(not ui.status.visible,"a broom ends the warning")
	click(center(ui.automatic))
	game._physics_process(1./60)
	check(game.auto_wave and not game.building,"auto starts current wave")
	await battle(3)
	key(KEY_T)
	check(not p.ready,"cancel auto before next start")
	key(KEY_ENTER)
	game._physics_process(1./60)
	check(not game.building and a.wave==4,"Enter starts current wave")
	await snapshot("welle-vier")
	check(ui.wave_title.text==tr("Welle %d")%4 and ui.wave_count.text==tr("%d Gegner")%60,"wave four banner")
	check(ui.wave_banner.mouse_filter==Control.MOUSE_FILTER_IGNORE,"banner does not capture clicks")
	key(KEY_SPACE)
	check(dir.focus==Vector3.ZERO and not dir.player.jump,"Space centers map without jumping")
	a.announce(["earth",Vector3(9,-4,0),3.35,false])
	var creaks=a.find_children("*","AudioStreamPlayer3D",true,false)
	check(not creaks.is_empty() and creaks[0].bus=="Effects","spatial cave warning routed to effects")
	var ceiling=a.ground(9,0)
	var roof=dir.unproject_position(a.to_global(ceiling))
	point(roof)
	dir.update(0.)
	check(dir.aim!=null and dir.ray_at.distance_to(ceiling)<.2,"aim at cave roof")
	key(KEY_B)
	check(a.caves.braces.size()==1 and a.caves.pending.is_empty(),"B supports the targeted ceiling before collapse")
	key(KEY_1)
	var stall=a.props.values().filter(func(prop): return prop.kind=="markt")[0]
	var awning=stall.parts.keys().filter(func(part): return part[0]=="D")[0]
	var house=dir.unproject_position(a.to_global(stall.body.transform*stall.parts[awning].form.bounds.get_center()))
	check(root.get_visible_rect().has_point(house),"visible roof target")
	point(house)
	dir.update(0.)
	ui.update(0.)
	check(ui.help.text.contains(tr("Dach")),"roof at mouse position after changing target")
	await create_timer(2.6).timeout
	check(not ui.wave_banner.visible and ui.wave_banner.modulate.a==0. and ui.phase.text.contains(tr("Welle %d")%4),"only announcement fades")
	while a.waiting>0: a._spawn()
	await process_frame
	await process_frame
	check(ui.launch.visible and not ui.launch.disabled,"early wave button")
	var gold=p.gold
	click(center(ui.launch))
	game._physics_process(1./60)
	check(not game.building and a.wave==5 and a.waiting==66 and a.enemies.size()==60,"call wave five with wave four still present")
	check(p.gold==gold+a.ALLOWANCE and not p.ready,"early start awards one build budget and consumes readiness")
	check(ui.wave_count.text.begins_with(tr("%d Gegner")%66) and ui.wave_count.text.contains(tr("Kirschriese")),"announce only the new enemies")
	key(KEY_6)
	click(center(ui.mode))
	check(not dir.overhead and dir.slot==5,"return click preserves selected tool")
	game.leave()
	await process_frame
	check(not game.auto_wave,"new match uses manual mode")
	print("CONTROLS failures ",failures)
	if failures: quit(1)
	else: game.close_game()
