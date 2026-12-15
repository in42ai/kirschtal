extends SceneTree
## Driven by lan_access.py with two instances of the production scene.

func _initialize() -> void:
	root.add_child.call_deferred(preload("res://main.tscn").instantiate())
	root.add_child.call_deferred(preload("lan_broadcast.gd").new())
