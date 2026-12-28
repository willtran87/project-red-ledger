extends RefCounted
## Chapter III's rigid meshes use one joint per vertex. Pack the joint transforms
## of all changed rigs into one 60 KiB upload instead of skinning each surface
## into a separate vertex buffer before the WebGL shadow and lighting passes.

const JOINTS := 20
const ROWS := 64
static var _texture: ImageTexture
static var _pixels := PackedVector3Array()
static var _free: Array[int] = []
static var _pending: Array = []

var row: int
var _parents: Array
var _bind: Skin
var _local: Array[Transform3D] = []
var _world: Array[Transform3D] = []
var _queued := false


static func texture() -> ImageTexture:
	if _texture == null:
		for i in ROWS:
			_free.append(ROWS - 1 - i)
		_pixels.resize(ROWS * JOINTS * 4)
		_texture = ImageTexture.create_from_image(_image())
	return _texture


static func _image() -> Image:
	return Image.create_from_data(JOINTS * 3, ROWS, false, Image.FORMAT_RGBAF, _pixels.to_byte_array())


static func available() -> bool:
	return _texture == null or not _free.is_empty()


func _init(data: Dictionary) -> void:
	texture()
	row = _free.pop_back()
	_parents = data.parents
	_bind = data.skin
	_local.assign(data.rests)
	_world.resize(_local.size())
	_queue()


func release() -> void:
	if _queued:
		_pending.erase(self)
		_queued = false
	if row >= 0:
		_free.append(row)
		row = -1


func set_bone_pose(index: int, pose: Transform3D) -> void:
	_local[index] = pose
	_queue()


func _queue() -> void:
	if not _queued:
		_queued = true
		_pending.append(self)


func _pack() -> void:
	var k := row * JOINTS * 4
	for i in _local.size():
		var parent: int = _parents[i]
		_world[i] = _local[i] if parent < 0 else _world[parent] * _local[i]
		var t := _world[i] * _bind.get_bind_pose(i)
		# Three RGBA texels hold four consecutive vectors, basis columns first.
		_pixels[k] = t.basis.x
		_pixels[k + 1] = t.basis.y
		_pixels[k + 2] = t.basis.z
		_pixels[k + 3] = t.origin
		k += 4
	_queued = false


static func flush() -> void:
	if _pending.is_empty():
		return
	for pose in _pending:
		pose._pack()
	_pending.clear()
	_texture.update(_image())
