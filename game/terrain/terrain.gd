extends Node3D
## Native terrain uses local coordinates. Each pitch owns its own field and material.

const Map = preload("res://map.gd")

signal changed(center: Vector3, radius: float)
signal detached(pieces: Array)
signal restored

const HALF_SIZE = 112
const SIZE = HALF_SIZE * 2
const SECTORS = SIZE / 16

var voxels := Voxels.new()
var _material := ShaderMaterial.new()
var _meshes: Array[MeshInstance3D] = []
var _shapes: Array[CollisionShape3D] = []
var _batch_depth := 0
var _pending: Array[Vector4] = []
var _initial_hashes: PackedInt64Array


func setup(seed_value: int) -> void:
	voxels.setup(seed_value, Map.SOIL)
	_initial_hashes = voxels.section_hashes()
	_material.shader = preload("res://terrain/meadow.gdshader")
	_material.set_shader_parameter("map_size", SIZE)
	_material.set_shader_parameter("paint", preload("res://terrain/ground.png"))
	_pending.clear()
	_batch_depth = 0
	_publish()


## Distance to the edge of cart tracks, paving and footpaths, one channel each.
func set_paths(texture: Texture2D) -> void:
	_material.set_shader_parameter("paths", texture)


func set_water_mask(texture: Texture2D) -> void:
	_material.set_shader_parameter("water_mask", texture)


func set_blood(texture: Texture2D) -> void:
	_material.set_shader_parameter("liquid", texture)
	_material.set_shader_parameter("stained", texture != null)


func height_at(x: float, z: float) -> float:
	return voxels.height_at(x, z)


func floor_at(x: float, y: float, z: float) -> float:
	return voxels.floor_at(x, y, z)


func layers_at(x: float, z: float) -> PackedFloat32Array:
	return voxels.layers_at(x, z)


func preview_edit(center: Vector3, radius: float, add: bool) -> float:
	return voxels.edit(center, radius, add, true)


func edit(center: Vector3, radius: float, add: bool) -> float:
	var volume := voxels.edit(center, radius, add, false)
	if volume > 0.0:
		_edited(center)
	return volume


func unstable(center: Vector3, radius: float, supports: PackedVector3Array) -> Vector3:
	return voxels.unstable(center, radius, supports)


func collapse(at: Vector3, supports: PackedVector3Array) -> void:
	if voxels.collapse(at, supports):
		_edited(at)


func _edited(center: Vector3) -> void:
	var radius := voxels.changed_radius()
	var pieces := voxels.detached_pieces()
	if not pieces.is_empty():
		detached.emit(pieces)
	_changed(center, radius)


func begin_batch() -> void:
	_batch_depth += 1


func end_batch() -> void:
	assert(_batch_depth > 0)
	_batch_depth -= 1
	if _batch_depth == 0 and not _pending.is_empty():
		_publish()


func _changed(center: Vector3, radius: float) -> void:
	_pending.append(Vector4(center.x, center.y, center.z, radius))
	if _batch_depth == 0:
		_publish()


func _publish() -> void:
	var sections := voxels.remesh()
	for id: int in sections:
		if id == _meshes.size():
			var body := StaticBody3D.new()
			body.name = "Ground%d" % id
			var visual := MeshInstance3D.new()
			visual.material_override = _material
			var collision := CollisionShape3D.new()
			body.add_child(visual)
			body.add_child(collision)
			add_child(body)
			_meshes.append(visual)
			_shapes.append(collision)
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, sections[id][0])
		var shape := ConcavePolygonShape3D.new()
		shape.set_faces(sections[id][1])
		_meshes[id].mesh = mesh
		_shapes[id].shape = shape
	var edits := _pending
	_pending = []
	for change in edits:
		changed.emit(Vector3(change.x, change.y, change.z), change.w)


func section_hashes() -> PackedInt64Array:
	return voxels.section_hashes()


func checksum() -> int:
	return hash(section_hashes())


func read_section(id: int) -> PackedByteArray:
	return voxels.read_section(id)


func changed_sections(hashes: PackedInt64Array) -> Dictionary:
	var sections := {}
	for id in hashes.size():
		if hashes[id] != _initial_hashes[id]:
			sections[id] = read_section(id)
	return sections


func restore_sections(sections: Dictionary, hashes: PackedInt64Array) -> bool:
	# Snapshot sections replace the seed field in one batch. They aren't
	# individual digging operations and mustn't clear entire fields of grass.
	for id in sections:
		if not voxels.write_section(id, sections[id]):
			return false
	if section_hashes() != hashes:
		return false
	if not sections.is_empty():
		_publish()
		restored.emit()
	return true


func write_section(id: int, data: PackedByteArray) -> bool:
	if not voxels.write_section(id, data):
		return false
	var center := Vector3((id % SECTORS) * 16 + 8 - HALF_SIZE, 14, (id / SECTORS) * 16 + 8 - HALF_SIZE)
	_changed(center, 28.0)
	return true
