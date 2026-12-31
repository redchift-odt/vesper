extends Node3D
## What every addition may answer; each one overrides what it needs.

var game
var key := ""

## What the save keeps for this addition.
var kept: Dictionary:
	get:
		if not game.progress.plus.has(key):
			game.progress.plus[key] = {}
		return game.progress.plus[key]


func setup() -> void:
	pass


func update(_delta: float) -> void:
	pass


func always(_real: float) -> void:
	pass


## [[at, reach, facing, text, Callable], ...] offered to the F key.
func prompts() -> Array:
	return []


func gestures() -> Array:
	return []


## An event during play (no menu open); true when it has been used.
func input(_event: InputEvent) -> bool:
	return false


## What there is to find or to do: [[words, have, total], ...] for the last tab of the notebook.
func tally() -> Array:
	return []


func holds() -> bool:
	return false


func draw(_hud) -> void:
	pass


func draw_map(_hud) -> void:
	pass


func draw_menu(_hud) -> void:
	pass


## Raw events of the open menu, before anything else; true when used.
func menu_event(_event: InputEvent) -> bool:
	return false


## step: up/down, side: left/right, as for the other menus.
func menu_input(_step: int, _side: int, _accept: bool, _back: bool, _event: InputEvent) -> void:
	pass
