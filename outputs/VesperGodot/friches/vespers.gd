extends Node3D
## The vespers. Once the great fallen bell has been rung (sites/cloche.gd calls game.vespers()), one bell
## of every quarter answers in turn, and a shaft of golden light stands above each of them. From that day
## on they answer every evening: the world keeps what the hunter gave back to it.

const EVENING := 19.5             # when the hours stop: low sun, long gold
const BELLS := [
	{"at": Vector2(30, 420), "line": "Le Refuge répond."},
	{"at": Vector2(-560, 560), "line": "Les Serres répondent, sous le verre."},
	{"at": Vector2(852, 392), "line": "Port Azur répond, du côté du phare."},
	{"at": Vector2(-820, 80), "line": "La Chapelle verte répond, au fond du Berceau."},
	{"at": Vector2(620, -420), "line": "Les Fonderies répondent, un peu fausses."},
	{"at": Vector2(-40, -640), "line": "Le Beffroi répond, du haut des landes."},
	{"at": Vector2(0, 0), "line": "Et la Grand-Place, la dernière."},
]
const TALL := 620.0

var game
var beams: Array[MeshInstance3D] = []
var level: Array[float] = []           # 0..1, light of each bell
var playing := false                   # the ceremony is under way
var lapse := 0.0                       # hours left to run until the evening
var pace := 0.0                        # hours per second


func setup(owner) -> void:
	game = owner
	var quad := QuadMesh.new()
	quad.size = Vector2(1, 1)
	for b in BELLS:
		var m := ShaderMaterial.new()
		m.shader = preload("res://friches/beam.gdshader")
		var beam := MeshInstance3D.new()
		beam.mesh = quad
		beam.material_override = m
		beam.custom_aabb = AABB(Vector3(-40, 0, -40), Vector3(80, TALL, 80))
		beam.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		beam.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		beam.position = Vector3(b.at.x, game.world.terrain.height(b.at.x, b.at.y) - 2.0, b.at.y)
		m.set_shader_parameter("tall", TALL)
		m.set_shader_parameter("seed", beams.size() * 1.7)
		beam.hide()
		add_child(beam)
		beams.append(beam)
		level.append(0.0)


## The great bell rings, from where it lies. The first time, the hours run to the evening.
func ring(at: Vector3) -> void:
	if playing:
		return
	playing = true
	var first: bool = not game.progress.vespers
	game.sfx("grande_cloche", at, 4.0)
	game.shake(0.55)
	var light = game.world.light
	light.set_weather("clair")
	lapse = fposmod(EVENING - light.hour, 24.0)
	pace = lapse / clampf(lapse * 0.7, 3.0, 11.0)
	game.hud.show_banner("Vêpres", "La Grande Cloche sonne, pour la première fois depuis un siècle" if first else "La Grande Cloche sonne", "warn")
	level.fill(0.0)
	var t := 6.0
	for i in BELLS.size():
		game.later(t, answer.bind(i))
		t += 2.8
	game.later(t + 3.5, close.bind(first))


func answer(i: int) -> void:
	level[i] = maxf(level[i], 0.02)
	var b: Dictionary = BELLS[i]
	var ear: Vector3 = game.here()
	var way := Vector3(b.at.x - ear.x, 0.0, b.at.y - ear.z)
	# Too far to be heard for real: the sound comes from its side of the sky.
	game.sfx("cloche_loin", ear + way.normalized() * minf(way.length(), 45.0) + Vector3.UP * 12.0)
	game.notify(b.line, "warn")


func close(first: bool) -> void:
	playing = false
	game.progress.vespers = true
	if first:
		game.progress.shards += 1000
	game.progress.save()
	if first and game.menu == "" and not game.hunting:
		game.open_menu("vespers")


func update(delta: float) -> void:
	var light = game.world.light
	if lapse > 0.0:
		var step := minf(lapse, pace * delta * smoothstep(0.0, 0.8, lapse) + 0.01 * delta)
		lapse = maxf(lapse - step, 0.0)
		light.set_hour(light.hour + step)
	var h: float = light.hour
	var evening := smoothstep(17.9, 18.5, h) * (1.0 - smoothstep(21.4, 22.6, h)) if game.progress.vespers else 0.0
	var eye: Vector3 = game.cam.global_position
	for i in beams.size():
		if playing:
			if level[i] > 0.0:
				level[i] = move_toward(level[i], 1.0, delta * 0.45)
		else:
			level[i] = move_toward(level[i], evening, delta * 0.25)
		var beam := beams[i]
		var far := Vector2(eye.x - beam.position.x, eye.z - beam.position.z).length()
		var power := level[i] * smoothstep(30.0, 140.0, far)
		beam.visible = power > 0.004
		if beam.visible:
			beam.material_override.set_shader_parameter("power", power)
			beam.material_override.set_shader_parameter("wide", 18.0 + far * 0.036)
