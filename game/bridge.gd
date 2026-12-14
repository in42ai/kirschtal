extends RefCounted
## Each slice carries one radial arch stone, its masonry and the cobbles above.
## Keeping the seams on the same rays leaves a clean intrados when stones fall.

const STONE=[Color("b89b7b"),Color("c4aa8c"),Color("dbc29d"),Color("ad9278"),Color("c9ae8c")]
const MORTAR=Color("89725e")
const COPING=Color("e1cba9")

class Stone:
	var vertices=PackedVector3Array()
	var colors=PackedColorArray()
	var normals=PackedVector3Array()
	var indices=PackedInt32Array()

	func face(points,color):
		var start=vertices.size()
		var normal=(points[2]-points[0]).cross(points[1]-points[0]).normalized()
		var paint=color.srgb_to_linear()
		for p in points:
			vertices.append(p)
			colors.append(paint)
			normals.append(normal)
		for j in range(2,points.size()):
			indices.append_array([start,start+j-1,start+j])

	# Clockwise profile seen from the festival lawn. Both sides face a road.
	func prism(profile,z,depth,color,bevel=0.):
		var center=Vector2.ZERO
		for point in profile: center+=point
		center/=profile.size()
		var previous=[]
		var rings=[-depth,depth] if bevel==0 else [-depth,-depth+bevel,depth-bevel,depth]
		for offset in rings:
			var ring=[]
			for point in profile:
				var p=point.move_toward(center,bevel) if absf(offset)==depth else point
				ring.append(Vector3(p.x,p.y,z+offset))
			if previous.is_empty():
				var back=ring.duplicate()
				back.reverse()
				face(back,color)
			else:
				for i in ring.size():
					face([ring[i-1],previous[i-1],previous[i],ring[i]],color)
			previous=ring
		face(previous,color)

	func block(x,y,z,w,h,d,color,bevel=.0):
		var profile=[Vector2(x-w*.5,y),Vector2(x-w*.5,y+h),Vector2(x+w*.5,y+h),Vector2(x+w*.5,y)]
		prism(profile,z,d*.5,color,bevel)

	func attach(root,key,material):
		var bounds=AABB(vertices[0],Vector3.ZERO)
		for point in vertices: bounds=bounds.expand(point)
		var center=bounds.get_center()
		for i in vertices.size(): vertices[i]-=center
		var arrays=[]
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX]=vertices
		arrays[Mesh.ARRAY_COLOR]=colors
		arrays[Mesh.ARRAY_NORMAL]=normals
		arrays[Mesh.ARRAY_INDEX]=indices
		var node=MeshInstance3D.new()
		node.name=key
		node.mesh=ArrayMesh.new()
		node.mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
		node.mesh.surface_set_material(0,material)
		node.position=center
		root.add_child(node)

static func _arch(x,radius):
	# A wider centre wedge makes the keystone easy to pick from either road.
	if absf(x)==.5: x*=1.33
	return Vector2(x,sqrt(7.5*7.5-x*x))*(radius/7.5)-Vector2(0,6.93)

static func _badge(stone):
	# A bronze festival badge cast into the keystone, with a pair of cherries.
	for item in [[0,.096,.337,2.185,"9a5c38"],[0,.096,.292,2.205,"e1ae53"],
			[-.103,.018,.102,2.238,"a42a3a"],[.104,.018,.102,2.238,"c23b3a"]]:
		var ring=[]
		for i in 12:
			ring.append(Vector2(item[0],item[1])+Vector2.UP.rotated(-i*TAU/12)*item[2])
		stone.prism(ring,0,item[3],Color(item[4]),.017)
	stone.prism([Vector2(-.121,.083),Vector2(0,.296),Vector2(.115,.083)],0,2.226,Color("4a6539"))

static func _courses(stone,left,right,j):
	# Clip horizontal courses against the sloping top edge of each wedge.
	var top=.75
	var i=j+8
	while top>minf(left.y,right.y):
		var bottom=top-.47
		var row=[]
		if left.y<top:
			row.append(Vector2(left.x,maxf(bottom,left.y)))
			row.append(Vector2(left.x,top))
		if top<=maxf(left.y,right.y):
			row.append(left.lerp(right,inverse_lerp(left.y,right.y,top)))
		if right.y<top:
			row.append(Vector2(right.x,top))
			row.append(Vector2(right.x,maxf(bottom,right.y)))
		if bottom>minf(left.y,right.y) and bottom<maxf(left.y,right.y):
			row.append(left.lerp(right,inverse_lerp(left.y,right.y,bottom)))
		stone.prism(row,0,2.042,STONE[i%5],.034)
		top=bottom
		i+=2

static func _span(stone,j):
	var x0=j-.5
	var x1=j+.5
	var left=Vector2(x0,-2.16 if absf(x0)==6.5 else -.11)
	var right=Vector2(x1,-2.16 if absf(x1)==6.5 else -.11)
	if absi(j)<=6:
		left=_arch(x0,7.5)
		right=_arch(x1,7.5)
		var radius=6.48 if j==0 else 6.7
		var ring=[_arch(x0,radius),left,right,_arch(x1,radius)]
		var step=(2.153 if j==0 else 2.114)/3
		for i in 6:
			var color=COPING if j==0 else STONE[(j+8+mini(i,5-i)*2)%5].lightened(.13)
			stone.prism(ring,(i-2.5)*step,step*.5,color,.046)
		if j==0: _badge(stone)
	elif absi(j)==8:
		left.y=.56
		right.y=.56
	_courses(stone,left,right,j)

static func build(arena,root):
	var paint=arena.material(Color.WHITE)
	paint.vertex_color_use_as_albedo=true
	for j in range(-8,9):
		var stone=Stone.new()
		_span(stone,j)
		stone.block(j,.734,0,1.,.165,4.29,COPING,.03)
		stone.block(j,.89,0,1.,.085,4.22,MORTAR)
		for k in 7:
			var seam=.123 if k%2==0 else -.123
			for side in [-1,1]:
				var color=STONE[(j*j+4*k+side+2)%5].lightened(.07 if k in [0,6] else .22)
				stone.block(j+side*.25+seam*.5,.96,(k-3)*.6,.48-side*seam,.04,.58,color,.012)
		stone.attach(root,"K_%d"%(j+8),paint)
		for side in [-1,1]:
			var rail=Stone.new()
			var post=j%3==0 or absi(j)==8
			var h=.465 if post else .295
			rail.block(j,.98,side*2.,.98,h,.314,STONE[(j+8)%5],.031)
			rail.block(j,.976+h,side*2.,.994,.119,.426,COPING,.027)
			rail.attach(root,"R_%d_%d"%[j+8,side],paint)
