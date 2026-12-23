extends RefCounted
## Model, upgrade path and shot stats shared by the host and the workshop.
## Branch 0 is an unmodified tower, 1 and 2 are the two permanent choices.

const MODELS=["muehle","gelee","besen","brause","bienenstock","eis","chili","box","ventilator","banane"]
const PRICE=[40,50,45,75]
# Newcomers meet the towers one after the other, from these waves on.
const WAVE=[1,2,3,4]
const ATTACK=[18,9,24,49]
const DELAY=[.54,1.25,.68,3.8]
const REACH=[15,10,19,17]
const NAMES=["Kernmühle","Geleekocher","Schneebesen","Brausekessel"]
const HINTS=[
	"Feuert schnell auf einzelne Diebe","Bremst ganze Gruppen",
	"Fängt Deckelsegler und Ballons ab","Sprengt Krater und wirft Gruppen zurück"]

# Each pair belongs to one base in NAMES order. Both whisk branches keep
# their full range and cover the air before they attack ground troops.
const BRANCHES=[
	[
		{"model":0,"name":"Maschinengewehr","damage":26,"delay":.25,"reach":16,
			"hint":"Dauerfeuer aus rotierenden Läufen","improved":"Noch kürzere Feuerpausen"},
		{"model":4,"name":"Bienenstock","damage":45,"delay":.51,"reach":18,
			"hint":"Jagt Diebe am Boden und in der Luft","improved":"Schwarm trifft auch Nachbarn"}
	],[
		{"model":5,"name":"Eiskanone","damage":48,"delay":2.2,"reach":14,
			"hint":"Friert einen Dieb im Eisblock ein","improved":"Friert Gruppen im Eisblock ein"},
		{"model":9,"name":"Bananenwerfer","damage":32,"delay":1.7,"reach":12,
			"hint":"Bringt Gruppen auf Bananenschalen ins Rutschen","improved":"Diebe rutschen länger aus"}
	],[
		{"model":8,"name":"Ventilator","damage":40,"delay":.72,"reach":19,
			"hint":"Bläst Gruppen weg, auch in der Luft","improved":"Kräftigere Böen für die ganze Gruppe"},
		{"model":7,"name":"Boxhandschuh","damage":66,"delay":.84,"reach":19,
			"hint":"Boxt Diebe aus der Luft und vom Weg","improved":"Stärkerer Rückstoß bei jedem Treffer"}
	],[
		{"model":3,"name":"Explosivkanone","damage":115,"delay":2.6,"reach":18,
			"hint":"Schwere Granaten mit Flächenschaden","improved":"Größerer Explosionsradius"},
		{"model":6,"name":"Chilikanone","damage":24,"delay":2.35,"reach":17,
			"hint":"Entzündet Gruppen für drei Sekunden","improved":"Längere Brenndauer"}
	]]
const DAMAGE_SCALE=[1.,1.16,1.34]
const DELAY_SCALE=[1.,.96,.89]
const RAPID_SCALE=[1.,.82,.68]

static func _specialty(p):
	return BRANCHES[p.base][p.branch-1]

static func name_of(p):
	return _specialty(p).name if p.branch else NAMES[p.base]

static func description(p):
	if not p.branch: return HINTS[p.base]
	return _specialty(p).improved if p.level>=4 else _specialty(p).hint

static func upgrade_cost(p):
	return PRICE[p.base] if p.level<5 else 0

static func repair_cost(p):
	return ceili((p.maxhp-p.hp)/8.)

static func refund(p):
	return floori(PRICE[p.base]*p.level*.6)

static func next(p,branch=0):
	var preview=p.duplicate()
	advance(preview,branch)
	return preview

static func advance(p,branch):
	p.level+=1
	if p.level==3:
		p.branch=branch
		p.tower=_specialty(p).model
		p.kind=MODELS[p.tower]
	p.maxhp+=120
	p.hp=p.maxhp

static func damage(p):
	if not p.branch: return ATTACK[p.base]*(1.55 if p.level==2 else 1.)
	return roundi(_specialty(p).damage*DAMAGE_SCALE[p.level-3])

static func delay(p):
	if not p.branch: return DELAY[p.base]*(.76 if p.level==2 else 1.)
	var scale=RAPID_SCALE if p.tower==0 else DELAY_SCALE
	return _specialty(p).delay*scale[p.level-3]

static func reach(p):
	if not p.branch: return REACH[p.base]
	return _specialty(p).reach+p.level-3

static func hits_air(p):
	return p.tower in [2,4,7,8]
