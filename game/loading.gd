extends CanvasLayer
## Building a valley blocks the main thread. The curtain draws straight to the
## rendering server, so new frames appear between the construction steps.

const Interface = preload("res://interface.gd")
const PICTURE = preload("res://loading.webp")
const WIDTH := 480.0
const FADE := .35

var item: RID
var bold := FontVariation.new()
var progress := 0.
var task := ""
var drawn := 0
# Frames to wait until the new scene has compiled its shaders, then the fade.
var settling := 0
var opacity := 0.


func _ready() -> void:
	layer = 90
	process_mode = PROCESS_MODE_ALWAYS
	bold.base_font = ThemeDB.fallback_font
	bold.variation_embolden = .65
	item = RenderingServer.canvas_item_create()
	RenderingServer.canvas_item_set_parent(item, get_canvas())
	set_process(false)


func _exit_tree() -> void:
	RenderingServer.free_rid(item)


func open() -> void:
	if DisplayServer.get_name() == "headless": return
	set_process(false)
	opacity = 1.
	RenderingServer.canvas_item_set_modulate(item, Color.WHITE)
	drawn = 0
	step(0., "Gelände")


func step(part: float, what: String) -> void:
	if opacity == 0. or Time.get_ticks_msec() - drawn < 45: return
	progress = part
	task = what
	_draw_curtain()
	RenderingServer.force_draw()
	drawn = Time.get_ticks_msec()


func close() -> void:
	if opacity == 0.: return
	progress = 1.
	_draw_curtain()
	settling = 4
	set_process(true)


func _process(delta: float) -> void:
	if settling > 0:
		settling -= 1
		return
	opacity = maxf(0., opacity - minf(delta, .05) / FADE)
	RenderingServer.canvas_item_set_modulate(item, Color(1, 1, 1, opacity))
	if opacity == 0.:
		RenderingServer.canvas_item_clear(item)
		set_process(false)


func _draw_curtain() -> void:
	RenderingServer.canvas_item_clear(item)
	var area := get_viewport().get_visible_rect()
	# Fill the screen without distorting the picture. Its lower edge carries the writing.
	var size := PICTURE.get_size() * maxf(area.size.x / PICTURE.get_width(), area.size.y / PICTURE.get_height())
	PICTURE.draw_rect(item, Rect2(Vector2((area.size.x - size.x) * .5, area.size.y - size.y), size), false)
	var shade := Color(.055, .102, .1)
	var top := area.size.y * .52
	RenderingServer.canvas_item_add_polygon(item,
			[Vector2(0, top), Vector2(area.size.x, top), area.size, Vector2(0, area.size.y)],
			[Color(shade, 0), Color(shade, 0), Color(shade, .95), Color(shade, .95)])
	var middle := Vector2(area.get_center().x, area.size.y - 112)
	_text(bold, "Kirschtal", middle.y - 36, 68, Interface.PAPER)
	var bar := Rect2(middle.x - WIDTH * .5, middle.y, WIDTH, 14)
	Interface.style(Color(Interface.PAPER, .3), 7, 0).draw(item, bar)
	var tip := WIDTH * progress
	if tip > 14: Interface.style(Interface.YELLOW, 7, 0).draw(item, Rect2(bar.position, Vector2(tip, 14)))
	# The cherry rolls along the bar without slipping. Its highlight stays in the light.
	var at := bar.position + Vector2(maxf(tip, 14), 7)
	var stem := PackedVector2Array()
	for i in 7: stem.append(at + Vector2(3. * i, -20 - 4.5 * i + .3 * i * i).rotated(tip / 23.))
	RenderingServer.canvas_item_add_polyline(item, stem, [Color("7fa04a")], 4, true)
	RenderingServer.canvas_item_add_circle(item, at, 23, Color("8f1733"), true)
	RenderingServer.canvas_item_add_circle(item, at - Vector2(1, 2), 20, Color("d92b45"), true)
	RenderingServer.canvas_item_add_circle(item, at - Vector2(8, 9), 5, Color("ffc9c4"), true)
	_text(ThemeDB.fallback_font, tr(task), middle.y + 62, 20, Interface.MINT)


func _text(font: Font, text: String, baseline: float, size: int, color: Color) -> void:
	var middle := get_viewport().get_visible_rect().get_center().x
	font.draw_string(item, Vector2(middle - 400, baseline), text, HORIZONTAL_ALIGNMENT_CENTER, 800, size, color)
