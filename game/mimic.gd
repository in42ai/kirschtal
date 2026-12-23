extends RefCounted
## Faces, ears, elbows, knees and everything that dangles. art/forms.py puts the joints into the
## models and the shader bends them. This script decides how a thief feels and what lags behind.

const POSE={"jaw":"pose1","mouth_l":"pose2","mouth_r":"pose3","brow_l":"pose4","brow_r":"pose5",
	"lid_l":"pose6","lid_r":"pose7","under":"pose8","gaze":"pose9","pupil":"pose10",
	"ear_l":"pose11","ear_r":"pose12","tip":"pose13","tongue":"pose14","nose":"pose15",
	"shoulder":"pose1","elbow":"pose11","hand":"pose12","scarf":"pose13","crest":"pose13","load":"pose14",
	"knee":"pose1","foot":"pose2","toe":"pose3","leg_l":"pose2","leg_r":"pose3"}
# Joints with the same name on several limbs get the side of their node.
const SIDE={"BeinL":"_l","BeinR":"_r","Werkzeug":"_r"}

enum { JAW, SMILE, BROW, FROWN, LID, UNDER, PUPIL, EAR, TONGUE }
# Jaw open, corners up, brows up, brows angry, upper lids shut, lower lids up, pupils wide, ears up, tongue out.
const SMUG:PackedFloat32Array=[.1,.45,.1,.1,.16,.2,0.,.15,.1]
const SNEAK:PackedFloat32Array=[.22,.6,.25,.25,-.06,.1,0.,-.2,.7]
const GLOAT:PackedFloat32Array=[.4,1.15,-.1,.75,.12,.5,-.25,.35,.5]
const RAGE:PackedFloat32Array=[.85,-.3,-.5,1.1,.06,.5,-.45,-.75,.1]
const PAIN:PackedFloat32Array=[.95,-.8,.5,-1.1,.95,.95,-.4,-1.,1.]
const WORRY:PackedFloat32Array=[.45,-1.,.9,-1.1,-.25,0.,-.4,-.85,.8]
const PANIC:PackedFloat32Array=[1.25,-.5,1.1,-.8,-.65,-.4,-.6,.6,1.2]
const FEAST:PackedFloat32Array=[.55,1.2,.8,-.35,.12,.85,.2,.8,1.]
const SPELL:PackedFloat32Array=[.7,.2,.9,-.2,-.35,0.,.25,.7,0.]
const STUCK:PackedFloat32Array=[.3,-.7,-.4,.4,.22,.75,-.25,-.5,.4]

const EARS=0
const TAIL=1
const TONGUES=2
const SPRINGS=[Vector2(230.,9.),Vector2(95.,5.5),Vector2(150.,7.)]

# Joint -> node in charge, its name in the shader, last pose, node in the model.
var slots={}
var pivots={}
# Slant of the open upper lids. Closed ones are level.
var slant={"lid_l":0.,"lid_r":0.}
# Cheeks full of steam.
var puffed=0.
var face:PackedFloat32Array=SMUG.duplicate()
var sag:PackedVector3Array=[Vector3.ZERO,Vector3.ZERO,Vector3.ZERO]
var sway:PackedVector3Array=[Vector3.ZERO,Vector3.ZERO,Vector3.ZERO]
var clock:float
var ache=0.
var glance=Vector2.ZERO
var target=Vector2.ZERO
var pause=0.
var watched
# How far the head should turn towards a player who comes close.
var attention=0.
var chuckle=0.
var far=false
var skipped=0.

func setup(model:Node3D,seed:float):
	clock=seed*3.
	for part in model.find_children("*","MeshInstance3D",true,false):
		if not part.has_meta("extras"): continue
		var extras=part.get_meta("extras")
		var joints=extras.joints
		slant.merge(extras.get("lids",{}),true)
		for joint in joints:
			var id=joint+(SIDE.get(String(part.name),"_l") if joint in ["elbow","hand","shoulder","knee","foot","toe"] else "")
			slots[id]=[part,StringName(POSE[joint]),Vector4.ZERO,part]
			pivots[id]=Vector3(joints[joint][0],joints[joint][1],joints[joint][2])

func _pose(joint:String,x:float,y:float,z:float,grow:=0.):
	var slot=slots.get(joint)
	if not slot: return
	var pose=Vector4(x,y,z,grow)
	if (pose-slot[2]).length_squared()<.00002: return
	slot[2]=pose
	RenderingServer.instance_geometry_set_shader_parameter(slot[0].get_instance(),slot[1],pose)

# A flying puppet is built from copies. They take over the face with its last expression.
func hand_over(from:Node,to:Node):
	for slot in slots.values():
		var copy=to if slot[3]==from else (to.get_node_or_null(from.get_path_to(slot[3])) if from.is_ancestor_of(slot[3]) else null)
		if not copy: continue
		slot[0]=copy
		RenderingServer.instance_geometry_set_shader_parameter(copy.get_instance(),slot[1],slot[2])

func take_back():
	for slot in slots.values():
		slot[0]=slot[3]
		RenderingServer.instance_geometry_set_shader_parameter(slot[0].get_instance(),slot[1],slot[2])
	ache=.7

# Bend one leg and return how far below its hip the sole reaches.
func stride(leg:MeshInstance3D,side:String,angle:float,lift:float) -> float:
	var swing=maxf(0.,lift)
	var knee=1.05*swing+.06*absf(lift)
	var foot=-.55*knee
	var toe=-.9*maxf(0.,angle)*(1.-swing)
	_pose("knee"+side,knee,0.,0.)
	_pose("foot"+side,foot,0.,0.)
	_pose("toe"+side,toe,0.,0.)
	var box=leg.get_aabb()
	var ball:Vector3=pivots["toe"+side]
	var low=INF
	for z in [box.position.z,ball.z,box.end.z]:
		var p=Vector3(0,box.position.y,z)
		if z>ball.z: p=ball+(p-ball).rotated(Vector3.RIGHT,toe)
		p=pivots["foot"+side]+(p-pivots["foot"+side]).rotated(Vector3.RIGHT,foot)
		p=pivots["knee"+side]+(p-pivots["knee"+side]).rotated(Vector3.RIGHT,knee)
		low=minf(low,p.rotated(Vector3.RIGHT,angle).y)
	return -low

func play(thief,e,dt:float,at_bowl:bool,strike:float,step:float,turn:float):
	clock+=dt
	pause-=dt
	if pause<0.: _look_around(thief,e)
	# Nobody can read a face from across the valley.
	if far:
		skipped+=dt
		if skipped<.1: return
		dt=skipped
		skipped=0.
	ache=maxf(ache-dt,.5*thief.recoil)
	var working=e.anger>0. and thief.walk<.2
	var feeling=SNEAK if thief.walk>.3 else SMUG
	var haste=5.
	if ache>.05:
		feeling=PAIN
		haste=26.
	elif e.coating.has(9):
		feeling=PANIC
		haste=16.
	elif at_bowl: feeling=FEAST
	elif thief.cast>.1 and e.kind in [thief.HEALER,thief.KING,thief.BALLOON]: feeling=SPELL if e.kind==thief.HEALER else RAGE
	elif working or e.rush>0. or thief.temper>0.:
		feeling=RAGE
		haste=9.
	elif e.slow>0.: feeling=STUCK
	elif e.hp<.4*e.full: feeling=WORRY
	elif watched: feeling=GLOAT
	_feel(feeling,1.-exp(-haste*dt))
	chuckle=maxf(0.,chuckle-dt)
	var jaw=face[JAW]
	if at_bowl: jaw+=.55*sin(clock*13.)*(1.-maxf(0.,strike))
	elif chuckle>0.: jaw+=.45*absf(sin(clock*15.))*minf(1.,chuckle*4.)
	elif feeling==WORRY: jaw+=.22*sin(clock*10.)
	elif feeling==RAGE: jaw+=.35*strike+.05*sin(clock*41.)
	var forward=thief.walk
	var hop=(2.*absf(step)-1.)*forward
	var roll=clampf(-turn*2.2,-.7,.7)+.3*step
	_dangle(Vector3(roll,hop,forward)-Vector3(0.,1.6*thief.recoil,.9*strike),dt)
	_show(jaw,forward,.25*sin(clock*2.3)*(1.-forward))

	# The free arm swings against the legs, the one with the tool follows through.
	var free=.75*step-.3*maxf(0.,strike)
	var bend=.35+.3*forward-.35*step*forward
	match feeling:
		FEAST:
			free=-1.35+.35*sin(clock*9.)
			bend=.8+.4*sin(clock*9.+1.)
		PAIN:
			free=-.9
			bend=1.1
		PANIC:
			free=-1.7+.5*sin(clock*23.)
			bend=.5
		GLOAT: bend+=.25+.18*sin(clock*11.)*(1.-forward)
	arms(free,bend,.35*sin(clock*3.1)+.3*step,-.55*strike,.45*strike-.15*step)

func arms(free:float,bend:float,wave:float,whip:float,snap:float):
	_pose("shoulder_l",free,0.,-.12*absf(free))
	_pose("elbow_l",-bend+.35,0.,0.)
	_pose("hand_l",wave,0.,.4*wave)
	_pose("elbow_r",whip,0.,0.)
	_pose("hand_r",snap,0.,0.)

# The glider's legs dangle from his harness.
func kick(left:float,right:float):
	_pose("leg_l",left,0.,0.)
	_pose("leg_r",right,0.,0.)

# Tossed through the air: everything flaps and the eyes nearly fall out.
func panic(dt:float):
	clock+=dt
	_feel(PANIC,1.-exp(-14.*dt))
	glance=Vector2(.3*sin(clock*13.),.25*cos(clock*11.))
	_dangle(Vector3(.8*sin(clock*9.),1.1*sin(clock*13.),.6),dt)
	_show(face[JAW]+.12*sin(clock*31.),1.,0.)
	arms(-1.6+.9*sin(clock*21.),.6+.5*sin(clock*17.),.7*sin(clock*25.),.4*sin(clock*18.),.4*sin(clock*22.))
	for side in ["_l","_r"]:
		var kick=.6+.6*sin(clock*19.+(PI if side=="_l" else 0.))
		_pose("knee"+side,kick,0.,0.)
		_pose("foot"+side,.4-kick*.6,0.,0.)

func _feel(feeling:PackedFloat32Array,share:float):
	for i in face.size(): face[i]=lerpf(face[i],feeling[i],share)

func _dangle(pull:Vector3,dt:float):
	dt=minf(dt,.034)
	for i in 3:
		sway[i]+=((pull-sag[i])*SPRINGS[i].x-sway[i]*SPRINGS[i].y)*dt
		sag[i]+=sway[i]*dt

func _show(jaw:float,speed:float,idle:float):
	var smile=face[SMILE]
	_pose("jaw",.33*maxf(-.15,jaw),0.,.03*sin(clock*7.)*jaw)
	_pose("mouth_l",-.33*smile,-.18*smile,0.,puffed)
	_pose("mouth_r",-.33*smile,.18*smile,0.,puffed)
	# One brow likes to question the other.
	var doubt=.35*smoothstep(.5,.8,sin(clock*.7))
	_pose("brow_l",-.2*(face[BROW]+doubt),0.,-.45*face[FROWN])
	_pose("brow_r",-.2*(face[BROW]-.4*doubt),0.,.45*face[FROWN])
	var blink=maxf(0.,1.-absf(fposmod(clock,3.1+sin(clock*.13))-.1)*11.)
	var shut=lerpf(face[LID],1.,blink)
	var open=1.-.95*clampf(shut,0.,1.)
	var cross=face[FROWN]*(.2 if face[FROWN]>0. else .6)
	_pose("lid_l",1.12*shut,0.,clampf(slant.lid_l-cross,-.6,.5)*open-slant.lid_l)
	_pose("lid_r",1.12*shut,0.,clampf(slant.lid_r+cross,-.5,.6)*open-slant.lid_r)
	_pose("under",-.55*maxf(face[UNDER],.6*blink),0.,0.)
	_pose("gaze",glance.y,glance.x,0.)
	_pose("pupil",0.,0.,0.,lerpf(face[PUPIL],-.98,smoothstep(.3,.55,shut)))
	var ear=sag[EARS]
	var up=.55*face[EAR]-.42*ear.y+idle*.3
	var back=.3*speed+.45*ear.z-.35*face[EAR]
	var twitch=.5*maxf(0.,1.-absf(fposmod(clock*1.7,5.3)-.4)*4.)*sin(clock*38.)
	_pose("ear_l",.12*ear.y,-back,-up+.3*ear.x+twitch)
	_pose("ear_r",.12*ear.y,back,up+.3*ear.x)
	var tail=sag[TAIL]
	_pose("tip",.32*speed-.5*tail.y+.25*idle,.55*tail.x,.12*tail.x)
	_pose("crest",-.25*speed+.42*tail.y-.25*idle,0.,-.55*tail.x)
	_pose("scarf",.38*speed-.42*tail.y,.6*tail.x+.12*sin(clock*5.)*speed,0.)
	_pose("load",.09*tail.y+.05*tail.z,0.,-.13*tail.x)
	var tongue=sag[TONGUES]
	_pose("tongue",-.3*speed-.5*tongue.y-.75*maxf(0.,jaw),.7*tongue.x+.35*sin(clock*6.)*face[TONGUE],0.,.4*face[TONGUE]-.28)
	_pose("nose",.09*sin(clock*17.)*maxf(0.,sin(clock*1.9))-.26*tongue.y,.25*tongue.x,.1*tongue.x)

# Eyes jump. They stay on a player who comes close, everything else gets a short glance.
func _look_around(thief,e):
	pause=randf_range(.35,1.3)
	watched=null
	var arena=thief.get_parent()
	var camera=thief.get_viewport().get_camera_3d()
	far=camera!=null and camera.global_position.distance_squared_to(thief.global_position)>1600.
	var near=12.
	for id in arena.roster:
		var p=arena.roster[id]
		var way:Vector3=p.at-e.at
		if p.down<=0. and way.length()<near:
			near=way.length()
			watched=p
	target=Vector2(randf_range(-.5,.5),randf_range(-.18,.22))
	attention=0.
	if watched:
		var way=(watched.at-e.at).rotated(Vector3.UP,-thief.rotation.y)
		var yaw=atan2(way.x,way.z)
		if absf(yaw)<1.5:
			pause=.15
			attention=clampf(yaw,-.8,.8)
			target=Vector2(clampf(yaw-attention*.7,-.5,.5),clampf(-way.y/maxf(near,1.),-.3,.3))
		else: watched=null
	elif randf()<.14 and e.hp>.4*e.full: chuckle=randf_range(.6,1.3)
	glance=target
