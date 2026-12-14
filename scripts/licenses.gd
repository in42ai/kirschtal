extends SceneTree

func _initialize():
	var target=ProjectSettings.globalize_path("res://../build/licenses/")
	var text=FileAccess.open(target+"LICENSE.godot",FileAccess.WRITE)
	text.store_string(Engine.get_license_text())
	var third=FileAccess.open(target+"LICENSE.godot-components",FileAccess.WRITE)
	for component in Engine.get_copyright_info():
		third.store_line(component.name)
		for p in component.parts:
			third.store_line("\n".join(p.copyright))
			third.store_line(p.license+"\n")
	var licenses=Engine.get_license_info()
	for key in licenses:
		third.store_line(key+"\n"+licenses[key]+"\n")
	quit()
