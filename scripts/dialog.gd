extends Control
## Modal card with a title, message and a column of buttons. Emits chosen(index) and frees itself.

const UI = preload("res://scripts/ui.gd")

signal chosen(index: int)

var _title := ""
var _msg := ""
var _buttons: Array = []


func setup(title: String, msg: String, buttons: Array) -> void:
	_title = title
	_msg = msg
	_buttons = buttons


func _ready() -> void:
	UI.full_rect(self)
	mouse_filter = Control.MOUSE_FILTER_STOP
	var dim := ColorRect.new()
	dim.color = Color(0.1, 0.07, 0.07, 0.7)
	add_child(UI.full_rect(dim))
	var center := CenterContainer.new()
	add_child(UI.full_rect(center))
	var card := UI.panel("panel_cream", 50)
	card.custom_minimum_size.x = 840
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 30)
	var face := UI.tex_rect(UI.DOG_FACE, Vector2(260, 240))
	v.add_child(face)
	v.add_child(UI.title(_title, 84))
	var m := UI.label(_msg, 40, UI.BROWN, 0, Color.WHITE, Color.TRANSPARENT, 500)
	m.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(m)
	for i in _buttons.size():
		var b := UI.button(_buttons[i][0], _buttons[i][1], 50, Vector2(580, 130))
		b.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		var idx := i
		b.pressed.connect(func():
			chosen.emit(idx)
			queue_free())
		v.add_child(b)
	card.add_child(v)
	center.add_child(card)
	UI.pop_in.call_deferred(card)
