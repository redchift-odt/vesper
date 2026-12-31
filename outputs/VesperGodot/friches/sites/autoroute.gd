extends "res://friches/sites/wilds/kit.gd"
## Le Viaduc: two decks of motorway taken back by the forest; cars full of ferns above, piers and
## shade below. Under one of the covers, somebody has been sleeping since the last summer: whoever lifts it
## gives the road back to the butterflies. Drawn by outputs/Blender/friches/wilds_autoroute.py.

const Flock := preload("res://friches/sites/wilds/flock.gd")
const CAR := Vector3(-24.6, 5.4, -3.3)

var flock
var out := false                  # they live on the road now
var hatch: GPUParticles3D


func plan() -> void:
	super()
	if sheet.is_empty():
		return
	for t in sheet.things:
		if t.name == "voiture" and absf(t.at[0] - CAR.x) < 0.1:
			acts.append({"at": here(t.at) + Vector3(0, 0.95, 0.75), "text": "Soulever la bâche", "do": lift, "reach": 3.0})
			break


func build() -> void:
	await furnish()
	await breath(300)
	await sleepers()
	await breath()
	var o := frame.origin
	mist(o + Vector3(38, -4.0, 6), Vector3(58, 9, 46), 0.008, Color(0.93, 1.0, 0.90), RenderingServer.FOG_VOLUME_SHAPE_ELLIPSOID)
	await breath(600)
	motes(o + Vector3(-12, 6.6, 6), Vector3(22, 1.6, 12), 120)
	# Rain still finds its way through the joints of the decks.
	for x in [4.0, 22.0, 40.0]:
		await breath(600)
		drips(o + Vector3(x + 1.2, 3.1, -4.0), o + Vector3(x + 1.2, 3.1, 3.0), at(x, 0.0).y, 9)


## Four hundred of them, folded like letters.
func sleepers() -> void:
	step = "papillons"
	if acts.is_empty():
		return
	var car: Vector3 = acts[0].at
	var homes := []
	for i in 420:
		homes.append(Transform3D(Basis(), car + Vector3(rng.randfn() * 0.5, 0, rng.randfn() * 0.3)))
	flock = Flock.new(self, "butterfly", homes, 95.0)
	flock.circle(car, car + Vector3(11.0, 0.2, 3.6), Vector2(2.0, 17.0), Vector2(-0.3, 4.2))
	flock.set_all({"perched": 0.0, "span": 1e9, "leave": 2.6, "speed": 1.7, "beat": 3.6, "stray": 0.75, "size": 2.1,
		"coat_a": Vector3(0.62, 0.20, 0.025), "coat_b": Vector3(0.07, 0.21, 0.52), "coat_c": Vector3(0.60, 0.47, 0.13)})
	out = the_game() == null or kept().has("papillons")
	flock.since = 400.0 if out else -1e6
	await breath(300)
	hatch = particles(car, 70, 3.4, 5.0)
	hatch.one_shot = true
	hatch.emitting = false
	hatch.preprocess = 0.0
	hatch.explosiveness = 0.5
	var m: ParticleProcessMaterial = hatch.process_material
	m.emission_sphere_radius = 0.9
	m.spread = 70.0
	m.initial_velocity_min = 0.4
	m.initial_velocity_max = 1.6
	m.gravity = Vector3(0.05, -0.12, 0.0)
	m.color_ramp = ramp([Color(1, 1, 1, 0), Color(1, 1, 1, 0.8), Color(1, 1, 1, 0)])
	hatch.draw_pass_1 = sprite(0.035, 1.0, true, Color(1.0, 0.86, 0.50))


func lift(game) -> void:
	if flock == null or flock.since > 0.0 and flock.since < 12.0:
		return
	var car: Vector3 = acts[0].at
	game.sfx("undergrowth", car, 4.0)
	flock.go()
	hatch.restart()
	hatch.emitting = true
	if not out:
		game.notify("Dessous, ça respirait. Puis tout s’est envolé.")
	out = true
	var tree: SceneTree = world.get_tree()
	for i in 9:
		game.sfx("bird_flutter", car + Vector3(i * 0.8, 1.0, 0.0), -4.0 - i)
		await tree.create_timer(0.35 + 0.12 * i).timeout
	await tree.create_timer(3.0).timeout
	gift("papillons", "La route appartient aux papillons. Elle leur va mieux.")


func update(camera: Camera3D, delta: float) -> void:
	super(camera, delta)
	if flock:
		flock.update(delta if out else 0.0, world.light.night)
