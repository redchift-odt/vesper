extends "res://friches/sites/chemins/lieu.gd"
## Le Relais du carrefour: a coaching inn whose table is still laid. Its sign creaks, its lamp is never out:
## whoever passes fills it. By the door hangs the horn of the mail: blow it, and after dark the whole inn lights
## up, window after window, until dawn, as on the evenings when a coach was due.
## Models: outputs/Blender/friches/chemin_relais.py.

const Flock := preload("res://friches/sites/chemins/nuee.gd")

var swing := 0.0
var speed := 0.0
var pigeons
var blown := -1.0                  # seconds since the horn was taken off its hook
var murmur := 0.0


func plan() -> void:
	super()
	dormant = offers()
	if offers():
		acts.append({"at": spot("cor"), "text": "Souffler dans le cor de la malle-poste", "do": blow, "reach": 2.6})


func dress_up() -> void:
	look.skins.pane.set_shader_parameter("wake", 1.0)
	var tower: Array = doc.skyline[2]                      # the dovecote
	var roof := vec(tower) + Vector3(0, tower[7] - 1.6, 0)
	pigeons = Flock.new(host, [roof, roof + Vector3(1.4, -0.6, 0.8), roof + Vector3(-1.2, -0.8, 1.2)], vec([tower[0] * 0.4, tower[7] - 1.0, tower[2] * 0.4]), 34, 30.0,
		{"reach": 15.0, "size": 1.75, "beat": 0.62, "back": Color(0.42, 0.44, 0.47), "belly": Color(0.80, 0.79, 0.76)})


func blow(_game) -> void:
	if blown >= 0.0 and blown < 9.0:
		return
	blown = 0.0
	hush(26.0)
	var horn := spot("cor")
	voice("cor", horn, 2.0, 16.0)
	later(1.1, func() -> void:
		pigeons.fly()
		voice("envol", pigeons.node.multimesh.get_instance_transform(0).origin, -2.0, 14.0))
	later(6.2, func() -> void: voice("cor_loin", horn + Vector3(260, 40, -190), 6.0, 120.0))
	if dusk() > 0.3 and woken < 0.0:
		later(2.6, func() -> void: wake(horn))
		later(8.5, func() -> void: gift(140, "Le relais a allumé toutes ses lampes. Personne n’est descendu ouvrir, mais la soupe sent bon.", {"miel_sauvage": 2}))
	elif woken < 0.0:
		later(8.0, func() -> void: answer("Quelqu’un a répondu, très loin. Le soir, dit-on, c’est la maison qui répond."))


func answer(text: String) -> void:
	var g = game()
	if g:
		g.notify(text, "info")


## How dark it is, for the lanterns: 0 by day, 1 at night.
func dusk() -> float:
	var sky = world.light
	if sky == null or not "night" in sky:
		return 0.0
	return maxf(smoothstep(0.02, 0.4, float(sky.night)), 1.0 - smoothstep(4.0, 12.0, float(sky.height)))


## A heavy board on two rusty hooks: gusts push it, it takes its time to come back.
func move(delta: float, t: float) -> void:
	if pigeons:
		pigeons.update(delta)
	lift(delta)
	company(delta)
	if not moving.has("enseigne"):
		return
	var gust := maxf(0.0, sin(t * 0.37) + 0.6 * sin(t * 0.83 + 1.3) - 0.45)
	var step := minf(delta, 0.05)
	speed += (gust * 1.1 - swing * 7.5 - speed * 0.35) * step
	swing = clampf(swing + speed * step, -0.5, 0.5)
	var f: Transform3D = rest_pose.enseigne
	moving.enseigne.transform = f * Transform3D(Basis(Vector3.BACK, swing), Vector3.ZERO)


## The horn comes up to the lips, then goes back to its hook and swings a little.
func lift(delta: float) -> void:
	if not moving.has("cor"):
		return
	var f: Transform3D = rest_pose.cor
	if blown < 0.0:
		return
	blown += delta
	var up := smoothstep(0.0, 0.35, blown) * (1.0 - smoothstep(3.6, 4.1, blown))
	var rock := 0.0 if blown < 4.0 else 0.30 * exp(-(blown - 4.0) * 0.9) * sin((blown - 4.0) * 5.2)
	var shake := up * 0.012 * sin(blown * 31.0)
	moving.cor.transform = f * Transform3D(Basis(Vector3.UP, up * 1.1) * Basis(Vector3.BACK, up * 0.9 + rock + shake), Vector3(0.0, up * 0.22, up * 0.42))
	if blown > 12.0:
		moving.cor.transform = f
		blown = -1.0


## The evening the house is awake, one hears plates, and two voices at the back.
func company(delta: float) -> void:
	if woken < 8.0 or lit < 0.4:
		return
	murmur -= delta
	if murmur > 0.0:
		return
	murmur = randf_range(5.0, 13.0)
	var g = game()
	if g:
		g.sfx("dishes" if randf() < 0.55 else "owl_murmur", at(-1.0, -3.0, 1.4), -9.0)
