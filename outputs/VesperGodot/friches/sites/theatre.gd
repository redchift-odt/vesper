extends "res://friches/sites/wilds/kit.gd"
## Le Théâtre de verdure: rows of grass around a stage whose arch half fell. Every evening the footlights
## rekindle one after the other: they are fireflies. Somebody who knocks the three knocks gets the play:
## the wooden waves roll, the ship crosses, the paper moon rises with whoever sits on it.
## Drawn by outputs/Blender/friches/wilds_theatre.py.

const Music := preload("res://friches/sites/wilds/music.gd")
const RIGHT := Vector3(-0.70710678, 0, 0.70710678)      # of the audience
const FRONT := Vector3(-0.70710678, 0, -0.70710678)     # from the stage to the audience
const FLOOR := 1.15
const GRID := 10.9
const SHOW := 50.0                 # seconds
const TUNE := [0, 4, 7, 12, 11, 7, 4, 7, -3, 0, 4, 9, 7, 4, 0, 4, 5, 9, 12, 17, 16, 12, 9, 12, 7, 11, 14, 19, 17, 14, 11, 7,
	0, 4, 7, 16, 14, 12, 7, 4, 5, 9, 12, 14, 12, 9, 5, 2, 7, 11, 14, 17, 16, 14, 11, 7, 0, 7, 12, 16, 12, 7, 4, 0]      # a barcarolle of ours

var silhouette: MeshInstance3D
var waves: Array = []
var ship: MeshInstance3D
var moon: AnimatableBody3D
var ropes: Array = []
var flies: ShaderMaterial
var crowd_skin: ShaderMaterial    # the fireflies that take their seats
var seated := 0.0
var ramps: Array = []              # lights of the footlights
var halo: OmniLight3D             # of the paper moon
var glow := 0.0                    # how many footlights are lit, 0..1
var act := -1.0                    # seconds since the three knocks
var music
var note := 0
var beat := 0.0


func plan() -> void:
	super()
	if sheet.is_empty():
		return
	acts.append({"at": spots.coups, "text": "Frapper les trois coups", "do": knock, "reach": 2.6})


func far(node: Node3D) -> void:
	silhouette = outline(node, "theatre_loin", 260.0)


## Point of the stage: x to the right of the audience, z towards it.
func stage(x: float, y: float, z: float) -> Vector3:
	return frame.origin + RIGHT * x + Vector3.UP * y + FRONT * z


func build() -> void:
	await furnish()
	await machines()
	await fireflies()
	var o := frame.origin
	mist(stage(0, 4.6, -12.5), Vector3(14, 8, 14), 0.012, Color(1.0, 0.95, 0.85))
	await breath(600)
	motes(stage(0, 3.5, -11), Vector3(6, 2.6, 6), 90, Color(1.0, 0.94, 0.74))
	await breath(600)
	motes(o + Vector3.UP * 2.5, Vector3(9, 2.2, 9), 80)
	music = Music.new(host, stage(0, FLOOR + 1.0, -9.0))
	move(0.0)
	yield_outline(silhouette)


func machines() -> void:
	step = "machinerie"
	var b := Basis(RIGHT, Vector3.UP, FRONT)
	for i in 3:
		var m: ArrayMesh = await skins.fetch(Skins.MODELS + "theatre_vague%d.res" % i, quick)
		if m == null:
			return
		await breath()
		var p := stage(0, FLOOR + 0.02, [-11.9, -13.45, -14.95][i])
		var n := show_mesh(m, Transform3D(b, p), 140.0)
		waves.append([n, p])
		solid(p + Vector3.UP * 0.35, b, Vector3(10.4 - 0.4 * i, 0.7, 0.10))
	var hull_mesh: ArrayMesh = await skins.fetch(Skins.MODELS + "theatre_navire.res", quick)
	if hull_mesh:
		ship = show_mesh(hull_mesh, Transform3D(b, stage(0, 0, -14.2)), 140.0)
	var paper: ArrayMesh = await skins.fetch(Skins.MODELS + "theatre_lune.res", quick)
	if paper == null:
		return
	moon = AnimatableBody3D.new()
	moon.sync_to_physics = false
	moon.collision_layer = 1
	moon.collision_mask = 0
	host.add_child(moon)
	show_mesh(paper, Transform3D(), 260.0).reparent(moon, false)
	for d in [[Vector3(0.18, -0.90, 0), Vector3(1.0, 0.10, 0.46)], [Vector3(-0.98, 0, 0), Vector3(0.5, 1.3, 0.3)]]:
		var s := CollisionShape3D.new()
		s.shape = BoxShape3D.new()
		s.shape.size = d[1]
		s.position = d[0]
		moon.add_child(s)
	halo = lamp(Vector3(-0.1, 0.0, 0.75), Color(1.0, 0.74, 0.40), 0.0, 13.0)
	lamps.pop_back()
	halo.reparent(moon, false)
	var cord := CylinderMesh.new()
	cord.top_radius = 0.013
	cord.bottom_radius = 0.013
	cord.height = 1.0
	cord.radial_segments = 5
	cord.rings = 1
	var hemp := StandardMaterial3D.new()
	hemp.albedo_color = Color(0.42, 0.34, 0.22)
	hemp.roughness = 0.95
	cord.material = hemp
	for x in [-0.75, 0.42]:
		var n := put(cord, Transform3D(), null, 90.0)
		n.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		ropes.append([n, Vector3(x, sqrt(1.32 * 1.32 - x * x) + 0.06, 0)])


## A trio over each shell, the others in the grass and under the arch.
func fireflies() -> void:
	await breath(300)
	step = "lucioles"
	flies = skins.own("lucioles")
	var homes := []
	var shells: Array = sheet.get("footlights", [])
	for i in shells.size():
		var p := here(shells[i]) + FRONT * 0.10
		# From the wings to the middle, as somebody would do with a taper.
		var order: float = 0.55 * (1.0 - absf(i - (shells.size() - 1) * 0.5) / (shells.size() * 0.5)) + 0.03 * (i % 2)
		for k in 3:
			homes.append([p + Vector3(rng.randfn(), absf(rng.randfn()), rng.randfn()) * 0.05, 0.035 + 0.03 * k, order, 0.15 - 0.03 * k])
	for i in 170:
		var phi := rng.randf_range(-PI * 0.5, PI * 0.5)
		var r := rng.randf_range(3.0, 23.0)
		var row := clampf(floorf((r - 8.6) / 0.95) + 1.0, 0.0, 8.0) * 0.42
		if r > 18.7:
			row *= clampf((24.6 - r) / 5.9, 0.0, 1.0)
		homes.append([stage(sin(phi) * r, row + rng.randf_range(0.5, 1.9), cos(phi) * r), rng.randf_range(0.5, 1.3), rng.randf_range(0.45, 1.0), rng.randf_range(0.07, 0.11)])
	for i in 50:
		homes.append([stage(rng.randf_range(-7, 7), rng.randf_range(1.8, 8.0), rng.randf_range(-15, -8)), rng.randf_range(0.4, 1.0), rng.randf_range(0.5, 1.0), rng.randf_range(0.06, 0.10)])
	await breath(300)
	sparks(homes.map(func(h): return [h[0], Color(rng.randf(), h[1], h[2], h[3])]), flies, 420.0)
	# The audience: they come in by the passage and take the rows, two by two.
	await breath(300)
	crowd_skin = skins.own("lucioles")
	var seats := []
	for row in 8:
		var r := 8.95 + row * 0.95
		for i in int(r * 2.5 / 0.42):
			var phi := -1.25 + i * 0.42 / r
			if absf(phi) < 0.13 or rng.randf() < (0.30 if i % 5 < 4 else 0.85):
				continue
			seats.append([stage(sin(phi) * r, (row + 1) * 0.42 + rng.randf_range(0.42, 0.60), cos(phi) * r),
				Color(rng.randf(), 0.035, clampf(0.08 * row + 0.30 * absf(phi) + rng.randf() * 0.10, 0.0, 1.0), rng.randf_range(0.10, 0.15))])
	await breath(300)
	sparks(seats, crowd_skin, 160.0)
	crowd_skin.set_shader_parameter("lit", 0.0)
	for x in [-4.6, -1.6, 1.6, 4.6]:
		ramps.append([lamp(stage(x, FLOOR + 0.45, -7.75), Color(1.0, 0.86, 0.42), 0.0, 9.0), 1.0 - absf(x) / 6.0])
		lamps.pop_back()


# ---------------------------------------------------------------- what one does there

func knock(game) -> void:
	if act >= 0.0 or moon == null:
		return
	act = 0.0
	note = 0
	beat = 3.4
	var tree: SceneTree = world.get_tree()
	for i in 3:
		game.sfx("hit_hard", spots.coups, -3.0)
		game.shake(0.05)
		await tree.create_timer(0.62).timeout
	game.notify("La Mer, la Lune et le Retardataire")
	await tree.create_timer(SHOW - 6.0).timeout
	# The only applause a firefly knows.
	for i in 6:
		say("wing_flap", stage(rng.randf_range(-8, 8), 2.0, 11.0), -7.0)
		await tree.create_timer(0.4).timeout
	if kept().has("piece"):
		game.notify("Au dernier rang, quelque chose a battu des ailes.")
	else:
		gift("piece", "Salle comble. Deux cents lucioles, debout.", 60)


# ---------------------------------------------------------------- every frame

func move(delta: float) -> void:
	var b := Basis(RIGHT, Vector3.UP, FRONT)
	# Left alone the machinery only breathes with the wind.
	var force := smoothstep(2.0, 5.0, act) * (1.0 - smoothstep(SHOW - 5.0, SHOW, act)) if act >= 0.0 else 0.0
	for i in waves.size():
		var t := age * (0.9 + 0.13 * i) + i * 2.1
		var p: Vector3 = waves[i][1] + RIGHT * sin(t) * (0.03 + 0.50 * force) + Vector3.UP * (0.5 + 0.5 * cos(t * 2.0)) * 0.16 * force
		waves[i][0].transform = Transform3D(b.rotated(FRONT, sin(t + 0.6) * 0.03 * force), p)
	if ship:
		var way := smoothstep(7.0, 37.0, act) if act >= 0.0 else 0.0
		var under := sin(PI * clampf((act - 38.0) / 9.0, 0.0, 1.0)) if act >= 0.0 else 0.0
		var x := lerpf(-3.1, 4.4, way)
		if act > 42.5:
			x = -3.1
		var roll := sin(age * 1.3) * (0.02 + 0.10 * force)
		ship.transform = Transform3D(b.rotated(FRONT, roll), stage(x, FLOOR + 0.72 + 0.16 * force * sin(age * 1.3 + 1.0) - 4.2 * under, -14.2))
	if moon:
		var rise := smoothstep(9.0, 23.0, act) * (1.0 - smoothstep(37.0, SHOW, act)) if act >= 0.0 else 0.0
		var sway := sin(age * 0.62) * 0.05
		var at := stage(-1.7 + 1.9 * rise + sway, FLOOR + 1.86 + 5.0 * rise, -10.75)
		moon.transform = Transform3D(b.rotated(FRONT, sway * 0.35), at)
		for r in ropes:
			var low: Vector3 = moon.transform * r[1]
			var high := Vector3(low.x, frame.origin.y + GRID, low.z) + RIGHT * (at - low).dot(RIGHT) * 0.1
			var up := high - low
			var side := FRONT.cross(up.normalized()).normalized()
			r[0].transform = Transform3D(Basis(side, up, side.cross(up.normalized())), (low + high) * 0.5)


func update(camera: Camera3D, delta: float) -> void:
	super(camera, delta)
	if act >= 0.0:
		act += delta
		if act > SHOW:
			act = -1.0
		elif act > 3.0:
			beat -= delta
			if beat < 0.0 and act < SHOW - 4.0:
				beat += 0.27
				var tired := clampf((SHOW - 2.0 - act) / 8.0, 0.55, 1.0)
				if music:
					music.pluck(TUNE[note % TUNE.size()], -6.0 if note % 8 == 0 else -10.0, 0.86 + 0.14 * tired)
				beat += 0.27 * (1.0 / tired - 1.0)
				note += 1
	move(delta)
	var show := 1.0 if act > 1.4 else 0.0
	skins.glee = move_toward(skins.glee, show, delta * 0.4)
	glow = move_toward(glow, maxf(show, smoothstep(0.35, 0.75, world.light.night)), delta * (0.3 if show > 0.0 else 0.10))
	if flies:
		flies.set_shader_parameter("lit", glow)
	if crowd_skin:
		seated = move_toward(seated, 1.0 if act > 1.4 and act < SHOW - 0.5 else 0.0, delta * (0.13 if act > 0.0 else 0.35))
		# At the end they clap: all together, on and off.
		var clap := 1.0 if act < SHOW - 6.5 else 0.5 + 0.5 * sin(act * 11.0)
		crowd_skin.set_shader_parameter("lit", seated * clap)
	if halo:
		halo.light_energy = 2.6 * maxf(world.light.night, skins.glee * 0.6)
	for r in ramps:
		r[0].light_energy = 1.15 * smoothstep(0.0, 0.25, glow - 0.5 * r[1]) * (0.94 + 0.12 * flicker.get_noise_1d(age * 1.7 + r[1] * 40.0))
