extends RefCounted
## Each column is a personal best in a single run, never an accumulated total.
const FIELDS=["wave","cleared","seconds","kills","damage","dug","tower_damage"]
var path=""
var book=ConfigFile.new()
var mode="Solo"
var previous=0
var reached=0 # Highest wave of all modes before this run.
var announced=false

func open(file):
	path=file
	if not FileAccess.file_exists(file): return OK
	var error=book.load(file)
	if error!=OK: path="" # Never overwrite an unreadable profile.
	return error

func best(category):
	return book.get_value(category,"best",{})

func begin(category):
	mode=category
	previous=best(mode).get("wave",0)
	reached=0
	for section in book.get_sections(): reached=maxi(reached,best(section).get("wave",0))
	announced=false

func new_wave(number):
	if announced or previous==0 or number<=previous: return false
	announced=true
	return true

func update(arena,id,building):
	var stats=arena.roster[id].stats
	var wave=arena.wave-int(building)
	if wave<1: return OK
	var run={"wave":wave,"cleared":arena.cleared,"seconds":floori(arena.age-stats.joined),
		"kills":stats.kills,"damage":roundi(stats.damage),"dug":snappedf(stats.dug,.1),
		"tower_damage":roundi(stats.tower_damage)}
	var high=best(mode).duplicate()
	var changed=false
	for key in FIELDS:
		if run[key]>high.get(key,-1):
			high[key]=run[key]
			if key=="tower_damage": high.tower=stats.tower
			changed=true
	if not changed: return OK
	book.set_value(mode,"best",high)
	if path.is_empty(): return OK
	return book.save(path)

static func duration(seconds):
	return "%d:%02d:%02d"%[seconds/3600,(seconds/60)%60,seconds%60]
