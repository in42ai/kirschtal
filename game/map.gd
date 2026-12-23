extends RefCounted
## Where everything lies in the valley. Terrain, water, roads, routes, buildings and animals
## all read it from here. Metres, x points east, z south, and the bowl stands at (0, 0).

# A lane runs from the bowl outwards to the rim: x, z, height of its bed, half width of the
# open corridor and run of the slope beside it.
const LANES=[
	# The gorge
	[[0,-3,0,12,10],[2,-30,0,14,8],[0,-46,.4,18,6],[-6,-68,1.7,9,3.5],[0,-84,3.6,13,5],[8,-100,5.6,12,6],[13,-114,7.4,12,6]],
	# The farm road
	[[-3,2,0,12,12],[-24,13,0,12,12],[-42,24,.2,14,12],[-61,36,.7,18,12],[-78,45,1.9,11,12],[-100,53,3.8,10,12],[-114,57,5,10,12]],
	# The cherry gardens
	[[4,2,0,12,12],[23,11,0,12,12],[40,21,.1,14,12],[54,31,-.2,9,8],[65,42,.8,8,8],[82,40,2.2,8,8],[93,50,3.3,8,8],
		[84,63,4.2,8,8],[65,62,5,8,8],[58,75,5.9,8,8],[73,86,6.9,8,8],[100,88,8.4,9,9],[114,88,9.6,9,9]],
]
# Thieves enter the valley here.
const ENTRY=[Vector2(8,-100),Vector2(-100,53),Vector2(100,88)]
const LANE_WIDTH=3.2
# The paving ends here, beyond it the lanes are cart tracks.
const SQUARE=25.
const TOWN=42.
const STREET=4.

const RING=[[0,-49.5],[31,-40],[49.5,-11],[44,21.5],[28,38],[4,45.5],[-24,42],[-44.5,25.5],[-50.5,0],[-38,-32.5],[0,-49.5]]
const TRAIL=[[-46,-20],[-46,-36],[-36,-56],[-19,-68],[7,-68],[26,-61],[43,-50],[50,-44]]
const PATH_WIDTH=1.1

# The bridge spans the gorge from west to east. Its deck is level with the ridge.
const BRIDGE=Vector3(-6,9,-68)
const RIDGE=[[-34,-58,9],[-19,-68,9],[7,-68,9],[24,-62,9],[48,-48,11]]

# x, z and radii of the lake, then the brook that feeds it from the spring at the eastern rim.
const LAKE=[0,73,30,16]
const BROOK=[[26,63],[38,51],[50,38],[58,27],[69,20],[84,18],[99,17],[114,15]]
const SPRING=Vector2(112,15)
const FORD=Vector2(55,31.5)

const LOOKOUT=Vector2(52,-46)
const MILL=Vector2(84,11)

# The village rings the square, with a gap for each lane: kind, degrees (0 east, 90 south) and
# distance to the bowl. All fronts face it.
const VILLAGE=[["hausblau",176,34.5],["haus",198,34.5],["glockenturm",219,34.5],["backstube",241,34.5],
	["hausrosa",295,34.5],["haus",317,34.5],["scheune",339,34.5],["hausblau",2,34.5],
	["haus",54,34.5],["hausrosa",77,34.5],["haus",100,34.5],["hausblau",123,34.5],
	["markt",330,20.5],["markt",208,20.5],["markt",88,20.5]]
# Farms along the lanes: kind, x, z, yaw.
const FARMS=[["scheune",-66.6,19.2,.14],["haus",-64.7,57,3.11],["haus",77,52,.5]]
const GARDENS=[187,209,231,306,328,350,65,88,111]
const ORCHARD=Rect2(48,34,56,66)
const LAMPS=[Vector2(6.4,-25.7),Vector2(-6.4,-25.7),Vector2(-25.7,6.4),Vector2(-20,17.4),Vector2(26.3,3.2),Vector2(19.7,17.7),
	Vector2(20.3,-17),Vector2(-20.9,-16.3),Vector2(-5,26),Vector2(8,-52),Vector2(-54,24),Vector2(47,16),Vector2(77,7)]
# x, z, radius, height and run of the slope around it.
const CLEARINGS=[[0,0,47,0,11],[0,-50,16,.4,6],[-64,38,21,.8,12],[46,24,12,.1,9]]

# Every column of the rows runs smoothly through its points, resampled at even distances.
static func curve(rows:Array,step:=.5)->Array:
	var fine=[]
	for i in rows.size()-1:
		var a=rows[maxi(i-1,0)]
		var b=rows[i]
		var c=rows[i+1]
		var d=rows[mini(i+2,rows.size()-1)]
		for j in 24:
			var row=[]
			for k in b.size():
				var value=cubic_interpolate(b[k],c[k],a[k],d[k],j/24.)
				# Heights and widths never swing beyond the points, or the lawn would sag.
				row.append(value if k<2 else clampf(value,minf(b[k],c[k]),maxf(b[k],c[k])))
			fine.append(row)
	fine.append(rows[-1])
	var even=[fine[0]]
	var ahead=step
	for i in range(1,fine.size()):
		var a=fine[i-1]
		var b=fine[i]
		var length=Vector2(a[0],a[1]).distance_to(Vector2(b[0],b[1]))
		while ahead<=length:
			var row=[]
			for k in b.size(): row.append(lerpf(a[k],b[k],ahead/length))
			even.append(row)
			ahead+=step
		ahead-=length
	# Close the last gap without leaving a sliver of a segment.
	if ahead>step*.5 and ahead<step: even.pop_back()
	even.append(fine[-1])
	return even

static func line(rows:Array,step:=.5)->PackedVector2Array:
	var points=PackedVector2Array()
	for row in curve(rows,step): points.append(Vector2(row[0],row[1]))
	return points

static func _flat(rows:Array)->PackedFloat64Array:
	var numbers=PackedFloat64Array()
	for row in rows: numbers.append_array(PackedFloat64Array(row))
	return numbers

static var ROADS=LANES.map(func(rows): return line(rows))
# What the native terrain generator needs, five numbers for each point of a lane, three for the ridge.
static var SOIL={
	"lanes":LANES.map(func(rows): return _flat(curve(rows))),
	"ridge":_flat(curve(RIDGE)),
	"brook":line(BROOK,1.),
	"clearings":_flat(CLEARINGS),
	"lake":Vector4(LAKE[0],LAKE[1],LAKE[2],LAKE[3]),
	"bridge":BRIDGE,"reach":preload("res://bridge.gd").REACH,"spring":SPRING,"ford":FORD,"lookout":LOOKOUT,"mill":MILL,
}
