extends Node3D
## The additions: things to do in the valley between two hunts. Each lives alone in plus/<name>.gd
## (see plus/ajout.gd for what it may answer). To take one out of the game, take its name off LIST.

const LIST := ["photo", "carnet", "vent", "rencontres", "echos", "arrivee", "suites", "hameaux", "pistes", "peche", "colosse", "chouette", "logis", "colporteur", "essor"]

var game
var list: Array = []
var offers: Array = []                 # what update_prompt() was offered this frame
var view: Camera3D                     # camera that replaces the hunter's eye, or null


func setup(owner) -> void:
	game = owner
	for n: String in LIST:
		var m = game.module("res://friches/plus/%s.gd" % n)
		if m == null:
			continue
		m.name = n
		m.key = n
		m.game = owner
		m.process_mode = Node.PROCESS_MODE_PAUSABLE
		add_child(m)
		m.setup()
		list.append(m)


func find(key: String):
	for m in list:
		if m.key == key:
			return m
	return null


## Every frame of play, never while a menu pauses the world.
func update(delta: float) -> void:
	for m in list:
		m.update(delta)


## Every frame, menus included; real seconds.
func always(real: float) -> void:
	for m in list:
		m.always(real)


## Adds [at, reach, facing, text, action] to the candidates of friches.gd update_prompt().
func prompts(out: Array) -> void:
	offers.clear()
	for m in list:
		for o in m.prompts():
			out.append([o[0], o[1], o[2], o[3], "plus:%d" % offers.size()])
			offers.append(o[4])


func accept(i: int) -> void:
	if i < offers.size():
		offers[i].call()


func input(event: InputEvent) -> bool:
	for m in list:
		if m.input(event):
			return true
	return false


## True while an addition has the hands or the eyes of the hunter: the usual display is silent.
func holds() -> bool:
	return list.any(func(m): return m.holds())


func draw(hud) -> void:
	for m in list:
		m.draw(hud)


func draw_map(hud) -> void:
	for m in list:
		m.draw_map(hud)


## Menus are named "plus_<name>".
func of_menu():
	return find(game.menu.trim_prefix("plus_")) if game.menu.begins_with("plus_") else null


## Cards added to the gestures of guide.gd, same shape.
func gestures() -> Array:
	var out := []
	for m in list:
		out.append_array(m.gestures())
	return out
