extends "res://friches/sites/wilds/kit.gd"
## Les Tunnels de verre: rows of growers' greenhouses drowned to the calf, torn film full of light;
## the rows of the middle were trampled flat by something large. On the potting table is left one packet of
## seeds without a name: whoever sows it sees what it was, from one end of the row to the other.
## Drawn by outputs/Blender/friches/wilds_tunnels.py.

const Music := preload("res://friches/sites/wilds/music.gd")
const AXIS := 27.4                # z of the row
const LEVEL := 0.41
const GROW := 16.0                # seconds
const SONG := [0, 2, 4, 7, 9, 12, 14, 16, 19, 21, 24, 21, 19, 16, 19, 24]      # semitones

var lilies: ShaderMaterial
var flies: ShaderMaterial
var torch: OmniLight3D
var music
var grown := 0.0
var sown := -1.0                  # seconds since then
var note := 0


func plan() -> void:
	super()
	if sheet.is_empty():
		return
	acts.append({"at": here([29.6, 1.0, 26.6]), "text": "Semer la dernière graine", "do": sow, "reach": 2.7})


func build() -> void:
	await furnish()
	var o := frame.origin
	# Warm vapour kept by the rows that still stand.
	for z in [-23.0, 23.0]:
		mist(o + Vector3(0, 1.8, z), Vector3(66, 4.4, 18), 0.008, Color(0.90, 1.0, 0.84))
		await breath(600)
		motes(o + Vector3(0, 1.7, z), Vector3(30, 1.4, 7), 110, Color(0.96, 1.0, 0.76))
	mist(o + Vector3(0, 0.8, 0), Vector3(60, 2.6, 26), 0.006, Color(0.95, 1.0, 0.94), RenderingServer.FOG_VOLUME_SHAPE_ELLIPSOID)
	await breath(600)
	drips(o + Vector3(-28.0, 11.0, 4.0), o + Vector3(-25.0, 11.0, 5.0), o.y + 0.4, 10)
	await breath()
	step = "nénuphars"
	var places := []
	for i in 700:
		if i % 40 == 0:
			await breath(1500)
		var p := Vector3(rng.randf_range(-31.0, 27.5), LEVEL, AXIS + rng.randf_range(-3.1, 3.1))
		if places.all(func(q): return q[0].distance_to(p) > 1.25):
			places.append([p, clampf((28.0 - p.x) / 60.0, 0.0, 1.0)])
	await breath(300)
	lilies = await water_lilies(places, 70.0)
	await breath(300)
	var list := []
	for i in 190:
		var x := rng.randf_range(-31.0, 28.0)
		list.append([here([x, rng.randf_range(0.6, 2.9), AXIS + rng.randf_range(-2.8, 2.8)]), Color(rng.randf(), rng.randf_range(0.15, 0.6), clampf((28.0 - x) / 60.0, 0.0, 1.0), rng.randf_range(0.06, 0.12))])
	flies = skins.own("lucioles")
	await breath(600)
	sparks(list, flies, 200.0)
	await breath(600)
	torch = lamp(here([28.0, 1.4, AXIS]), Color(0.98, 0.80, 0.42), 0.0, 10.0)
	lamps.pop_back()
	music = Music.new(host, here([20.0, 1.6, AXIS]))
	grown = 1.0 if the_game() == null or kept().has("semis") else 0.0
	paint()


func paint() -> void:
	if lilies:
		lilies.set_shader_parameter("grown", grown)
	var night: float = world.light.night
	flies.set_shader_parameter("lit", grown * (maxf(smoothstep(0.3, 0.8, night), 1.0 - smoothstep(GROW + 6.0, GROW + 24.0, sown) if sown >= 0.0 else 0.0)))


func sow(game) -> void:
	if sown >= 0.0 or lilies == null:
		return
	if kept().has("semis"):
		game.notify("Le sachet est vide. Quelqu’un a dessiné un nénuphar dessus.")
		return
	sown = 0.0
	note = 0
	grown = 0.0
	game.sfx("step_water", acts[0].at, 0.0)
	game.notify("Pas de nom sur le sachet. On verra bien.")


func update(camera: Camera3D, delta: float) -> void:
	super(camera, delta)
	if flies == null:
		return
	if sown >= 0.0:
		sown += delta
		grown = clampf((sown - 1.2) / GROW, 0.0, 1.0)
		torch.position.x = frame.origin.x + 28.0 - 60.0 * grown
		torch.light_energy = 2.4 * smoothstep(0.0, 0.04, grown) * (1.0 - smoothstep(GROW, GROW + 4.0, sown))
		if note < SONG.size() and grown * SONG.size() > note:
			music.place.x = torch.position.x
			music.voices.map(func(v): v.position.x = torch.position.x if not v.playing else v.position.x)
			music.pluck(SONG[note], -1.0)
			if note % 4 == 2:
				say("frog", torch.position, -3.0)
			note += 1
		if sown > GROW + 26.0:
			sown = -1.0
		if grown >= 1.0:
			gift("semis", "Ce n’était pas une tomate", 60)
	paint()
