extends RefCounted
## Meshes of the meadow. UV.x runs from root to tip, UV.y says how much of the soil's
## green a point takes. Vertex colour is the paint of a blossom or the shade of a leaf,
## its alpha the phase of a single blade.

enum {TUFT,DAISY,POPPY,CORNFLOWER,LUPIN,CLOVER,BUTTERCUP,FERN}
const COUNT=8
const LEAF=Color(1.,1.,1.)
const SAP=Color(.72,.86,.8)

var points=PackedVector3Array()
var paint=PackedColorArray()
var coords=PackedVector2Array()
var indices=PackedInt32Array()
var phase=0.
var tall=1.

static func meshes(material:Material)->Array:
	var result=[]
	for kind in COUNT:
		var plant=new()
		plant.tall=[.34,.42,.5,.46,.66,.2,.36,.4][kind]
		plant.call(["_tuft","_daisy","_poppy","_cornflower","_lupin","_clover","_buttercup","_fern"][kind])
		var arrays=[]
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX]=plant.points
		arrays[Mesh.ARRAY_COLOR]=plant.paint
		arrays[Mesh.ARRAY_TEX_UV]=plant.coords
		arrays[Mesh.ARRAY_INDEX]=plant.indices
		var mesh=ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
		mesh.surface_set_material(0,material)
		result.append(mesh)
	return result

func _add(shape:Array,tones:Array,faces:Array,green:float):
	var n=points.size()
	for i in shape.size():
		points.append(shape[i])
		paint.append(Color(tones[i],phase))
		coords.append(Vector2(clampf(shape[i].y/tall,0.,1.),green))
	for i in faces: indices.append(n+i)

func _blade(root:Vector3,tip:Vector3,width:float,arch:float,tone=LEAF):
	var side=(tip-root).cross(Vector3.UP)
	side=(side if side.length()>.001 else Vector3.RIGHT).normalized()*width*.5
	var low=root.lerp(tip,.36)+Vector3.UP*arch*.8
	var high=root.lerp(tip,.74)+Vector3.UP*arch
	_add([root-side*.75,root+side*.75,low-side,low+side,high-side*.72,high+side*.72,tip],
		[tone*.8,tone*.8,tone,tone,tone*1.08,tone*1.08,tone*1.16],
		[0,1,2,2,1,3,2,3,4,4,3,5,4,5,6],1.)

func _stem(root:Vector3,tip:Vector3,width=.013):
	for side in [Vector3.RIGHT,Vector3.BACK]:
		_add([root-side*width,root+side*width,tip-side*width*.6,tip+side*width*.6],
			[SAP*.8,SAP*.8,SAP,SAP],[0,1,2,2,1,3],1.)

func _heart(at:Vector3,up:Vector3,radius:float,height:float,tone:Color):
	var basis=Basis(Quaternion(Vector3.UP,up))
	var rim=[at+up*height]
	var tones=[tone.lightened(.25)]
	var faces=[]
	for i in 6:
		rim.append(at+basis*Vector3(cos(i*TAU/6.),0,sin(i*TAU/6.))*radius)
		tones.append(tone.darkened(.12*(i%3)))
		faces.append_array([0,1+(i+1)%6,1+i])
	_add(rim,tones,faces,0.)

## Petals around an axis: length, half width, lift at the middle and at the tip.
func _bloom(at:Vector3,up:Vector3,count:int,length:float,width:float,middle:float,rise:float,inner:Color,outer:Color,notch=0.):
	var basis=Basis(Quaternion(Vector3.UP,up))
	for i in count:
		var a=i*TAU/count
		var d=Vector3(cos(a),0,sin(a))
		var side=Vector3(-d.z,0,d.x)*width
		var wave=.012*sin(i*2.7)
		var tone=outer.darkened(.10*(i%3))
		_add([at+basis*(d*length*.08),at+basis*(d*length*.62-side+Vector3.UP*middle),
			at+basis*(d*length*.62+side+Vector3.UP*middle),
			at+basis*(d*length-side*.55+Vector3.UP*(rise+wave)),at+basis*(d*length+side*.55+Vector3.UP*(rise+wave)),
			at+basis*(d*length*(1.06-notch)+Vector3.UP*rise)],
			[inner,tone,tone,tone.lightened(.12),tone.lightened(.12),tone.lightened(.06)],
			[0,1,2,1,3,5,1,5,2,2,5,4],0.)

func _tuft():
	for i in 15:
		phase=fmod(i*.618,1.)
		var a=i*2.4
		var d=Vector3(cos(a),0,sin(a))
		var root=d*(.022*i)*.72
		# Many short soft blades leaning outwards, a few long ones in the middle.
		var height=(.33-.011*i)*(1.+.16*sin(i*4.1))
		_blade(root,root+d*(.07+.014*i)+Vector3.UP*height,.034+.004*(i%3),.035,LEAF*(.93+.045*(i%4)))

func _daisy():
	for i in 5: _blade(Vector3.ZERO,Vector3(cos(i*2.4),.35,sin(i*2.4))*.15,.045,.03)
	for i in 2:
		phase=.4*i
		var at=[Vector3(.05,.40,.02),Vector3(-.11,.29,-.06)][i]
		var up=[Vector3(.12,1,.30),Vector3(-.35,1,-.12)][i].normalized()
		_stem(Vector3(at.x*.3,0,at.z*.3),at)
		_bloom(at,up,11,.105-.016*i,.0195,.012,-.004,Color(.75,.70,.58),Color(.93,.91,.84))
		_heart(at+up*.004,up,.036,.026,Color(.98,.50,.02))

func _poppy():
	for i in 4: _blade(Vector3.ZERO,Vector3(cos(i*2.4+1.),.7,sin(i*2.4+1.))*.16,.04,.03,SAP)
	var at=Vector3(.05,.47,0)
	var up=Vector3(.1,1,.22).normalized()
	_stem(Vector3.ZERO,at)
	_bloom(at,up,4,.125,.105,.045,.082,Color(.05,.006,.02),Color(.86,.055,.03))
	_heart(at+up*.014,up,.028,.03,Color(.03,.012,.035))
	phase=.5
	_stem(Vector3(-.02,0,.02),Vector3(-.13,.33,.06),.01)
	_heart(Vector3(-.145,.285,.065),Vector3(-.3,1,.1).normalized(),.024,.055,Color(.16,.27,.07))

func _cornflower():
	for i in 4: _blade(Vector3.ZERO,Vector3(cos(i*2.4),1.1,sin(i*2.4))*.16,.022,.02,SAP)
	for i in 2:
		phase=.6*i
		var at=[Vector3(.04,.44,.03),Vector3(-.09,.34,.07)][i]
		var up=[Vector3(.1,1,.2),Vector3(-.3,1,.2)][i].normalized()
		_stem(Vector3(at.x*.2,0,at.z*.2),at)
		_heart(at-up*.05,up,.026,.05,Color(.13,.2,.08))
		_bloom(at,up,8,.10,.034,.03,.052,Color(.14,.10,.52),Color(.22,.30,.93),.26)
		_bloom(at+up*.012,up,5,.045,.016,.02,.045,Color(.30,.05,.42),Color(.46,.14,.62))

func _lupin():
	for j in 2:
		var hub=[Vector3(.13,.17,.05),Vector3(-.10,.21,-.09)][j]
		_stem(Vector3.ZERO,hub,.008)
		for i in 7:
			var a=i*TAU/7.
			_blade(hub,hub+Vector3(cos(a)*.12,.012,sin(a)*.12),.036,.014)
	_stem(Vector3.ZERO,Vector3(.02,.62,.01),.014)
	for ring in 9:
		phase=ring*.07
		var t=ring/8.
		var at=Vector3(.006+.014*t,.27+.365*t,.01*t)
		var tone=Color(.27,.085,.66).lerp(Color(.80,.40,.88),t*t)
		var r=.068*(1.-t*.74)
		for i in 5:
			var a=i*TAU/5.+ring*.63
			var d=Vector3(cos(a),0,sin(a))
			var side=Vector3(-d.z,0,d.x)*r*.62
			_add([at,at+d*r*.8-side+Vector3.UP*.012,at+d*r*.8+side+Vector3.UP*.012,at+d*r*1.12+Vector3.UP*.052,at+d*r*.95-Vector3.UP*.022],
				[tone*.55,tone,tone,tone.lightened(.42),tone*.8],[0,1,3,0,3,2,1,4,2,1,2,3],0.)

func _clover():
	for j in 5:
		phase=j*.2
		var a=j*2.4
		var at=Vector3(cos(a),0,sin(a))*(.05+.035*j)+Vector3.UP*(.07+.012*(j%3))
		_stem(at*Vector3(.6,0,.6),at,.006)
		for i in 3:
			var d=Vector3(cos(a+i*TAU/3.),.18,sin(a+i*TAU/3.))
			_blade(at,at+d*.062,.062,.006,Color(.80,1.,.84))
	for j in 3:
		phase=j*.3
		var a=j*2.1+.5
		var at=Vector3(cos(a)*.09,.14+.03*j,sin(a)*.09)
		_stem(at*Vector3(.5,0,.5),at,.008)
		_bloom(at,Vector3.UP,7,.05,.021,.004,.022,Color(.70,.34,.46),Color(.80,.16,.38))
		_bloom(at+Vector3.UP*.012,Vector3.UP,6,.034,.018,.026,.052,Color(.80,.30,.48),Color(.92,.34,.56))

func _buttercup():
	for i in 5: _blade(Vector3.ZERO,Vector3(cos(i*2.4),.6,sin(i*2.4))*.14,.04,.025)
	for i in 4:
		phase=i*.23
		var a=i*2.4
		var at=Vector3(cos(a)*(.05+.03*i),.35-.045*i,sin(a)*(.05+.03*i))
		var up=(Vector3.UP+Vector3(cos(a),0,sin(a))*.35).normalized()
		_stem(at*Vector3(.2,0,.2),at,.008)
		_bloom(at,up,5,.05,.027,.018,.032,Color(.80,.36,.01),Color(1.,.70,.015))

func _fern():
	for i in 8:
		phase=fmod(i*.618,1.)
		var a=i*TAU/8.+.3*sin(i*5.)
		var d=Vector3(cos(a),0,sin(a))
		var side=Vector3(-d.z,0,d.x)
		var reach=.40+.07*sin(i*3.1)
		var last=Vector3.ZERO
		for k in 10:
			var t=(k+1)/10.
			var at=d*reach*t+Vector3.UP*(.40*sin(t*2.35)*(1.-.12*(i%3)))
			var w=.095*sin(minf(1.,t*1.25)*2.55)+.012
			var tone=Color(.66,.92,.74)*(.72+.42*t)
			_add([last,at,last.lerp(at,.6)+side*w-Vector3.UP*w*.22+d*.035,last.lerp(at,.6)-side*w-Vector3.UP*w*.22+d*.035],
				[tone*.8,tone,tone*1.12,tone*1.12],[0,1,2,1,0,3],1.)
			last=at
