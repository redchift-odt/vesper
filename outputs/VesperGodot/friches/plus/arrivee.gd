extends "res://friches/plus/ajout.gd"
## L'arrivée. The very first game begins in the air: the hunter comes from the sea under the glider, at the end of
## an afternoon, over the mouth of the river; the title and three lines are said while the valley opens, and the
## flight is already theirs. Only once, only for a new hunter.

const FROM := Vector2(452, 742)
const HIGH := 118.0
const AIM := Vector2(40, 400)
const HOUR := 18.35
const LINES := [[11.0, "On disait la vallée perdue."], [16.6, "Un village tient encore, au bord du canal."], [22.2, "On y cherche des chasseurs."]]

var fresh := false
var t := -1.0                          # seconds since the clouds opened; -1: nothing
var open := false
var flown := false
var led := true                        # the glider is held open for the hunter until they take it


func setup() -> void:
	fresh = game.auto.has("arrivee") or (not game.progress.seen_intro and not game.auto.has("shot") and not kept.get("done", false))


func update(delta: float) -> void:
	if fresh:
		fresh = false
		kept.done = true
		begin()
	if t < 0.0 or not open:
		return
	t += delta
	var me = game.player
	if led and t > 0.5 and Input.is_physical_key_pressed(KEY_SPACE) and game.input_enabled and not game.auto.has("arrivee"):
		led = false                        # theirs, from now on
		me.sim_hold("jump", false)
	flown = flown or me.state == "glide"
	if (flown and t > 2.0 and me.state != "glide") or t > 90.0:
		me.sim_hold("jump", false)
		if t > 14.0 or me.state != "air":
			t = -1.0
			game.progress.save()
	# The hands leave the sky to the title, then take the bar.
	var hands: float = smoothstep(9.4, 11.4, t) if t >= 0.0 else 1.0
	me.vm.visible = hands > 0.0
	me.vm.position.y = -0.22 * (1.0 - hands)


func begin() -> void:
	t = 0.0
	open = false
	game.hud.banner = {}
	var ground: float = maxf(game.world.terrain.height(FROM.x, FROM.y), game.world.terrain.WATER)
	var at := Vector3(FROM.x, ground + HIGH, FROM.y)
	game.world.light.set_hour(HOUR)
	game.world.light.set_weather("clair", true)
	game.set_playing(false)
	await game.world.prepare(at)
	var way := AIM - FROM
	game.player.spawn_at(at, atan2(-way.x, -way.y))
	game.player.pitch = -0.06
	game.player.velocity = Vector3(way.normalized().x, 0, way.normalized().y) * 11.5
	game.player.state = "glide"
	game.player.sim_hold("jump", true)
	game.music("explore")
	game.set_playing(true)
	open = true


func holds() -> bool:
	return t >= 0.0 and t < 28.0


func fade(from: float, long: float, rise := 1.2) -> float:
	return smoothstep(from, from + rise, t) * (1.0 - smoothstep(from + long - rise, from + long, t))


func draw(hud) -> void:
	if t < 0.0:
		return
	var white := Color(1.0, 0.97, 0.90)
	# Two bands that open once the title has been said, and the black before the clouds.
	var band := (74.0 - 26.0 * smoothstep(8.4, 10.4, t)) * (1.0 - smoothstep(24.0, 28.0, t))      # thinner for the hands on the bar
	if band > 0.5:
		hud.draw_rect(Rect2(-400, -400, 2080, 400 + band), Color.BLACK)
		hud.draw_rect(Rect2(-400, 720 - band, 2080, 400 + band), Color.BLACK)
	var k := fade(2.2, 7.6, 1.8)
	if k > 0.0:
		var name := "les friches TESST"
		var size := 63
		var gap := 13.0 + 5.0 * smoothstep(2.0, 10.0, t)
		var wide := -gap
		for c in name:
			wide += hud.serif.get_string_size(c, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x + gap
		var x := 640.0 - wide / 2.0
		for c in name:
			for blur in [[26, 0.045], [15, 0.06], [7, 0.09]]:      # a soft shadow, no hard edge
				hud.draw_string_outline(hud.serif, Vector2(x, 331), c, HORIZONTAL_ALIGNMENT_LEFT, -1, size, blur[0], Color(0.12, 0.09, 0.05, blur[1] * k))
			hud.draw_string(hud.serif, Vector2(x, 330), c, HORIZONTAL_ALIGNMENT_LEFT, -1, size, Color(white, k))
			x += hud.serif.get_string_size(c, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x + gap
		hud.draw_line(Vector2(640 - 120 * k, 362), Vector2(640 + 120 * k, 362), Color(white, 0.6 * k), 1.2, true)
	for l in LINES:
		var a := fade(l[0], 5.2)
		if a > 0.0:
			hud.outlined(l[1], Vector2(140, 604), 27, Color(white, a), hud.serif, HORIZONTAL_ALIGNMENT_CENTER, 1000)
	if led and t > 6.0:
		hud.outlined("Souris  diriger      Espace  tenir soi-même le planeur", Vector2(240, 692), 15, Color(white, 0.7 * smoothstep(6.0, 8.0, t)), hud.font, HORIZONTAL_ALIGNMENT_CENTER, 800)
	var dark := 1.0 if not open else 1.0 - smoothstep(0.4, 2.6, t)
	if dark > 0.0:
		hud.draw_rect(Rect2(-400, -400, 2080, 1520), Color(0, 0, 0, dark))
