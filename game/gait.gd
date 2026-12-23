extends RefCounted
## Skeleton of one four-legged animal. A species in woodland.gd fills in the pose.
## The host reads from it where the head can be hit, with or without a model. apply()
## hangs neck, head and legs on the moving body and reaches for the footprints.
## Everything follows from the trail and the shared clock. Only an interrupted pose
## is remembered, so that a fright does not make the limbs jump.

enum {FRONT_L,FRONT_R,HIND_L,HIND_R,TIP,SHIFT=8,TURN,HEAD,NECK,EAR_L,EAR_R,TAIL,FACE,GAZE,CHANNELS}
const LEGS=["VorderbeinL","VorderbeinR","HinterbeinL","HinterbeinR"]
# From ankle or knee to the ball of the front and the hind foot.
const SOLES={
	"hase":[Vector3(0,-.085,.05),Vector3(0,-.08,.2)],
	"reh":[Vector3(0,-.5,-.03),Vector3(0,-.52,.11)],
	"waschbaer":[Vector3(0,-.1,.07),Vector3(0,-.1,.07)],
	"baer":[Vector3(0,-.235,.2),Vector3(0,-.235,.2)]
}
const LID_CLOSED=1.24
# Pivots of body, neck and head at rest. The host needs them without loading a model,
# tests/wildlife.gd compares them with the art.
const JOINTS={
	"hase":{"Koerper":Vector3(0,.36,-.07),"Kopf":Vector3(0,.5,.15)},
	"reh":{"Koerper":Vector3(0,1.,-.09),"Hals":Vector3(0,1.1,.33),"Kopf":Vector3(0,1.43,.55)},
	"waschbaer":{"Koerper":Vector3(0,.43,-.12),"Kopf":Vector3(0,.55,.2)},
	"baer":{"Koerper":Vector3(0,.93,-.1),"Kopf":Vector3(0,1.16,.6)}
}

var model:Node3D
var kind:String
var seed_value:float
var path={}
var since=0.
# Offsets of the feet, their tilt in TIP+i, then body, head and face. FACE holds
# lids, extra (nose, jaw or cherry in the paws), and how far the body is squashed.
var pose=PackedVector3Array()
var interrupted=PackedVector3Array()
# Height of the whole animal above the ground while it hops.
var height=0.
var fallen=0.
var cherry_spin=Vector3.ZERO
var body_rest:Vector3
var neck_rest:Vector3
var head_rest:Vector3
var tail_rest:Vector3
var eyes_rest:Vector3
var extra_rest:Vector3
var legs:Array[Node3D]=[]
var feet:Array[Node3D]=[]
var hips=PackedVector3Array()
var shins=PackedVector3Array()
var soles=PackedVector3Array()
var balls=PackedVector3Array()
var body:Node3D
var neck:Node3D
var head:Node3D
var tail:Node3D
var eyes:Node3D
var lid:Node3D
var ear_l:Node3D
var ear_r:Node3D
var extra:Node3D

func _init(species:String,id:int):
	kind=species
	seed_value=id*7.31
	pose.resize(CHANNELS)
	interrupted.resize(CHANNELS)
	body_rest=JOINTS[kind].Koerper
	neck_rest=JOINTS[kind].get("Hals",Vector3.ZERO)
	head_rest=JOINTS[kind].Kopf
	for joints in [hips,shins,soles,balls]: joints.resize(4)

func wear(art:Node3D):
	model=art
	for i in 4:
		var leg:Node3D=art.get_node(LEGS[i])
		var foot:Node3D=leg.get_child(0)
		var sole:Vector3=SOLES[kind][i/2]
		legs.append(leg)
		feet.append(foot)
		hips[i]=leg.position
		shins[i]=foot.position
		soles[i]=sole
		balls[i]=leg.position+foot.position+sole
	body=art.get_node("Koerper")
	neck=art.get_node_or_null("Hals")
	head=art.get_node("Kopf")
	tail=art.get_node("Schwanz")
	eyes=head.get_node("Blick")
	lid=head.get_node("Lid")
	ear_l=head.get_node("OhrL")
	ear_r=head.get_node("OhrR")
	match kind:
		"hase": extra=head.get_node("Nase")
		"baer": extra=head.get_node("Kiefer")
		"waschbaer":
			extra=art.get_node("Kirsche")
			extra.hide()
	tail_rest=tail.position
	eyes_rest=eyes.position
	if extra: extra_rest=extra.position

func follow(trail,age:float):
	path=trail
	since=age
	interrupted=pose.duplicate()
	fallen=height

# The same number for everybody until the next trail begins.
func chance(salt:float) -> float:
	return fposmod(sin(path.start*91.73+seed_value+salt)*4375.85,1.)

# Footprints of a stride. p counts strides since the start of the trail, n its length,
# middle and half say when the foot is in the air. Returns its place relative to the
# hip in strides, the progress of a swing or 0, and how wide that swing is.
static func step(p:float,n:float,middle:float,half:float) -> Vector3:
	var k=floorf(p-middle+.5)-1.
	var place=clampf(middle+k-.5,0.,n)
	for i in 3:
		var goal=clampf(middle+k+.5,0.,n)
		var wide=goal-place
		if wide>0.:
			# Short steps gather the feet at both ends of the trail.
			var time=wide*2.*half
			var lift=clampf(middle+k-half,0.,n-time)
			if p<=lift: break
			var land=clampf(middle+k+half,lift+time,maxf(n,lift+time))
			if p<land:
				var q=(p-lift)/(land-lift)
				return Vector3(place+wide*smoothstep(0.,1.,q)-p,q,wide)
			place=goal
		k+=1.
	return Vector3(place-p,0.,0.)

# Turning on the spot: diagonal pairs of feet take turns, the others stay planted.
func pivot(w:float,angle:float,lift:float):
	var count=1+int(absf(angle)/.9)
	var beat=w*count
	var part=fmod(beat,1.)
	var facing=angle*smoothstep(0.,1.,w)
	for i in 4:
		var first=i==FRONT_L or i==HIND_R
		var q=clampf(part*2.-(0. if first else 1.),0.,1.)
		var spin=angle*minf(1.,(floorf(beat)+smoothstep(0.,1.,q))/count)-facing
		pose[i]+=balls[i].rotated(Vector3.UP,spin)-balls[i]+Vector3.UP*lift*sin(PI*q)

# Lean the body back or forward around the hips. drop lowers them.
func rear(angle:float,around:Vector3,drop:float):
	pose[SHIFT]+=around-body_rest+(body_rest-around).rotated(Vector3.RIGHT,angle)+Vector3.DOWN*drop
	pose[TURN].x+=angle

func frame() -> Transform3D:
	return Transform3D(Basis.from_euler(pose[TURN]),body_rest+pose[SHIFT])

# Hold a leg up from its shoulder. fold bends the knee, side swings it inwards,
# ahead stretches it out of the fur.
func hold(i:int,angle:float,fold:float,weight:float,side=0.,ahead=0.):
	var hip=frame()*(hips[i]-body_rest)
	var ball=hip+shins[i].rotated(Vector3.RIGHT,angle)+soles[i].rotated(Vector3.RIGHT,angle+fold)
	ball+=Vector3(side,0,ahead)
	pose[i]=pose[i].lerp(ball-balls[i],weight)
	pose[TIP+i].x=lerpf(pose[TIP+i].x,angle+fold,weight)

static func _angle(v:Vector3) -> float:
	return atan2(-v.z,-v.y)

func _reach(i:int,carried:Transform3D):
	var hip=carried*(hips[i]-body_rest)
	var ball=balls[i]+pose[i]
	var leg=legs[i]
	if kind!="reh":
		# A stout leg stays straight and slides up into the fur, the paw keeps its tilt.
		var paw=Basis(Vector3.RIGHT,pose[TIP+i].x)
		var ankle=ball-paw*soles[i]
		var line=ankle-hip
		var roll=atan2(line.x-shins[i].x,maxf(.05,absf(line.y)))
		var turn=Basis(Vector3.BACK,clampf(roll,-.6,.6))*Basis(Vector3.RIGHT,wrapf(_angle(line)-_angle(shins[i]),-PI,PI))
		leg.transform=Transform3D(turn,ankle-turn*shins[i])
		feet[i].basis=turn.transposed()*paw
		return
	# Long legs bend: wrists forwards, hocks backwards. A shoulder slides some way after
	# a planted hoof, but not after one in the air.
	var line=ball-hip
	var stretch=shins[i].length()+soles[i].length()+lerpf(.3,.06,smoothstep(0.,.1,pose[i].y))
	if line.length()>stretch:
		line*=stretch/line.length()
		ball=hip+line
	var side=Basis(Vector3.BACK,atan2(line.x-shins[i].x-soles[i].x,maxf(.2,-line.y)))
	line=side.transposed()*line
	var a=Vector2(shins[i].y,shins[i].z).length()
	var b=Vector2(soles[i].y,soles[i].z).length()
	var far=clampf(Vector2(line.y,line.z).length(),.3,a+b-.002)
	var inner=acos(clampf((a*a+far*far-b*b)/(2.*a*far),-1.,1.))
	var outer=acos(clampf((b*b+far*far-a*a)/(2.*b*far),-1.,1.))
	if i<HIND_L: inner=-inner
	else: outer=-outer
	var way=_angle(line)
	var upper=way+inner-_angle(shins[i])
	var lower=way+outer-_angle(soles[i])
	var turn=side*Basis(Vector3.RIGHT,upper)
	leg.transform=Transform3D(turn,ball-turn*shins[i]-side*soles[i].rotated(Vector3.RIGHT,lower))
	feet[i].rotation.x=lower-upper

# Fade over from whatever a new trail has interrupted.
func settle(age:float):
	var haste=.14 if path.has("flee") else .22
	if age-since<haste:
		var w=smoothstep(0.,1.,(age-since)/haste)
		for i in CHANNELS: pose[i]=interrupted[i].lerp(pose[i],w)
		height=lerpf(fallen,height,w)

func _head(carried:Transform3D) -> Vector3:
	if kind!="reh": return carried*(head_rest-body_rest)
	var spine=carried.basis*Basis.from_euler(pose[NECK])
	return carried*(neck_rest-body_rest)+spine*(head_rest-neck_rest)

# How far the pose carries a point of the head away from its place at rest.
func head_offset(point:Vector3) -> Vector3:
	return _head(frame())+Basis.from_euler(pose[HEAD])*(point-head_rest)-point

func apply():
	model.position.y=height
	var carried=frame()
	var squash=pose[FACE].z
	body.transform=Transform3D(carried.basis.scaled_local(Vector3(1.-.35*squash,1.+squash,1.-.8*squash)),carried.origin)
	head.rotation=pose[HEAD]
	head.position=_head(carried)
	if neck: neck.transform=Transform3D(carried.basis*Basis.from_euler(pose[NECK]),carried*(neck_rest-body_rest))
	tail.transform=Transform3D(carried.basis*Basis.from_euler(pose[TAIL]),carried*(tail_rest-body_rest))
	ear_l.rotation=pose[EAR_L]
	ear_r.rotation=pose[EAR_R]
	lid.rotation.x=LID_CLOSED*pose[FACE].x
	eyes.position=eyes_rest+pose[GAZE]
	match kind:
		"hase": extra.position=extra_rest+Vector3(0,.0045*pose[FACE].y,0)
		"baer": extra.rotation.x=pose[FACE].y
		"waschbaer":
			extra.visible=pose[FACE].y>.25
			var paws=(balls[0]+pose[0]+balls[1]+pose[1])*.5
			extra.transform=Transform3D(Basis.from_euler(cherry_spin),paws+Vector3(0,.035,.015))
	for i in 4: _reach(i,carried)
