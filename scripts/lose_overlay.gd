extends Control
## "Out of Bones" screen: blue-tinted backdrop, the animated crying pup hugging its bone,
## sad-trombone sound, Try again / Home buttons.

const UI = preload("res://scripts/ui.gd")
const FrameAnim = preload("res://scripts/frame_anim.gd")

signal retry
signal home


func _ready() -> void:
	UI.full_rect(self)
	mouse_filter = Control.MOUSE_FILTER_STOP
	var dim := ColorRect.new()
	dim.color = Color(0.05, 0.07, 0.13, 0.86)
	dim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(UI.full_rect(dim))

	var v := VBoxContainer.new()
	UI.full_rect(v)
	v.add_theme_constant_override("separation", 0)
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(v)
	v.add_child(UI.spacer(170, false))

	var title := UI.label("Out of Bones", 128, Color("#F4F8FF"), 22, Color("#3F7FE0"), Color.TRANSPARENT, 700)
	var s := title.label_settings
	s.stacked_outline_count = 1
	s.set_stacked_outline_size(0, 16)
	s.set_stacked_outline_color(0, Color("#173C7A"))
	s.stacked_shadow_count = 1
	s.set_stacked_shadow_offset(0, Vector2(0, 9))
	s.set_stacked_shadow_color(0, Color(0.02, 0.06, 0.18, 0.55))
	s.set_stacked_shadow_outline_size(0, 36)
	v.add_child(title)

	var stage := Control.new()
	stage.custom_minimum_size = Vector2(0, 900)
	stage.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_child(stage)
	var glow := _Glow.new()
	glow.size = Vector2(1000, 1000)
	stage.add_child(glow)
	var dog := FrameAnim.new("sad", 16.0)
	dog.size = Vector2(880, 880)
	stage.add_child(dog)
	var place := func():
		var c := stage.size * 0.5
		glow.position = c - glow.size * 0.5
		dog.position = c - dog.size * 0.5
	stage.resized.connect(place)
	place.call()

	var msg := UI.label("Those pups got confused...\nGive it another go!", 50, Color("#DCE8FF"), 8, Color("#14203A"), Color.TRANSPARENT, 600)
	v.add_child(msg)
	v.add_child(UI.spacer(50, false))

	var again := UI.button("Try again", "blue", 64, Vector2(720, 160))
	again.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	again.pressed.connect(func():
		retry.emit()
		queue_free())
	v.add_child(again)
	v.add_child(UI.spacer(26, false))
	var home_btn := UI.button("Home", "gray", 52, Vector2(560, 130))
	home_btn.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	home_btn.pressed.connect(func():
		home.emit()
		queue_free())
	v.add_child(home_btn)
	v.add_child(UI.spacer(100, false))

	Sfx.play("lose")
	await get_tree().process_frame
	UI.pop_in(title)
	UI.pop_in(dog, 0.1)
	UI.pop_in(again, 0.4)
	UI.pop_in(home_btn, 0.5)


## Soft blue halo behind the pup.
class _Glow extends Control:
	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _draw() -> void:
		var c := size * 0.5
		for i in 24:
			var t := i / 24.0
			draw_circle(c, size.x * 0.5 * (1.0 - t), Color(0.32, 0.52, 0.95, 0.025 + t * 0.012))
