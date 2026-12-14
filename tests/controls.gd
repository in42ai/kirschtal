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

func key(code):
	var k=InputEventKey.new()
	k.keycode=code
	k.physical_keycode=code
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
	for bus in [music,effects]:
		original.append([roundi(100*AudioServer.get_bus_volume_linear(bus)),AudioServer.is_bus_mute(bus)])
	choose("Sound")
	await process_frame
	await process_frame
	var sliders=game.ui.stack.find_children("*","HSlider",true,false)
	check(sliders.size()==2,"two volume controls")
	if sliders.size()!=2: return
	click(center(sliders[0]))
	check(is_equal_approx(AudioServer.get_bus_volume_linear(music),.5),"change music during playback")
	sliders[1].value=73
	choose("Stumm")
	check(AudioServer.is_bus_mute(music) and not AudioServer.is_bus_mute(effects),"mute just music")
	check(is_equal_approx(AudioServer.get_bus_volume_linear(effects),.73),"independent effect volume")
	game._effect("glocke")
	var bell=game.get_child(-1)
	check(bell is AudioStreamPlayer and bell.bus=="Effects" and bell.playing,"bell routed to effects")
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
	check(options.load(game.OPTIONS)==OK and options.get_value("sound","Music_muted",false) and options.get_value("sound","Effects")==73,"language change preserves sound settings")
	choose("Sound")
	await process_frame
	await process_frame
	choose("Einschalten")
	check(not AudioServer.is_bus_mute(music) and is_equal_approx(AudioServer.get_bus_volume_linear(music),.5),"restore previous music volume")
	sliders=game.ui.stack.find_children("*","HSlider",true,false)
	sliders[1].value=0
	check(AudioServer.is_bus_mute(effects) and not AudioServer.is_bus_mute(music),"zero silences only effects")
	await snapshot("sound-de")
	for i in 2:
		sliders[i].value=original[i][0]
		if original[i][1]: sliders[i].value=0
	choose("Zurück")
	await process_frame
	await process_frame
	choose("English")
	await process_frame
	await process_frame

func run():
	game=preload("res://main.tscn").instantiate()
	check(game.blood,"blood enabled by default")
	check(game.display_locale("system","de_AT")=="de" and game.display_locale("system","pt-BR")=="en","system language")
	check(game.display_locale("en","de")=="en" and game.display_locale("de","en")=="de","explicit language")
	root.add_child(game)
	await process_frame
	await process_frame
	choose("Multiplayer")
	await process_frame
	await process_frame
	var ip=game.ui.stack.find_children("*","LineEdit",true,false)[0]
	ip.text="192.168.1.256"
	choose("Beitreten")
	check(game.ui.status.visible and game.state=="home" and not game.room.lan,"bad address remains editable")
	for valid in ["10.0.0.1","172.16.0.9","172.31.0.9","192.168.2.2","127.0.0.1","169.254.1.2"]:
		check(game.room.local_ip(valid),"local address "+valid)
	for invalid in ["172.15.0.9","172.32.0.9","192.0.2.1","0.0.0.0","::1","10.0.0.1:8765",""]:
		check(not game.room.local_ip(invalid),"invalid LAN address "+invalid)
	await process_frame
	await process_frame
	choose("Mit Code beitreten")
	await process_frame
	await process_frame
	var fields=game.ui.stack.find_children("*","LineEdit",true,false)
	check(fields.size()==1,"only the invitation is required online")
	fields[0].text="kein gültiger Code"
	choose("Beitreten")
	check(game.ui.status.visible and game.state=="home" and not game.room.nostr,"invalid invitation stays editable")
	await process_frame
	await process_frame
	choose("Zurück")
	await process_frame
	await process_frame
	choose("Zurück")
	await process_frame
	await process_frame
	seed(8751)
	choose("Solo spielen")
	await physics_frame
	await physics_frame
	var dir=game.camera
	var middle=root.get_visible_rect().size*.5
	check(dir.slot==8 and dir.player.slot==8,"apple at start")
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
	check(tr("Welle %d / 9   ·   ")%3=="Wave 3 / 9   ·   ","formatted HUD in English")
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
	await physics_frame
	check(not game.paused and not dir.active_stroke,"resume without firing")
	key(KEY_0)
	check(dir.slot==9 and dir.player.slot==9,"egg on 0")
	key(KEY_9)
	check(dir.slot==8,"apple on 9")
	key(KEY_1)
	click(middle,MOUSE_BUTTON_WHEEL_UP)
	check(dir.slot==9,"wheel wraps to last tool")
	click(middle,MOUSE_BUTTON_WHEEL_DOWN)
	check(dir.slot==0,"wheel wraps to first tool")
	pan(18.)
	pan(32.)
	check(dir.slot==1,"trackpad scroll advances by one")
	key(KEY_1)
	key(KEY_V)
	await physics_frame
	check(dir.overhead and dir.slot==0,"view change preserves tool")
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
	for i in [1,2,7,5,4,0,6,8,9,3]:
		click(center(ui.tools[i]))
		await physics_frame
		check(dir.slot==i,"tool click %d"%i)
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
	click(center(ui.launch))
	await physics_frame
	await physics_frame
	check(not game.building and a.dirt_revision==initial,"start button, no digging")
	key(KEY_1)
	key(KEY_T)
	check(game.auto_wave,"auto enabled in battle")
	game.set_physics_process(false)
	await battle(1)
	check(a.roster[1].ready,"auto ready in next build phase")
	game._physics_process(1./60)
	check(not game.building and a.wave==2,"no waiting between waves")
	await process_frame
	click(center(ui.automatic))
	check(not game.auto_wave,"auto off via HUD")
	await battle(2)
	game._physics_process(1./60)
	check(game.building and not p.ready,"manual build pause returns")
	await process_frame
	click(center(ui.tools[5]))
	click(dir.unproject_position(a.ground(5,0)))
	check(a.tower_at(a.ground(5,0))>=0,"buy a broom")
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
	var house=dir.unproject_position(a.to_global(a.ground(-23,1)+Vector3(1.9,6.3,-1.65)))
	check(root.get_visible_rect().has_point(house),"visible roof target")
	point(house)
	dir.update(0.)
	ui.update(0.)
	check(ui.help.text.contains(tr("Dach")),"roof at mouse position after changing target")
	key(KEY_6)
	click(center(ui.mode))
	check(not dir.overhead and dir.slot==5,"return click preserves selected tool")
	game.leave()
	await process_frame
	check(not game.auto_wave,"new match uses manual mode")
	print("CONTROLS failures ",failures)
	if failures: quit(1)
	else: game.close_game()
