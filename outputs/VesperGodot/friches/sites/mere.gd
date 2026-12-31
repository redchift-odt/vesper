extends "res://friches/sites/wilds/kit.gd"
## L'Arbre-mère: the tree that can be seen from every edge of the map. Hollow from the spring at its
## foot to the bowl where its limbs part; stairs, bridges and lookouts left by those who lived in it.
## A hand laid on the spring wakes what sleeps in the wood: a light climbs the hollow, one note a turn, and
## from that day the crown glitters every night. Drawn by outputs/Blender/friches/wilds_mere.py.

const Music := preload("res://friches/sites/wilds/music.gd")
const Flock := preload("res://friches/sites/wilds/flock.gd")
const HOLLOW := 38.0              # height of the well of light
const CLIMB := 17.0               # seconds for the light to reach the bowl
const NOTES := [0, 4, 7, 11, 12, 14, 16, 19, 21, 23, 24, 28]      # semitones, one for each turn of the light

var silhouette: MeshInstance3D
var beam: SpotLight3D
var crown: ShaderMaterial         # fireflies in the leaves
var sap: ShaderMaterial           # and in the hollow
var torch: OmniLight3D            # goes up with them
var wood_glow: Array = []            # what the wood keeps of it: [lamp, its height 0..1]
var music
var birds
var rise := -1.0                  # seconds since the hand touched the water
var awake := 0.0                  # the crown remembers, 0..1
var glow := 0.0
var note := 0


func plan() -> void:
	super()
	if sheet.is_empty():
		return
	acts.append({"at": here([0.3, 0.75, 0.2]), "text": "Poser la main sur l’eau", "do": touch, "reach": 3.9})


func far(node: Node3D) -> void:
	silhouette = outline(node, "mere_loin", 545.0)
	# The lights of the crown are for the whole valley, even when the tree itself is not built.
	var tips: Array = sheet.get("tips", [])
	if tips.is_empty():
		return
	crown = skins.own("lucioles")
	crown.set_shader_parameter("least", 0.0100)
	crown.set_shader_parameter("pull", 10.0)
	var list := []
	for i in range(0, tips.size(), 3):
		var t: Array = tips[i]
		var out := Vector3(t[0], 0, t[2]).normalized() * 1.6 * float(t[3])
		list.append([here(t) + out + Vector3(rng.randfn() * 0.8, 0.4 + rng.randfn() * 0.9, rng.randfn() * 0.8),
			Color(rng.randf(), rng.randf_range(0.5, 1.3), clampf((t[1] - 30.0) / 72.0 + rng.randfn() * 0.05, 0.0, 1.0), rng.randf_range(0.14, 0.26))])
	sparks(list, crown, 0.0, node)
	awake = 1.0 if kept().has("lueur") else 0.0
	if not world.get_tree().process_frame.is_connected(remember):
		world.get_tree().process_frame.connect(remember)


## Every night, wherever the hunter is.
func remember() -> void:
	if not is_instance_valid(world) or crown == null:
		return
	var light = world.get("light")
	var want: float = awake * smoothstep(0.25, 0.8, light.night) if light else 0.0
	if rise >= CLIMB:
		want = maxf(want, smoothstep(CLIMB, CLIMB + 9.0, rise))
	if absf(want - glow) > 0.0005:
		glow = move_toward(glow, want, 0.004)
		crown.set_shader_parameter("lit", glow)


func build() -> void:
	await furnish()
	var tips := []
	for t in sheet.get("tips", []):
		tips.append([here(t) + Vector3(0, 0.6, 0), t[3]])
	await foliage("mere_houppe", tips, "leaf")
	await breath(600)
	await well()
	await breath()
	await sleepers()
	yield_outline(silhouette)


## Daylight falling down the hollow trunk onto the spring.
func well() -> void:
	beam = SpotLight3D.new()
	beam.position = frame.origin + Vector3(0.6, HOLLOW + 3.0, 0.1)
	beam.rotation.x = -PI * 0.5
	beam.spot_range = HOLLOW + 45.0
	beam.spot_angle = 8.5
	beam.spot_angle_attenuation = 0.8
	beam.spot_attenuation = 0.02
	beam.light_color = Color(1.0, 0.97, 0.87)
	beam.light_energy = 3.6
	beam.light_volumetric_fog_energy = 1.6
	beam.distance_fade_enabled = true
	beam.distance_fade_begin = 80.0
	beam.distance_fade_length = 30.0
	host.add_child(beam)
	lamps.append([beam, 3.6, "day", 0.0])
	# What the light leaves on the walls on its way down.
	for y: float in [9.0, 18.0, 28.0]:
		lamp(frame.origin + Vector3(0.4, y, 0), Color(1.0, 0.93, 0.70), 0.55 + y * 0.012, 13.0, "day")
	mist(frame.origin + Vector3(0.4, HOLLOW * 0.5, 0), Vector3(9.0, HOLLOW + 4.0, 9.0), 0.0045, Color(0.92, 1.0, 0.86))
	await breath(600)
	motes(frame.origin + Vector3(0.4, 5.0, 0), Vector3(3.2, 5.0, 3.2), 90)
	await breath(600)
	drips(frame.origin + Vector3(-0.8, 14.0, -0.5), frame.origin + Vector3(0.9, 14.0, 0.8), frame.origin.y + 0.42, 7)


## Three strands of lights wound in the hollow, a lamp that goes up with them, swallows in the crown.
func sleepers() -> void:
	step = "lueurs"
	sap = skins.own("lucioles")
	var list := []
	for i in 330:
		var k := i / 330.0
		var a := k * TAU * 7.0 + (i % 3) * TAU / 3.0
		var r := lerpf(2.7, 2.1, k) + rng.randfn() * 0.22
		list.append([frame.origin + Vector3(0.35 + cos(a) * r, 0.7 + k * (HOLLOW + 6.0), sin(a) * r), Color(rng.randf(), 0.10 + 0.25 * rng.randf(), k, rng.randf_range(0.07, 0.15))])
	sparks(list, sap, 160.0)
	sap.set_shader_parameter("lit", 0.0)
	await breath()
	torch = lamp(frame.origin + Vector3(0.35, 1.0, 0), Color(1.0, 0.83, 0.42), 0.0, 13.0)
	lamps.pop_back()
	for y: float in [2.6, 11.0, 20.0, 29.0, 37.0]:
		wood_glow.append([lamp(frame.origin + Vector3(0.35, y, 0), Color(1.0, 0.72, 0.34), 0.0, 11.0), y / (HOLLOW + 6.0)])
		lamps.pop_back()
	music = Music.new(host, frame.origin + Vector3(0.3, 2.5, 0.2))
	await breath()
	var homes := []
	for i in 44:
		homes.append(Transform3D(Basis(), frame.origin + Vector3(0, HOLLOW + 4.0, 0)))
	birds = Flock.new(self, "bird", homes, 420.0)
	birds.circle(frame.origin + Vector3(0, HOLLOW + 4.0, 0), frame.origin + Vector3(0, 74.0, 0), Vector2(26.0, 58.0), Vector2(-8.0, 26.0))
	birds.set_all({"perched": 0.0, "span": 60.0, "leave": 6.0, "speed": 13.0, "beat": 7.0,
		"coat_a": Vector3(0.05, 0.07, 0.12), "coat_b": Vector3(0.07, 0.08, 0.10), "coat_c": Vector3(0.10, 0.06, 0.05)})


# ---------------------------------------------------------------- what one does there

func touch(game) -> void:
	if rise >= 0.0 or sap == null:
		return
	rise = 0.0
	note = 0
	game.sfx("step_water", spots.get("source", here([0.3, 0.6, 0.2])), 0.0)
	game.sfx("trunk_creak", frame.origin + Vector3(0, 6, 0), 4.0)
	game.notify("L’eau est tiède. Quelque chose, très haut, a bougé.")


func update(camera: Camera3D, delta: float) -> void:
	super(camera, delta)
	if sap == null:
		return
	if birds:
		birds.update(delta)
	# Once awake, the hollow keeps its lights every night, and the wood glows a little.
	var night: float = awake * smoothstep(0.25, 0.8, world.light.night)
	var before := rise
	var k := 0.0
	var fade := 0.0
	if rise >= 0.0:
		rise += delta
		k = clampf(rise / CLIMB, 0.0, 1.0)
		fade = 1.0 - smoothstep(CLIMB + 38.0, CLIMB + 52.0, rise)
	var lit := maxf(minf(k, fade), night)
	sap.set_shader_parameter("lit", lit)
	for e in wood_glow:
		e[0].light_energy = 0.95 * smoothstep(e[1] - 0.02, e[1] + 0.16, lit) * lerpf(0.35, 1.0, world.light.night) * (0.9 + 0.2 * flicker.get_noise_1d(age * 0.9 + e[1] * 70.0))
	if rise < 0.0:
		return
	torch.position.y = frame.origin.y + 1.0 + k * (HOLLOW + 4.0)
	torch.light_energy = 3.4 * smoothstep(0.0, 0.05, k) * (1.0 - smoothstep(CLIMB + 1.0, CLIMB + 6.0, rise))
	if note < NOTES.size() and k * NOTES.size() >= note:
		music.voices.map(func(v): v.position.y = torch.position.y)
		music.place.y = torch.position.y
		music.pluck(NOTES[note], -3.0, 0.5)
		if note % 3 == 0:
			music.pluck(NOTES[note] - 12, -6.0, 0.5)
		note += 1
	if before < CLIMB and rise >= CLIMB:
		birds.go()
		say("wing_flap", frame.origin + Vector3(0, 40, 0), 4.0)
		say("trunk_creak", frame.origin + Vector3(0, 30, 0), 3.0)
	if before < CLIMB + 5.0 and rise >= CLIMB + 5.0:
		awake = 1.0
		gift("lueur", "L’Arbre-mère veille : ses lueurs se verront de toute la vallée", 80)
	if rise > CLIMB + 52.0:
		rise = -1.0
