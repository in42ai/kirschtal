extends Node

const Arena=preload("res://arena.gd")
const Director=preload("res://director.gd")
var room=preload("res://net/room.gd").new()
var sync=preload("res://net/sync.gd").new()
var catchup=preload("res://net/catchup.gd").new()
var ui=preload("res://interface.gd").new()
var loading=preload("res://loading.gd").new()
# Every audio bus with a volume control and its level in percent on the first start.
const SOUND_BUSES={"Music":50,"Weather":60,"Hits":70,"Effects":80}
# The recordings differ by more than 20 dB. These levels make them about equally loud,
# and quieter the more often they are heard.
const LOUDNESS={"kern":-23,"plopp":-20,"treffer":-14,"erde":-13,"bau":-10,"krach":-10,"kauen":-11,"loeffel":-5,"pfiff":-24,"glocke":-16,"bellen":-21}
const HITS=["kern","plopp","treffer"]
var sound_save=Timer.new()
var music=AudioStreamPlayer.new()
var filter_id=-1
var menu_world
var camera
var arenas=[]
var mine
var state="home"
var humans={}
var duel=false
var bots=0
var browser
var games := []
var online=false
var building=false
var auto_wave=false
const SaveGame=preload("res://save_game.gd")
const Waves=preload("res://waves.gd")
const Weather=preload("res://weather.gd")
const Celebration=preload("res://celebration.gd")
var celebration
var records=preload("res://records.gd").new()
var profile_dir=""
var save_path=""
var shopping=false
var remaining=0.
var paused=false
var opponent=600
var score_time=0.
var has_display=DisplayServer.get_name()!="headless"
var blood=true
var language="system"
const OPTIONS="user://einstellungen.cfg"
var clips={}
var models={}
var layouts={}
var effect_clock={}

func _ready():
	# Embedded arenas can supply a private profile or run entirely in memory.
	if get_tree().current_scene==self: profile_dir="user://"
	var profile_error=OK
	if not profile_dir.is_empty():
		save_path=profile_dir.path_join("spielstand.sav")
		profile_error=records.open(profile_dir.path_join("rekorde.cfg"))
	add_child(sound_save)
	if has_display:
		var options=ConfigFile.new()
		if FileAccess.file_exists(OPTIONS):
			if options.load(OPTIONS)!=OK: push_error("Could not read settings.")
			else:
				blood=options.get_value("effekte","blut",true)
				language=options.get_value("ui","language","system")
		for channel in SOUND_BUSES:
			var bus=AudioServer.get_bus_index(channel)
			AudioServer.set_bus_volume_linear(bus,clampi(options.get_value("sound",channel+"_level",SOUND_BUSES[channel]),1,100)/100.)
			AudioServer.set_bus_mute(bus,options.get_value("sound",channel+"_muted",false))
		sound_save.one_shot=true
		sound_save.timeout.connect(_save_sound)
		_apply_language()
	room.name="Room"
	sync.name="Sync"
	add_child(room)
	add_child(sync)
	catchup.name="CatchUp"
	add_child(catchup)
	add_child(ui)
	add_child(loading)
	music.bus="Music"
	add_child(music)
	room.opened.connect(_opened)
	room.joined.connect(_joined)
	room.failed.connect(_failed)
	room.notice.connect(ui.note)
	multiplayer.peer_disconnected.connect(_disconnected)
	sync.message.connect(ui.note)
	if has_display:
		get_tree().auto_accept_quit=false
		get_window().close_requested.connect(close_game)
		daylight()
		var low_pass=AudioEffectLowPassFilter.new()
		low_pass.cutoff_hz=720.
		filter_id=AudioServer.get_bus_effect_count(0)
		AudioServer.add_bus_effect(0,low_pass)
		AudioServer.set_bus_effect_enabled(0,filter_id,false)
		for name in ["wiese","welle","finale","erde","bau","plopp","krach","loeffel","kauen","pfiff","glocke"]:
			clips[name]=load("res://audio/%s.mp3"%name)
		clips.kern=_pip_sound()
		clips.treffer=_hit_sound()
		clips.bellen=preload("res://guard.gd").bark()
		_show_valley()
	ui.home()
	if profile_error!=OK: ui.note("Rekorde konnten nicht geladen werden.")

func close_game():
	if is_queued_for_deletion(): return
	if state=="play":
		_record()
		if can_save() and not checkpoint(): return
	# Stop streams before removing the players. Begin draining after the scene has left the tree.
	for child in get_children():
		if child is AudioStreamPlayer: child.stop()
	_finish_close(get_tree())
	queue_free()

static func _finish_close(tree):
	await tree.process_frame
	await tree.create_timer(.12).timeout
	tree.quit()

func _exit_tree():
	stop_browsing()
	if not sound_save.is_stopped(): _save_sound()
	if filter_id>=0: AudioServer.remove_bus_effect(0,filter_id)

func daylight():
	var world=WorldEnvironment.new()
	world.environment=Weather.air()
	add_child(world)
	var sun=DirectionalLight3D.new()
	sun.name="Sonne"
	sun.shadow_enabled=true
	sun.directional_shadow_max_distance=93
	sun.shadow_normal_bias=1.1
	sun.light_angular_distance=.6
	add_child(sun)
	Weather.paint(world.environment,sun)

# Loading the models and fitting colliders to the houses takes a second.
# Every arena of this session shares the results.
func new_arena(teams=1):
	var arena=Arena.new()
	var built=arenas.size()
	arena.building.connect(func(part,what): loading.step((built+part)/teams,what))
	arena.cached_models=models
	arena.layouts=layouts
	return arena

func _show_valley():
	_track("wiese")
	loading.open()
	menu_world=new_arena()
	add_child(menu_world)
	menu_world.setup_valley(211,true)
	_portrait(menu_world)
	loading.close()

# Knödel at eye level beside the menu panel, for the title and the final score.
func _portrait(world):
	var eye=Camera3D.new()
	world.add_child(eye)
	eye.fov=46
	eye.position=Vector3(1.25,1.72,5.75)
	eye.look_at(world.to_global(Vector3(-1.4,1.12,0)))
	eye.current=true

func _track(name):
	if not has_display or music.stream==clips[name]: return
	music.stream=clips[name]
	music.stream.loop=true
	music.volume_db=-16
	music.play()

func _effect(name):
	if not has_display or Time.get_ticks_msec()<effect_clock.get(name,0): return
	effect_clock[name]=Time.get_ticks_msec()+(40 if name=="kern" else 180)
	var player=AudioStreamPlayer.new()
	player.bus="Hits" if name in HITS else "Effects"
	player.stream=clips[name]
	player.volume_db=LOUDNESS[name]
	add_child(player)
	player.finished.connect(player.queue_free)
	player.play()

static func display_locale(choice:String,system:String)->String:
	var locale=system if choice=="system" else choice
	return "de" if locale.replace("-","_").get_slice("_",0).to_lower()=="de" else "en"

func _apply_language():
	TranslationServer.set_locale(display_locale(language,OS.get_locale_language()))
	get_window().title=tr("Kirschen für Knödel")
	if mine:
		for p in mine.roster.values():
			if p.bot: p.art.get_node("Name").text=p.nickname+tr(" · KI")

func _save_settings(choice:String,show_blood:bool):
	var options=ConfigFile.new()
	options.set_value("effekte","blut",show_blood)
	options.set_value("ui","language",choice)
	for channel in SOUND_BUSES:
		var bus=AudioServer.get_bus_index(channel)
		options.set_value("sound",channel+"_level",volume_percent(bus))
		options.set_value("sound",channel+"_muted",AudioServer.is_bus_mute(bus))
	return options.save(OPTIONS)==OK

func volume_percent(bus:int)->int:
	return roundi(100*AudioServer.get_bus_volume_linear(bus))

func set_volume(bus:int,percent:int):
	# Keep the last audible level so one click can restore it after muting.
	if percent>0: AudioServer.set_bus_volume_linear(bus,percent/100.)
	AudioServer.set_bus_mute(bus,percent==0)
	sound_save.start(.25)

func _save_sound():
	if not _save_settings(language,blood):
		ui.note("Einstellungen konnten nicht gespeichert werden.")

func set_language(choice:String):
	if not _save_settings(choice,blood):
		ui.note("Sprache konnte nicht gespeichert werden.")
		return
	language=choice
	_apply_language()
	ui.settings()

func toggle_blood():
	if not _save_settings(language,not blood):
		ui.note("Einstellungen konnten nicht gespeichert werden.")
		return
	blood=not blood
	if mine: mine.blood=blood

func _pip_sound():
	var clip=AudioStreamWAV.new()
	clip.format=AudioStreamWAV.FORMAT_16_BITS
	clip.mix_rate=22050
	var bytes=PackedByteArray()
	bytes.resize(3200)
	for i in 1600:
		var t=i/22050.
		var chirp=sin(TAU*(109.*t+4.4*(1.-exp(-116.*t))))
		bytes.encode_s16(i*2,roundi(24500*chirp*exp(-67.*t)))
	clip.data=bytes
	return clip

# Two soft wooden notes for a shot animal.
func _hit_sound():
	var clip=AudioStreamWAV.new()
	clip.format=AudioStreamWAV.FORMAT_16_BITS
	clip.mix_rate=22050
	var bytes=PackedByteArray()
	bytes.resize(16000)
	for i in 8000:
		var sample=0.
		for note in [[0.,330.],[.075,494.]]:
			var t=i/22050.-note[0]
			if t>0.: sample+=(sin(TAU*note[1]*t)+.22*sin(TAU*note[1]*3.9*t)*exp(-40.*t))*exp(-17.*t)*minf(1.,t*250.)
		bytes.encode_s16(i*2,roundi(15000*sample))
	clip.data=bytes
	return clip

func mute():
	AudioServer.set_bus_mute(0,not AudioServer.is_bus_mute(0))
	ui.update_mute()

func can_save():
	return state=="play" and not online and not duel and bots==0 and not save_path.is_empty()

func checkpoint():
	var err=SaveGame.write(self,save_path)
	if err==OK: return true
	if has_display:
		if not paused or shopping:
			paused=true
			shopping=false
			mine.process_mode=Node.PROCESS_MODE_DISABLED
			camera.cancel_stroke()
			ui.menu_pause()
		ui.note("Speichern fehlgeschlagen. Prüfe den freien Speicherplatz.")
	push_error("Checkpoint: "+error_string(err))
	return false

func save_and_leave():
	if checkpoint(): leave()

func continue_solo():
	var err=SaveGame.resume(self,save_path)
	if err!=OK:
		leave()
		ui.note("Spielstand konnte nicht geladen werden.")
		return
	_track("wiese" if building else ("finale" if mine.wave%5==0 else "welle"))
	if building: _brief()

func solo():
	online=false
	duel=false
	bots=0
	humans={1:{"side":0,"ready":true}}
	launch()

func local_party():
	online=false
	_show_lobby({1:{"side":0,"ready":true}},false,1)

func browse_games():
	if not browser:
		var interfaces=room.lan_interfaces if not room.lan_interfaces.is_empty() else IP.get_local_addresses()
		browser=preload("res://net/browser.gd").new(room.nostr_relays,interfaces)
		browser.changed.connect(func(entries,status):
			games=entries
			ui.update_games(entries,status))
	browser.poll(true)

func stop_browsing():
	if browser:
		browser.close()
		browser=null
	games=[]

func _connecting():
	stop_browsing()
	state="connecting"
	ui.connecting()

func host_lan(title:String="Kirschtal",password:String=""):
	_connecting()
	room.host_lan(title,password)

func join_lan(address:String,password:String=""):
	_connecting()
	room.join_lan(address.strip_edges(),password)

func host_nostr(title:String,password:String=""):
	_connecting()
	room.host_nostr(title,password)

func join_game(entry:Dictionary,password:String=""):
	_connecting()
	if entry.lan: room.join_lan(entry.address,password,entry.id)
	else: room.join_nostr(entry,password)

func _failed(text):
	var connecting=state in ["connecting","loading"]
	leave()
	if connecting and has_display: ui.multiplayer_menu()
	ui.note(text)

func _opened():
	online=true
	humans={1:{"side":0,"ready":true}}
	lobby_update()

func _joined():
	online=true
	_enter.rpc_id(1)

func _disconnected(id):
	if not multiplayer.is_server(): return
	catchup.remove(id)
	sync.forget(id)
	if not humans.has(id): return
	humans.erase(id)
	if state=="room": lobby_update()
	elif state=="play":
		for a in arenas:
			if a.roster.has(id):
				a.announce(["bot",id])
		_update_party()
		ui.note("Ein KI-Spieler übernimmt.")

func _update_party():
	bots=-humans.size()
	for a in arenas: bots+=a.roster.size()
	for id in multiplayer.get_peers():
		if humans.has(id) and sync._can_send(id):
			_party.rpc_id(id,humans,bots)

@rpc("authority","reliable")
func _party(people,npcs):
	if state=="play" and people.size()<humans.size(): ui.note("Ein KI-Spieler übernimmt.")
	humans=people
	bots=npcs

@rpc("any_peer","reliable")
func _enter():
	var id=multiplayer.get_remote_sender_id()
	if not multiplayer.is_server() or humans.has(id) or catchup.pending.has(id): return
	if state not in ["room","play"] or humans.size()+catchup.pending.size()>=16:
		multiplayer.multiplayer_peer.disconnect_peer(id)
		return
	if state=="play":
		# Reserve the team, not a particular bot, until the guest has loaded.
		var count=[0,0]
		for h in humans.values(): count[h.side]+=1
		for job in catchup.pending.values(): count[job.arena.team]+=1
		catchup.send(id,arenas[1 if duel and count[1]<count[0] else 0])
		return
	humans[id]={"side":humans.size()%2 if duel else 0,"ready":false}
	bots=mini(bots,16-humans.size())
	lobby_update()

func _expand_team(a,id=0):
	var index=0
	for team in arenas: index+=team.roster.size()
	# Join inside the protected picnic area, away from the original spawn ring.
	var spot=Vector3(0,0,3.2).rotated(Vector3.UP,index*TAU/16.)
	spot=a.ground(spot.x,spot.z)+Vector3.UP*.15
	a.announce(["add_player",id if id else -index-1,id==0,index,spot])

func _admit(id,a):
	var previous=0
	for peer in a.roster:
		if a.roster[peer].bot:
			previous=peer
			break
	if previous:
		a.announce(["handover",previous,id,a.roster[previous].at])
	else:
		_expand_team(a,id)
		if duel: _expand_team(arenas[1-a.team])
	humans[id]={"side":a.team,"ready":true}
	_update_party()
	_join_live.rpc_id(id,duel,building,remaining,a.wave,a.cleared,a.roster[id].next_bonus,a.pit_ready,sync._pack(a))

@rpc("authority","reliable")
func _join_live(versus,prep,seconds,number,cleared,bonus,pit_available,sample):
	if state!="loading" or not mine or not mine.roster.has(multiplayer.get_unique_id()): return
	catchup.clear()
	duel=versus
	building=prep
	remaining=seconds
	mine.wave=number
	mine.cleared=cleared
	mine.roster[multiplayer.get_unique_id()].next_bonus=bonus
	mine.lane=(number-1)%3
	mine.pit_ready=pit_available
	_play()
	sync._snapshot(mine.seed_value,sample)
	_track("wiese" if prep else ("finale" if number%5==0 else "welle"))

func lobby_update():
	if online: _show_lobby.rpc(humans,duel,bots)
	else: _show_lobby(humans,duel,bots)

@rpc("authority","call_local","reliable")
func _show_lobby(people,versus,npcs):
	_clear_game()
	humans=people
	duel=versus
	bots=npcs
	state="room"
	if humans.has(multiplayer.get_unique_id()):
		room.joined_lobby()
		ui.lobby()

func set_mode(versus):
	if not multiplayer.is_server(): return
	duel=versus
	var i=0
	for id in humans:
		humans[id].side=i%2 if duel else 0
		humans[id].ready=id==1
		i+=1
	lobby_update()

func set_bots(change):
	bots=clampi(bots+change,0,16-humans.size())
	lobby_update()

func ready_lobby():
	_change.rpc_id(1,false)

func change_side():
	if multiplayer.is_server():
		humans[1].side=1-humans[1].side
		lobby_update()
	else: _change.rpc_id(1,true)

@rpc("any_peer","reliable")
func _change(switch):
	var id=multiplayer.get_remote_sender_id()
	if multiplayer.is_server() and state=="room" and humans.has(id):
		var h=humans[id]
		if switch and duel:
			h.side=1-h.side
			h.ready=false
		else: h.ready=not h.ready
		lobby_update()

func launch():
	if not multiplayer.is_server(): return
	if online:
		for id in multiplayer.get_peers():
			if not humans.has(id):
				ui.note("Ein Gast verbindet sich gerade.")
				return
	var sides=[{},{}] if duel else [{}]
	for id in humans:
		if not humans[id].ready:
			ui.note("Noch nicht alle sind bereit.")
			return
		sides[humans[id].side][id]=false
	for i in bots:
		var team=1 if duel and sides[1].size()<sides[0].size() else 0
		sides[team][-i-1]=true
	if duel and sides[0].size()!=sides[1].size():
		ui.note("Gleich große Teams bilden oder KI ergänzen.")
		return
	var world_seed=randi_range(1,10000000)
	if online:
		_start.rpc(sides,world_seed)
	else: _start(sides,world_seed)
	start_wave(1)

@rpc("authority","call_local","reliable")
func _start(sides,world_seed):
	loading.open()
	_clear_game()
	_hide_valley()
	var me=multiplayer.get_unique_id()
	var order=humans.keys()
	for i in bots: order.append(-i-1)
	for i in sides.size():
		if not multiplayer.is_server() and not sides[i].has(me): continue
		var a=new_arena(sides.size() if multiplayer.is_server() else 1)
		add_child(a)
		a.position.x=i*340
		a.setup(world_seed,i,sides[i],me,multiplayer.is_server(),order)
		arenas.append(a)
		if sides[i].has(me): mine=a
	_play()
	loading.close()

func _hide_valley():
	if is_instance_valid(menu_world):
		remove_child(menu_world)
		menu_world.queue_free()
		menu_world=null

func _play():
	var me=multiplayer.get_unique_id()
	mine.blood=blood
	records.begin("Teamduell" if duel else ("Koop" if online or bots>0 else "Solo"))
	mine.sound.connect(_effect)
	sync.bind(arenas)
	state="play"
	paused=false
	score_time=0.
	opponent=600
	if has_display:
		camera=Director.new()
		mine.add_child(camera)
		camera.command.connect(sync.action)
		camera.selected.connect(ui.pick)
		camera.inspect_tower.connect(ui.inspect_tower)
		camera.hint.connect(ui.note)
		camera.diving.connect(func(wet): AudioServer.set_bus_effect_enabled(0,filter_id,wet))
		camera.watch(mine,me)
		# Both teams of a duel start with the same towers.
		camera.known=mine.Towers.WAVE.max() if duel else records.reached
		celebration=Celebration.new()
		mine.add_child(celebration)
		ui.game()
		Input.mouse_mode=Input.MOUSE_MODE_CAPTURED
	print("KIRSCHTAL_START ",me," ",mine.team," ",mine.roster.size())

func start_wave(number):
	_change_phase(number,true)

func _change_phase(number,prep):
	# A guest can close the native data channel while the host builds the map.
	if online:
		for id in multiplayer.get_peers():
			if sync._can_send(id): _phase.rpc_id(id,number,prep)
	_phase(number,prep)

@rpc("authority","reliable")
func _phase(number,prep):
	if state!="play": return
	building=prep
	remaining=55. if number==1 else 28.
	for a in arenas:
		# Calling the next wave during combat skips its build phase.
		if number!=a.wave: a.prepare(number)
		if not prep: a.begin()
	if prep:
		_track("wiese")
		if auto_wave: ready_for_wave()
		_brief()
		if can_save(): checkpoint()
	else:
		_track("finale" if number%5==0 else "welle")
		mine.village.toll()
		if mine.village.works("glockenturm"): _effect("glocke")
		if has_display and not paused:
			ui.announce_wave(number,mine.waiting)
			# An early start skips the build phase and its banner.
			if camera.introduced()>=0: ui.remind_tower(camera.introduced())
		if records.new_wave(number) and celebration: celebration.play(number,true,false)
		_record()

func _brief():
	ui.note(Waves.hint(mine.wave))
	if has_display and not paused and camera.introduced()>=0: ui.announce_tower(camera.introduced())

func toggle_auto_wave():
	auto_wave=not auto_wave
	if building: ready_for_wave(auto_wave)
	if auto_wave:
		ui.note("Automatisch bereit bei jeder Welle" if online else "Neue Wellen starten sofort")
	else: ui.note("Baupausen wieder aktiv")

func available_wave(a):
	if building: return a.wave
	if a.waiting==0 and a.sent>0: return a.wave+1
	return 0

func ready_for_wave(ready=true):
	if state!="play": return
	var number=available_wave(mine)
	if not number: return
	mine.roster[multiplayer.get_unique_id()].ready=ready
	if not multiplayer.is_server(): _ready_up.rpc_id(1,number,ready)

@rpc("any_peer","reliable")
func _ready_up(wave:int,ready:bool):
	if not multiplayer.is_server() or state!="play" or wave<=0: return
	var id=multiplayer.get_remote_sender_id()
	for a in arenas:
		if wave==available_wave(a) and a.roster.has(id) and not a.roster[id].bot:
			a.roster[id].ready=ready

func _record():
	if not mine or not mine.roster.has(multiplayer.get_unique_id()): return
	if records.update(mine,multiplayer.get_unique_id(),building)!=OK:
		ui.note("Rekorde konnten nicht gespeichert werden.")

@rpc("authority","unreliable_ordered")
func _score(other,stats):
	if state!="play": return
	opponent=other
	mine.roster[multiplayer.get_unique_id()].stats=stats

@rpc("authority","reliable")
func _cleared(number):
	if state!="play" or number<=mine.cleared: return
	var old=mine.cleared
	for a in arenas: a.cleared=number
	if multiplayer.is_server():
		for a in arenas:
			for id in a.roster:
				var p=a.roster[id]
				if p.bot and number>=p.next_bonus:
					a.fair.choose(id,a.fair.offers(p)[0],p.next_bonus)
	var milestone=number-number%5
	if milestone>old and celebration: celebration.play(milestone,false)
	_record()

func _progress(dt):
	var lost=false
	var ready=true
	var waiting=false
	var complete=mine.wave
	score_time-=dt
	for a in arenas:
		if a.hp<=0: lost=true
		if a.waiting>0: waiting=true
		# Earlier waves may still have survivors after an early start.
		if a.waiting>0 or building: complete=mini(complete,a.wave-1)
		if complete>mine.cleared:
			for enemy in a.enemies.values():
				complete=mini(complete,enemy.wave-1)
				if complete<=mine.cleared: break
			for child in a.raiders.young: complete=mini(complete,child[2]-1)
		for id in a.roster:
			var p=a.roster[id]
			if p.bot: continue
			if not p.ready: ready=false
			if score_time<0:
				var other=arenas[1-a.team].hp if duel else 0
				if id==1: opponent=other
				elif sync._can_send(id): _score.rpc_id(id,other,p.stats)
	if score_time<0: score_time=.5
	if lost:
		var scores=arenas.map(func(a): return a.report())
		var personal={}
		for a in arenas:
			for id in a.roster:
				if not a.roster[id].bot: personal[id]=a.roster[id].stats
		if online: _finish.rpc(scores,personal)
		else: _finish(scores,personal)
		return
	if complete>mine.cleared:
		if online:
			for id in multiplayer.get_peers():
				if sync._can_send(id): _cleared.rpc_id(id,complete)
		_cleared(complete)
	if building:
		if remaining<=0 or ready:
			_change_phase(mine.wave,false)
	elif not waiting and ready:
		_change_phase(mine.wave+1,false)
	elif complete==mine.wave:
		start_wave(mine.wave+1)

@rpc("authority","call_local","reliable")
func _finish(scores,personal={}):
	if state in ["connecting","loading"]:
		_failed("Die Partie ist bereits beendet.")
		return
	if online and multiplayer.is_server(): room.lock()
	var me=multiplayer.get_unique_id()
	if personal.has(me): mine.roster[me].stats=personal[me]
	_record()
	var save_error=SaveGame.clear(save_path) if can_save() else OK
	if celebration: celebration.hide_banner()
	catchup.clear()
	sync.clear()
	state="end"
	shopping=false
	paused=false
	var own=scores[mine.team]
	var title="Schüssel kaputt"
	if duel:
		var other=scores[1-mine.team][0]
		title="Remis" if other==own[0] else ("Team gewinnt!" if own[0]>other else "Team verliert")
	if has_display:
		_portrait(mine)
		AudioServer.set_bus_effect_enabled(0,filter_id,false)
		camera.hide_preview()
		camera.hands.hide()
		for p in mine.roster.values(): p.art.hide()
		mine.finale(own[0]>0)
	_track("wiese")
	_effect("glocke" if own[0]>0 else "krach")
	ui.result(title,tr("Welle %d   ·   Diebe erwischt %d\nSchüssel noch bei %d von %d")%[mine.wave,own[1],own[0],mine.bowl_limit],own if own.size()>2 else mine.report())
	if save_error!=OK: ui.note("Spielstand konnte nicht entfernt werden.")
	print("KIRSCHTAL_END ",scores)

func replay():
	if online:
		for id in humans: humans[id].ready=id==1
		room.unlock()
		lobby_update()
	elif bots>0: lobby_update()
	else: solo()

func _clear_game():
	shopping=false
	catchup.clear()
	auto_wave=false
	if filter_id>=0: AudioServer.set_bus_effect_enabled(0,filter_id,false)
	sync.clear()
	for a in arenas:
		remove_child(a)
		a.queue_free()
	arenas.clear()
	celebration=null
	mine=null
	camera=null
	paused=false

func leave():
	if state=="play": _record()
	stop_browsing()
	state="home"
	room.leave()
	online=false
	duel=false
	bots=0
	humans.clear()
	_clear_game()
	if has_display and not is_instance_valid(menu_world): _show_valley()
	ui.home()

func shop():
	if state!="play": return
	if shopping:
		resume()
		return
	if not mine.village.works("markt"):
		ui.note(mine.village.LOST.markt)
		return
	shopping=true
	paused=true
	camera.cancel_stroke()
	camera.player.move=Vector3.ZERO
	if not online:
		for a in arenas: a.process_mode=Node.PROCESS_MODE_DISABLED
	ui.market()

func resume():
	shopping=false
	if not online:
		for a in arenas: a.process_mode=Node.PROCESS_MODE_INHERIT
	paused=false
	ui.game()
	Input.mouse_mode=Input.MOUSE_MODE_VISIBLE if camera.overhead else Input.MOUSE_MODE_CAPTURED

func _unhandled_input(event):
	if state=="play" and ui.workshop:
		if event is InputEventKey and event.pressed and not event.echo:
			if event.physical_keycode==KEY_E or event.keycode==KEY_ESCAPE: ui.close_workshop()
			elif event.keycode==KEY_M: mute()
		elif event is InputEventMouseButton and event.pressed and event.button_index==MOUSE_BUTTON_RIGHT:
			ui.close_workshop()
		return
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode==KEY_M: mute()
		if state=="play" and event.physical_keycode==KEY_G and (not paused or shopping):
			shop()
			return
		if state=="play" and not paused and event.keycode in [KEY_F1,KEY_F2,KEY_F3]:
			ui.select_gift(event.keycode-KEY_F1)
			return
		if event.keycode==KEY_ESCAPE:
			if state=="play":
				if paused: resume()
				else:
					paused=true
					if not online:
						for a in arenas: a.process_mode=Node.PROCESS_MODE_DISABLED
					camera.player.move=Vector3.ZERO
					camera.cancel_stroke()
					ui.menu_pause()
			else: leave()
			return
		if state=="play" and not paused:
			if event.keycode in [KEY_ENTER,KEY_KP_ENTER]: ready_for_wave()
			if event.physical_keycode==KEY_T: toggle_auto_wave()
	if state=="play" and not paused:
		camera.handle(event)

func _physics_process(dt):
	if state!="play" or (paused and not online): return
	if building:
		remaining=maxf(0.,remaining-dt)
		if remaining<=mine.village.WARNING: mine.village.toll()
	if has_display:
		if not paused and not ui.workshop: camera.update(dt)
		var p=camera.player
		sync.input_move(p.move,p.yaw,p.jump)
		if not multiplayer.is_server(): mine.walk(p,dt)
	for a in arenas: a.tick(dt)
	if multiplayer.is_server(): _progress(dt)

func _process(dt):
	if browser: browser.poll()
	if online and multiplayer.is_server() and state in ["room","play"]:
		room.update_listing(humans.size()+catchup.pending.size(),duel,mine.wave if state=="play" else 0,state=="play" and building)
	if not has_display: return
	if state=="play" and (not paused or online):
		mine.render(dt,multiplayer.get_unique_id())
	if is_instance_valid(menu_world):
		menu_world.render(dt,1)
		menu_world.age+=dt
	if shopping: ui.market_view.refresh(dt)
	elif not paused: ui.update(dt)
