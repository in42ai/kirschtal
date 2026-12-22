extends RefCounted
## The host and the preview use the same deterministic wave schedule.
const Thief=preload("res://thieves.gd")
const FIRST_GLIDER=3
const BOSS_WAVES=[
	[Thief.KING],
	[Thief.BOSS],
	[Thief.KING,Thief.KING],
	[Thief.BOSS],
	[Thief.KING,Thief.BOSS,Thief.KING],
	[Thief.BOSS,Thief.KING,Thief.BOSS,Thief.KING],
]

static func bosses(number):
	if number<=0 or number%5!=0: return []
	return BOSS_WAVES[mini(number/5-1,BOSS_WAVES.size()-1)]

static func storm(number):
	return number%10==6

static func air_raid(number):
	return number%10==9

static func special(number):
	return number>=5 and (number%5==0 or number%10>=6)

static func title(number):
	if number<=0: return ""
	if number==5: return "Kirschriese"
	if number==10: return "Tante Einmach"
	if number==15: return "Zwei Kirschriesen"
	if number==20: return "Tante in Rüstung"
	if number==25: return "Drei Bosse"
	if number%5==0: return "Großangriff der Bosse"
	match number%10:
		6: return "Sturmnacht"
		7: return "Drei Fronten"
		8: return "Schleimhorde"
		9: return "Luftangriff"
	if number==1: return "Löffelfüße"
	if number==2: return "Siebträger & Schleime"
	if number==3: return "Erster Deckelsegler"
	if number==4: return "Segler & Ballons"
	match number%10:
		1: return "Turmjäger"
		2: return "Schanzer"
		3: return "Gepanzerte Elite"
	return "Sprinter"

static func hint(number):
	if number<=0: return ""
	if number==1: return "V für die Bauansicht · Mit 3 eine Kernmühle platzieren"
	if number==2: return "Siebträger von hinten erwischen"
	if number==3: return "Ein Deckelsegler späht das Tal aus. Baue einen Schneebesen."
	if number==4: return "Schütze deine Türme vor Bombenballons."
	if number==5: return "Kirschriese! Halte Abstand bei jedem Phasenwechsel."
	if number==10: return "Tante Einmach · Achte auf das Pfeifen"
	if number==15: return "Zwei Kirschriesen! Repariere deine Türme."
	if number==20: return "Tantes Rüstung hält Turmfeuer ab. Schieß selbst!"
	if number%5==0: return "Mehrere Bosse greifen nacheinander an. Nutze den Riesenkern!"
	match number%10:
		6: return "Gewitter und schnelle Diebe. Bremse sie mit Gelee."
		7: return "Alle drei Wege sind offen. Achte auf die roten Bomben der Turmjäger."
		8: return "Schleime teilen sich. Triff die Gruppen mit explosiven Eiern!"
		9: return "Nur Fluggegner! Schneebesen und Bienen schützen die Schüssel."
		1: return "Turmjäger werfen Bomben. Erledige sie zuerst."
		2: return "Schanzer füllen Gräben auf. Grabe ihre Dämme wieder ab."
		3: return "Goldene Rüstungen bremsen Turmfeuer. Greif selbst ein!"
	return "Die Sprinter mit den blauen Flügeln sind besonders schnell."

static func kind(number,index):
	# A boss' escort enters from the other lanes between arrivals.
	if index>=4 and (index-4)%11==0:
		var list=bosses(number)
		var rank=(index-4)/11
		if rank<list.size(): return list[rank]
	if air_raid(number): return Thief.BALLOON if index%5==1 else Thief.GLIDER
	if number%10==8 and index%5<3: return Thief.SLIME
	if number>=4 and index%17==12: return Thief.BALLOON
	if number>=3 and index%23==11: return Thief.LOGGER
	if number>=3 and index%19==9: return Thief.MOLE
	if number>=2 and index%13==7: return Thief.SLIME
	if number>=5 and index%8==5: return Thief.HEALER
	if number==FIRST_GLIDER and index==16: return Thief.GLIDER
	if number>FIRST_GLIDER and index%(10 if number==4 else 6)==4: return Thief.GLIDER
	if number>=2 and index%4==2: return Thief.SHIELD
	return Thief.RUNNER

static func role(number,index,kind_id):
	if kind_id==Thief.BOSS and number>=20: return Thief.ARMORED
	if number<5 or kind_id!=Thief.RUNNER: return Thief.ORDINARY
	# Introduce one new counter at a time. Later armies mix all four roles.
	var period=12 if number<10 else (9 if number<20 else 7)
	match index%period:
		0: return Thief.SPRINTER
		1:
			if number>=7: return Thief.HUNTER
		3:
			if number>=8: return Thief.PAVER
		5:
			if number>=10: return Thief.ARMORED
	return Thief.ORDINARY

static func interval(number,size):
	var seconds=maxf(46.,65.-.74*maxi(0,number-4))
	return clampf(seconds/size,.12,3.4)
