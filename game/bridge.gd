extends RefCounted
## Colliders of the stone bridge. The masonry itself is art/landmarks.py. K_0 to K_24 each
## carry one metre of deck, R_<slice>_<side> the parapet on it. Moss, lanterns and flower
## boxes must not catch cherries, so the shapes follow the plain stones only.
## Keeping the seams on the same rays leaves a clean intrados when stones fall.

# The deck ends at the bank landings, this far from the middle.
const REACH=13
# The back of the arch: its radius and the depth of its centre below the deck's origin.
const RISE=19.4
const SUNK=18.83

static func _arch(x,radius):
	# A wider centre wedge makes the keystone easy to pick from either road.
	if absf(x)==.5: x*=1.33
	return Vector2(x,sqrt(RISE*RISE-x*x))*(radius/RISE)-Vector2(0,SUNK)

static func _outline(key):
	var j=int(key.split("_")[1])-REACH+1
	var points=PackedVector3Array()
	if key[0]=="R":
		var z=int(key.split("_")[2])*2.
		var top=1.56 if j%3==0 else 1.39
		for x in [j-.497,j+.497]:
			for y in [.98,top]:
				for side in [-.213,.213]: points.append(Vector3(x,y,z+side))
		return points
	var foot=[]
	for x in [j-.5,j+.5]:
		if absi(j)<REACH-1:
			for depth in [1.02 if j==0 else .8,0.]:
				var p=_arch(x,RISE-depth)
				foot.append(Vector3(p.x,p.y,2.153 if j==0 else 2.114))
		else: foot.append(Vector3(x,-2.2 if absf(x)<REACH-1 else -.4,2.042))
		# Coping and setts.
		foot.append(Vector3(x,.75,2.145))
		foot.append(Vector3(x,.899,2.145))
		foot.append(Vector3(x,1.,2.09))
	if j==0: foot.append(Vector3(0,.1,2.238))
	for p in foot: points.append_array([p,p*Vector3(1,1,-1)])
	return points

static func bounds(key):
	var points=_outline(key)
	var result=AABB(points[0],Vector3.ZERO)
	for p in points: result=result.expand(p)
	return result

static func stone(key):
	var shape=ConvexPolygonShape3D.new()
	shape.points=_outline(key)
	return shape
