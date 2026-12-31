extends "res://friches/sites/chemins/lieu.gd"
## La Rue des Lilas: a lane closed at both ends by the lilacs. The washing is fresh, the lamp in the gable is
## lit: somebody sleeps here. On a sewing table, a gramophone: wind it, and the fallen petals get up to waltz.
## Models: outputs/Blender/friches/chemin_lilas.py.

const DANCE := preload("res://friches/sites/chemins/danse.gdshader")
const PETALS := 3000
const START := 2.2                 # seconds of crank before the music
const LENGTH := 53.0

var petals: MultiMeshInstance3D
var steps: ShaderMaterial
var played := -1.0                 # seconds since the crank
var strength := 0.0
var turned := 0.0
var bright := 0.0                  # the lamp of the gable, when somebody hums


func plan() -> void:
	super()
	if offers():
		acts.append({"at": spot("gramophone"), "text": "Remonter le gramophone", "do": wind, "reach": 2.6})


func dress_up() -> void:
	if not offers():
		return
	var middle: Vector3 = marks_of("danse")[0].at
	steps = ShaderMaterial.new()
	steps.shader = DANCE
	steps.set_shader_parameter("floor_", middle)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = QuadMesh.new()
	mm.instance_count = PETALS
	var dice := RandomNumberGenerator.new()
	dice.seed = 7
	for i in PETALS:                   # they lie thicker along the walls, where the wind sweeps them
		var side := -1.0 if dice.randf() < 0.55 else 1.0
		var z := side * lerpf(1.9, 0.0, pow(dice.randf(), 1.7))
		var p := middle + Vector3(dice.randf_range(-6.5, 6.5), 0.012, z)
		mm.set_instance_transform(i, Transform3D(Basis(), p))
		mm.set_instance_custom_data(i, Color(dice.randf(), dice.randf(), dice.randf(), (i + 0.5) / PETALS))
		if i % 600 == 599:
			await breath()
	petals = MultiMeshInstance3D.new()
	petals.multimesh = mm
	petals.material_override = steps
	petals.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	petals.custom_aabb = AABB(middle - Vector3(9, 1, 5), Vector3(18, 5, 10))
	petals.visibility_range_end = 60.0
	host.add_child(petals)


func wind(_game) -> void:
	if played >= 0.0 and played < LENGTH - 2.0:
		return
	played = 0.0
	hush(LENGTH + 14.0)
	voice("valse", rest_pose.disque.origin + Vector3(0, 0.6, 0.3), 1.0, 7.0)


func move(delta: float, _t: float) -> void:
	if steps == null:
		return
	if played >= 0.0:
		played += delta
		var music := played - START
		if played - delta < 46.5 and played >= 46.5:       # the end of the tune, upstairs
			voice("fredonne", moving.disque.global_position + Vector3(3.3, 4.2, -1.2), 3.0, 7.0)
		if played - delta < 50.0 and played >= 50.0:
			gift(120, "Quelqu’un fredonnait la fin, derrière la fenêtre. La lampe a monté d’un cran, puis plus rien.", {"herbe_soin": 3})
		strength = move_toward(strength, 1.0 if music > 0.6 and played < LENGTH - 6.0 else 0.0, delta * 0.28)
		var pace := smoothstep(0.7, 2.4, played) * (1.0 - smoothstep(LENGTH - 2.0, LENGTH, played))
		turned += delta * pace * TAU * 1.30
		moving.disque.transform = rest_pose.disque * Transform3D(Basis(Vector3.UP, -turned), Vector3.ZERO)
		steps.set_shader_parameter("age", music)
		steps.set_shader_parameter("strength", strength)
		if played > LENGTH + 12.0:
			played = -1.0
	var hum := smoothstep(45.0, 47.5, played) * (1.0 - smoothstep(58.0, 63.0, played)) if played > 0.0 else 0.0
	if absf(hum - bright) > 0.002:
		bright = hum
		for m in look.worn:
			m.set_shader_parameter("lamp_gain", 1.0 + 0.55 * hum)
