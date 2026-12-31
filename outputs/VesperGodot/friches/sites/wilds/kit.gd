extends "res://friches/sites/site.gd"
## Base of the places of Le Berceau and Les Serres. Each one is drawn by outputs/Blender/friches/
## wilds_<key>.py: meshes in models/wilds/<key>_*.res, and a plan (models/wilds/<key>.json) that says
## where one climbs, hooks, gathers and reads, and which lamps, fires, objects and plants to set.

const Skins := preload("res://friches/sites/wilds/skins.gd")
const FINDS := {
	"herb": ["herbe_soin", "herbe"], "mushroom": ["champignon_bleu", "champignon"], "copper": ["cuivre_rouille", "cuivre"],
	"crystal": ["cristal_eau", "cristal"], "honey": ["miel_sauvage", "ruche"],
}

const BLOCK := 16.0               # metres: the ground is cut like that by flora.gd

var skins
var sheet := {}                   # the plan drawn in Python, positions still in the frame of the place
var frame := Transform3D()        # origin on the ground of the centre
var lamps: Array = []             # [light, energy, kind, phase]
var pieces := {}                  # name -> MeshInstance3D
var flicker := FastNoiseLite.new()
var age := 0.0
var step := ""                    # what is being built, and how long each slice held the game: wilds_check.gd
var slices := []
var plants: Array = []            # what grows there, read apart (models/wilds/<key>_plants.json)
var reading := -1
var spare := {}                   # what kept() answers without a game
var pools: Array = []              # {center, radius, level}: where one wades and swims (world.water_at)


func begin(owner, data: Dictionary) -> void:
	super(owner, data)
	skins = Skins.of(owner)
	flicker.frequency = 1.7


func plan() -> void:
	var path := "res://friches/models/wilds/%s.json" % key
	if FileAccess.file_exists(path):
		sheet = JSON.parse_string(FileAccess.get_file_as_string(path))
	reading = WorkerThreadPool.add_task(read_plants, false, "plants")
	frame.origin = at(0, 0)
	for f in sheet.get("footprints", []):
		footprints.append(Rect2(place.at.x + f[0], place.at.y + f[1], f[2], f[3]))
	for c in sheet.get("clearings", []):
		clearings.append([Vector3(place.at.x + c[0], place.at.y + c[1], c[2]), c[3]])
	for w in sheet.get("climb", []):
		climb_walls.append({"center": here(w.center), "normal": v3(w.normal), "side": v3(w.side), "half_w": w.half_w, "half_h": w.half_h, "ivy": w.ivy})
	for t in sheet.get("trunks", []):
		climb_trunks.append({"base": here(t.base), "radius": t.radius, "height": t.height})
	for a in sheet.get("anchors", []):
		anchors.append(here(a))
	for g in sheet.get("gather", []):
		gather.append({"kind": g.kind, "item": FINDS[g.kind][0], "at": here(g.at)})
	for i in sheet.get("relics", []).size():
		var r: Dictionary = sheet.relics[i]
		relics.append({"id": "%s_%d" % [key, i], "at": here(r.at), "title": r.title, "text": r.text, "yaw": deg_to_rad(r.yaw)})
	for v in sheet.get("vistas", []):
		vistas.append({"at": here(v.at), "name": v.name})
	for l in sheet.get("lairs", []):
		lairs.append({"at": here(l.at), "radius": l.radius})
	for w in sheet.get("water", []):
		basins(w)
	for name in sheet.get("spots", {}):
		var s: Variant = sheet.spots[name]
		spots[name] = here(s) if s is Array else float(s)


## A sheet of water as the discs the engine knows: one when it is round, a grid of them when it is not.
func basins(w: Dictionary) -> void:
	var box := Rect2(w.points[0][0], w.points[0][2], 0, 0)
	for p in w.points:
		box = box.expand(Vector2(p[0], p[2]))
	var area := 0.0
	for i in range(0, w.tri.size(), 3):
		var a := v3(w.points[int(w.tri[i])])
		area += (v3(w.points[int(w.tri[i + 1])]) - a).cross(v3(w.points[int(w.tri[i + 2])]) - a).length() * 0.5
	var level: float = here(w.points[0]).y
	var long := maxf(box.size.x, box.size.y)
	var short := minf(box.size.x, box.size.y)
	if short > long * 0.8 and area < box.get_area() * 0.9:
		pools.append({"center": here([box.get_center().x, 0, box.get_center().y]), "radius": short * 0.5, "level": level})
		return
	var cell := clampf(short * 0.5, 1.0, 9.0)
	var n := Vector2i(ceili(box.size.x / cell), ceili(box.size.y / cell))
	for i in n.x:
		for j in n.y:
			var c := box.position + box.size * Vector2((i + 0.5) / n.x, (j + 0.5) / n.y)
			pools.append({"center": here([c.x, 0, c.y]), "radius": cell * 0.68, "level": level})


## The list of the plants, read on a worker thread while the rest is laid out.
func read_plants() -> void:
	var path := "res://friches/models/wilds/%s_plants.json" % key
	if FileAccess.file_exists(path):
		var list: Array = JSON.parse_string(FileAccess.get_file_as_string(path))
		# Block of ground by block of ground: the engine then draws the same plants of a block together.
		for i in list.size():
			list[i].block = Vector2i(floori((place.at.x + list[i].at[0]) / BLOCK), floori((place.at.y + list[i].at[2]) / BLOCK))
			list[i].rank = i
		list.sort_custom(func(a, b): return a.block < b.block if a.block != b.block else a.rank < b.rank)
		plants = list


func v3(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])


func here(a: Array) -> Vector3:
	return frame.origin + v3(a)


func build() -> void:
	await furnish()


## `room`: a small one starts a piece that cannot be cut on a new frame.
func breath(room := BUDGET) -> void:
	if quick:
		return
	var spent: int = Time.get_ticks_usec() - maxi(clock, skins.woke)
	if spent > room:
		slices.append([spent / 1000.0, step])
		await world.get_tree().process_frame
		clock = Time.get_ticks_usec()


## Everything of the plan, a few milliseconds at a time.
func furnish() -> void:
	clock = Time.get_ticks_usec()
	if not quick:
		step = "textures"
		await skins.ready(self)
		if skins.grain == null:
			# The first particles of all are prepared alone: most of ours look like them.
			await breath(300)
			step = "grains"
			var first := particles(frame.origin, 4, 1.0, 1.0)
			first.queue_free()
			await breath(300)
	for p in sheet.get("pieces", []):
		if not p.get("loose", false):
			await piece(p)
	await giants()
	await copies()
	for m in sheet.get("models", []):
		await model(m)
	for t in sheet.get("things", []):
		thing(t)
		await breath()
	for w in sheet.get("water", []):
		pool(w)
		await breath()
	for l in sheet.get("lamps", []):
		await breath()
		lamp(here(l.at), Color(l.color[0], l.color[1], l.color[2]), l.energy, l.reach, l.kind, l.shadow)
	for f in sheet.get("fires", []):
		await skins.fetch(Skins.PROPS + "gravat1.res", quick)
		await breath(300)
		await fire(here(f.at), f.width, f.height, f.bed)
		await breath()
	await finds()
	await breath()
	await green()


# ---------------------------------------------------------------- meshes

## A mesh of the place with its materials, its reach and its collisions.
func piece(p: Dictionary) -> MeshInstance3D:
	step = p.name
	var mesh: ArrayMesh = await skins.fetch(Skins.MODELS + p.name + ".res", quick)
	if mesh == null:
		return null
	await breath()
	var node := show_mesh(mesh, frame, p.get("reach", 0.0), p.get("shadow", true))
	node.name = p.name
	var paint: Array = p.get("paint", [0.62, 0.60, 0.54])
	node.set_instance_shader_parameter("paint", Color(paint[0], paint[1], paint[2]))
	node.set_instance_shader_parameter("mossy", p.get("moss", 1.0))
	node.set_instance_shader_parameter("seed", p.get("seed", fposmod(place.at.x * 0.137, 7.0)))
	if not p.get("gi", true):
		node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	if p.get("begin", 0.0) > 0.0:
		node.visibility_range_begin = p.begin
	pieces[String(p.name).trim_prefix(key + "_")] = node
	await solids(mesh, frame)
	return node


func show_mesh(mesh: ArrayMesh, f: Transform3D, reach := 0.0, shadow := true) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	for s in mesh.get_surface_count():
		var skin := mesh.surface_get_name(s)
		node.set_surface_override_material(s, skins.material(skin))
		if "bark" in skin:
			node.set_instance_shader_parameter("foot", f.origin.y)
	node.transform = f
	if reach > 0.0:
		node.visibility_range_end = reach
		node.visibility_range_end_margin = reach * 0.12
		node.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
		node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	if not shadow:
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	host.add_child(node)
	return node


func solids(mesh: Resource, f: Transform3D) -> void:
	step += " (murs)"
	for faces: PackedVector3Array in mesh.get_meta("solids", []):
		await breath()
		hull(faces, f)
	if mesh.has_meta("solid"):
		await breath()
		hull(mesh.get_meta("solid"), f)


func set_of(d: Dictionary) -> Transform3D:
	var b := Basis(Vector3.UP, deg_to_rad(d.yaw))
	var tilt: Array = d.get("tilt", [0.0, 0.0])
	b = b * Basis(Vector3.RIGHT, deg_to_rad(tilt[0])) * Basis(Vector3.BACK, deg_to_rad(tilt[1]))
	return Transform3D(b.scaled(Vector3.ONE * float(d.scale)), here(d.at))


## A model of the city or of the camp (models/props), with its own materials and collisions.
func model(d: Dictionary) -> void:
	step = d.name
	var mesh: ArrayMesh = await skins.fetch(Skins.PROPS + d.name + ".res", quick)
	if mesh == null:
		return
	await breath()
	var f := set_of(d)
	show_mesh(mesh, f, d.reach)
	if d.solid:
		await solids(mesh, f)


## A scanned object.
func thing(d: Dictionary) -> void:
	step = d.name
	var f := set_of(d)
	var b: AABB
	if String(d.name).begins_with("wilds/"):
		var mesh: ArrayMesh = skins.object(String(d.name).trim_prefix("wilds/"))
		if mesh == null:
			return
		put(mesh, f, null, d.reach).gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		b = mesh.get_aabb()
	else:
		var props = skins.props()
		props.put(host, d.name, f, 0.0, d.reach).gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		b = props.box(d.name)
	if d.solid > 0.0:
		solid(f * b.get_center(), f.basis, b.size * f.basis.get_scale() * Vector3(d.solid, 1.0, d.solid))


## Still water in a basin, a spring or a flooded house.
func pool(w: Dictionary) -> MeshInstance3D:
	var points := PackedVector3Array()
	for p in w.points:
		points.append(here(p))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	var normals := PackedVector3Array()
	normals.resize(points.size())
	normals.fill(Vector3.UP)
	arrays[Mesh.ARRAY_NORMAL] = normals
	var index := PackedInt32Array()
	for i in range(0, w.tri.size(), 3):
		# Written counter-clockwise from above; Godot's front faces turn the other way.
		index.append_array([int(w.tri[i]), int(w.tri[i + 2]), int(w.tri[i + 1])])
	arrays[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var node := put(mesh, Transform3D(), still_water(), 0.0, false)
	node.name = w.name
	node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	pieces[w.name] = node
	return node


func still_water() -> ShaderMaterial:
	if not skins.materials.has("still"):
		var m: ShaderMaterial = world.shader("water")
		m.set_shader_parameter("choppy", 0.03)
		m.set_shader_parameter("shallow", Color(0.60, 0.70, 0.52))
		m.set_shader_parameter("deep", Color(0.05, 0.10, 0.065))
		skins.materials.still = skins.mirror(m)
	return skins.materials.still


## The water of the world without its duckweed: hot springs, fountains.
func clear(m: ShaderMaterial) -> ShaderMaterial:
	if not skins.materials.has("clear"):
		var s := Shader.new()
		s.code = m.shader.code.replace("smoothstep(0.66, 0.76, raft)", "0.0")
		skins.materials.clear = s
	m.shader = skins.materials.clear
	return m


# ---------------------------------------------------------------- light and fire

func lamp(p: Vector3, color: Color, energy: float, reach: float, kind := "lantern", shadow := false) -> OmniLight3D:
	var light := OmniLight3D.new()
	light.light_color = color
	light.light_energy = energy
	light.omni_range = reach
	light.omni_attenuation = 1.5
	light.shadow_enabled = shadow
	light.distance_fade_enabled = true
	light.distance_fade_begin = 70.0
	light.distance_fade_length = 25.0
	light.position = p
	host.add_child(light)
	lamps.append([light, energy, kind, rng.randf() * 100.0])
	return light


func fire(p: Vector3, width: float, height: float, bed: float) -> void:
	step = "feu"
	flame(p, width, height, 2.3)
	flame(p + Vector3(0.13, -0.02, -0.1), width * 0.7, height * 0.68, 2.0)
	await breath(600)
	embers(p + Vector3(0, 0.04, 0), bed)
	lamp(p + Vector3(0, 0.6, 0), Color(1.0, 0.55, 0.25), 2.6, 9.0, "fire", world.quality >= 2)
	await breath(600)
	var sparks := particles(p + Vector3(0, 0.3, 0), 26, 2.6, 3.0)
	var m: ParticleProcessMaterial = sparks.process_material
	m.emission_sphere_radius = 0.28
	m.initial_velocity_min = 1.0
	m.initial_velocity_max = 2.2
	m.gravity = Vector3(0, 0.2, 0)
	m.turbulence_enabled = true
	m.turbulence_noise_strength = 1.5
	m.scale_min = 0.5
	m.color_ramp = ramp([Color(1.0, 0.8, 0.4, 1.0), Color(1.0, 0.45, 0.1, 1.0), Color(0.6, 0.1, 0.0, 0.0)])
	sparks.draw_pass_1 = sprite(0.035, 3.0, true)
	await breath(600)
	var smoke := particles(p + Vector3(0, 1.1, 0), 16, 7.0, 4.0)
	m = smoke.process_material
	m.emission_sphere_radius = 0.2
	m.spread = 8.0
	m.initial_velocity_min = 0.5
	m.initial_velocity_max = 0.8
	m.gravity = Vector3(0.12, 0.05, -0.05)
	m.scale_min = 0.7
	m.scale_max = 1.2
	m.scale_curve = curve([Vector2(0, 0.35), Vector2(1, 2.4)])
	m.color_ramp = ramp([Color(0.62, 0.62, 0.62, 0.0), Color(0.66, 0.66, 0.66, 0.13), Color(0.75, 0.75, 0.75, 0.0)])
	smoke.draw_pass_1 = sprite(1.1, 1.0, false)


func flame(p: Vector3, width: float, height: float, power: float) -> void:
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE
	quad.center_offset = Vector3(0, 0.5, 0)
	var m: ShaderMaterial = world.shader("fire")
	m.set_shader_parameter("weather", skins.weather())
	m.set_shader_parameter("power", power)
	m.set_shader_parameter("speed", rng.randf_range(0.85, 1.2))
	var node := put(quad, Transform3D(Basis.from_scale(Vector3(width, height, 1.0)), p), m, 140.0, false)
	node.extra_cull_margin = 1.0
	node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED


func embers(p: Vector3, radius: float) -> void:
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.05, 0.03, 0.025)
	m.roughness = 1.0
	m.emission_enabled = true
	m.emission = Color(1.0, 0.30, 0.06)
	m.emission_energy_multiplier = 2.4
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = load(Skins.PROPS + "gravat1.res")
	mm.instance_count = 22
	for i in 22:
		var a := rng.randf() * TAU
		var r := radius * sqrt(rng.randf())
		var b := Basis.from_euler(Vector3(rng.randf(), rng.randf() * TAU, rng.randf())).scaled(Vector3.ONE * rng.randf_range(0.18, 0.32))
		mm.set_instance_transform(i, Transform3D(b, p + Vector3(cos(a) * r, 0.04 * (1.0 - r / radius), sin(a) * r)))
	var node := MultiMeshInstance3D.new()
	node.multimesh = mm
	node.material_override = m
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.visibility_range_end = 60.0
	host.add_child(node)


func particles(p: Vector3, amount: int, life: float, spread: float, shared: ParticleProcessMaterial = null) -> GPUParticles3D:
	var g := GPUParticles3D.new()
	g.amount = maxi(4, amount / (1 if world.quality > 0 else 2))
	g.lifetime = life
	g.position = p
	g.preprocess = life
	g.visibility_aabb = AABB(Vector3(-spread, -spread, -spread), Vector3(2, 4, 2) * spread)
	var m := shared
	if m == null:
		m = ParticleProcessMaterial.new()
		m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
		m.direction = Vector3.UP
		m.spread = 25.0
		if skins.grain == null:
			skins.grain = m.duplicate()
			g.process_material = skins.grain
	g.process_material = m
	g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	g.visibility_range_end = 90.0
	host.add_child(g)
	return g


func curve(points: Array) -> CurveTexture:
	var c := Curve.new()
	c.max_value = 4.0
	for p in points:
		c.add_point(p)
	var t := CurveTexture.new()
	t.curve = c
	return t


func ramp(colors: Array) -> GradientTexture1D:
	var g := Gradient.new()
	g.offsets = PackedFloat32Array([0.0, 0.4, 1.0])
	g.colors = PackedColorArray(colors)
	var t := GradientTexture1D.new()
	t.gradient = g
	return t


## Soft round spot turned to the eye.
func sprite(size: float, power: float, additive: bool, color := Color.WHITE) -> QuadMesh:
	var grad := Gradient.new()
	grad.offsets = PackedFloat32Array([0.0, 0.5, 1.0])
	grad.colors = PackedColorArray([Color(1, 1, 1, 1), Color(1, 1, 1, 0.45), Color(1, 1, 1, 0)])
	var tex := GradientTexture2D.new()
	tex.gradient = grad
	tex.fill = GradientTexture2D.FILL_RADIAL
	tex.fill_from = Vector2(0.5, 0.5)
	tex.fill_to = Vector2(1.0, 0.5)
	var m := StandardMaterial3D.new()
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD if additive else BaseMaterial3D.BLEND_MODE_MIX
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED if additive else BaseMaterial3D.SHADING_MODE_PER_VERTEX
	m.vertex_color_use_as_albedo = true
	m.albedo_texture = tex
	m.albedo_color = Color(color.r * power, color.g * power, color.b * power)
	m.disable_receive_shadows = true
	var q := QuadMesh.new()
	q.size = Vector2(size, size)
	q.material = m
	return q


# ---------------------------------------------------------------- finds and plants

## Things to gather, keepsakes and cairns. The engine shows them when it knows how to; in a preview,
## they are set here so that the place is judged with them.
func finds() -> void:
	if world.has_method("site_ready"):
		return
	for g in gather:
		await show_find(FINDS[g.kind][1], Transform3D(Basis(Vector3.UP, rng.randf() * TAU), g.at), 65.0)
	for r in relics:
		await show_find("relique", Transform3D(Basis(Vector3.UP, r.yaw), r.at), 60.0)


func show_find(name: String, f: Transform3D, reach: float) -> void:
	var mesh: ArrayMesh = await skins.fetch(Skins.PROPS + name + ".res", quick)
	if mesh:
		show_mesh(mesh, f, reach, false)


## Hands the plants to the engine. Never waits between the first plant and flush().
func green() -> void:
	step = "plantes"
	var flora = world.flora
	var i := 0
	while not quick and not WorkerThreadPool.is_task_completed(reading):
		await world.get_tree().process_frame
		clock = Time.get_ticks_usec()
	WorkerThreadPool.wait_for_task_completion(reading)
	var list := plants
	while i < list.size():
		await breath(300)
		var since := Time.get_ticks_usec()
		while i < list.size():
			var spent := Time.get_ticks_usec() - since
			if not quick and (spent > BUDGET or spent > 1000 and list[i].block != list[i - 1].block):
				break
			plant(flora, list[i])
			i += 1
		flora.flush(host)
	for w in climb_walls:
		if w.ivy:
			await breath(1000)
			flora.ivy_carpet(w.center - Vector3.UP * 0.4, w.normal, w.half_w * 2.0, w.half_h * 2.0 - 0.8)
			flora.flush(host)


## What grows there, or a cousin when the flora does not know it.
func species(flora, name: String) -> String:
	const COUSINS := {"cattail": "hogweed", "lily": "empodium", "mushroom": "celandine", "daisy": "dandelion", "gazania": "celandine", "heather": "sorrel"}
	return name if flora.under_count.has(name) else COUSINS.get(name, "fern")


func plant(flora, p: Dictionary) -> void:
	if p.kind in ["set", "seed", "drift"] and not flora.has_method("plant"):
		return
	var o := here(p.at)
	match p.kind:
		"curtain":
			flora.curtain(o, v3(p.n), p.w, p.l)
		"strand":
			flora.strand(o, p.l, v3(p.n))
		"garden":
			flora.roof_garden(o, p.hx, p.hz, Basis(Vector3.UP, deg_to_rad(p.get("yaw", 0.0))), p.r)
		"bush":
			flora.bush(o, p.s)
		"tree":
			flora.tree(o, p.s, false, p.get("ground", true))
		"ivy":
			flora.wall_ivy(o, v3(p.n), p.w, p.h)
		"carpet":
			flora.ivy_carpet(o, v3(p.n), p.w, p.h)
		"trunk_ivy":
			flora.trunk_ivy(o, p.r, p.h)
		"seed":
			flora.seed_plant(species(flora, p.name), o.x, o.z, p.s)
		"set":
			var up := (Vector3.UP * 0.7 + v3(p.n) * 0.3).normalized()
			var turn := Quaternion(Vector3.UP, up)
			var f: Transform3D = flora.upright(o, p.s)
			flora.add(flora.plant(species(flora, p.name)), Transform3D(Basis(turn) * f.basis, o))
		"drift":
			flora.drift(species(flora, p.name), o.x, o.z, p.r, int(p.n), p.lo, p.hi)


# ---------------------------------------------------------------- every frame

func update(_camera: Camera3D, delta: float) -> void:
	age += delta
	var night: float = world.light.night
	var day := smoothstep(-0.02, 0.45, world.light.to_sun.y) * (1.0 - night)
	for l in lamps:
		var k := 1.0
		match l[2]:
			"lantern":
				k = lerpf(0.55, 1.5, night) * (0.93 + 0.14 * flicker.get_noise_1d(age + l[3]))
			"fire":
				k = lerpf(0.8, 1.35, night) * (0.86 + 0.5 * flicker.get_noise_1d(age * 3.1 + l[3]))
			"day":
				k = day
		l[0].light_energy = l[1] * k


# ---------------------------------------------------------------- what one does there

## The game around the world; null in a preview.
func the_game():
	var g = world.get_parent()
	return g if g and g.has_method("sfx") else null


func say(name: String, p: Vector3, loud := 0.0) -> void:
	var g = the_game()
	if g:
		g.sfx(name, p, loud)


func tell(text: String) -> void:
	var g = the_game()
	if g:
		g.notify(text)


## What the hunter's save remembers of this place.
func kept() -> Dictionary:
	var g = the_game()
	if g == null or g.get("progress") == null:
		return spare
	var all: Dictionary = g.progress.plus.get_or_add("wilds", {})
	return all.get_or_add(key, {})


func keep(id: String, value: Variant) -> void:
	kept()[id] = value
	var g = the_game()
	if g and g.get("progress"):
		g.progress.save()


## A small reward, the first time only.
func gift(id: String, text: String, shards := 40) -> void:
	if kept().has(id):
		return
	var g = the_game()
	if g and g.get("progress"):
		g.progress.shards += shards
		g.sfx("relic")
		g.notify("%s · +%d éclats" % [text, shards], "good")
	keep(id, true)


## A sound that goes on: water, wind in a sail. Its volume is left to the place.
func hum(sound: String, p: Vector3, far: float) -> AudioStreamPlayer3D:
	var path := "res://friches/sfx/%s-1.ogg" % sound
	if the_game() == null or not FileAccess.file_exists(path):
		return null
	var v := AudioStreamPlayer3D.new()
	var s := AudioStreamOggVorbis.load_from_file(path)
	s.loop = true
	v.stream = s
	v.unit_size = far * 0.12
	v.max_distance = far
	v.volume_db = -60.0
	if AudioServer.get_bus_index("FrichesWorld") >= 0:
		v.bus = "FrichesWorld"
	v.position = p
	host.add_child(v)
	v.play(rng.randf() * 3.0)
	return v


## Lights gathered in one draw, for lucioles.gdshader or cierge.gdshader: [place, custom Color] each.
func sparks(list: Array, skin: ShaderMaterial, reach := 0.0, parent: Node3D = null) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	var q := QuadMesh.new()
	q.size = Vector2.ONE
	q.material = skin
	mm.mesh = q
	mm.instance_count = list.size()
	var box := AABB(list[0][0], Vector3.ZERO)
	for i in list.size():
		mm.set_instance_transform(i, Transform3D(Basis(), list[i][0]))
		mm.set_instance_custom_data(i, list[i][1])
		box = box.expand(list[i][0])
	var n := MultiMeshInstance3D.new()
	n.multimesh = mm
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	n.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	n.custom_aabb = box.grow(3.0)
	n.visibility_range_end = reach
	(parent if parent else host).add_child(n)
	return n


## Lilies that open on order: [place in the frame, its turn 0..1] each. Drive `grown` of the returned skin.
func water_lilies(list: Array, reach: float) -> ShaderMaterial:
	var skin: ShaderMaterial
	for i in 3:
		await breath()
		var mesh: ArrayMesh = await skins.fetch(Skins.MODELS + "bassins_nenuphar%d.res" % i, quick)
		if mesh == null:
			return null
		if skin == null:
			skin = skins.material("nymphea").duplicate()
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		mm.mesh = mesh
		mm.instance_count = (list.size() + 2 - i) / 3
		for k in mm.instance_count:
			var l: Array = list[k * 3 + i]
			mm.set_instance_transform(k, Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * rng.randf_range(0.75, 1.10)), frame.origin + l[0]))
			mm.set_instance_custom_data(k, Color(l[1], 0, 0, 0))
		var n := MultiMeshInstance3D.new()
		n.multimesh = mm
		n.material_override = skin
		n.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		n.visibility_range_end = reach
		host.add_child(n)
	return skin


# ---------------------------------------------------------------- horizon

## Light silhouette kept for the horizon: shown alone until the place is built, then only beyond `reach`.
func outline(node: Node3D, name: String, reach: float) -> MeshInstance3D:
	var path := Skins.MODELS + name + ".res"
	if not ResourceLoader.exists(path):
		return null
	var mesh: ArrayMesh = load(path)
	var n := MeshInstance3D.new()
	n.mesh = mesh
	for s in mesh.get_surface_count():
		n.set_surface_override_material(s, skins.material(mesh.surface_get_name(s)))
	n.transform = frame
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	n.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	n.set_meta("begin", reach)
	node.add_child(n)
	return n


## Called at the end of build(): the silhouette steps back.
func yield_outline(n: MeshInstance3D) -> void:
	if n:
		n.visibility_range_begin = n.get_meta("begin")


## Great trunks of the forest stood by hand, crowned with the tufts of L'Arbre-mère.
func giants() -> void:
	var tips := []
	for g in sheet.get("giants", []):
		var mesh: ArrayMesh = await skins.fetch(Skins.MODELS + "futaie%d.res" % int(g.kind), quick)
		if mesh == null:
			return
		await breath()
		var b := Basis(Vector3.UP, deg_to_rad(g.yaw)).scaled(Vector3.ONE * float(g.scale))
		var f := Transform3D(b, here(g.at))
		show_mesh(mesh, f)
		await solids(mesh, f)
		for t in mesh.get_meta("tips", []):
			tips.append([f * Vector3(t[0], t[1], t[2]), t[3] * g.scale])
	if not tips.is_empty():
		await foliage("mere_houppe", tips, "leaf", 60.0, 30.0)


## Same model stood many times (orchard trees, hoops), one draw per model and per block of ground.
func copies(cut := 34.0) -> void:
	var cells := {}
	for c in sheet.get("copies", []):
		var f := set_of(c)
		var k := [c.name, floori(f.origin.x / cut), floori(f.origin.z / cut), c.reach]
		if not cells.has(k):
			cells[k] = []
		cells[k].append(f)
	for k in cells:
		var mesh: ArrayMesh = await skins.fetch(Skins.MODELS + k[0] + ".res", quick)
		if mesh == null:
			continue
		for s in mesh.get_surface_count():
			mesh.surface_set_material(s, skins.material(mesh.surface_get_name(s)))
		step = k[0]
		await breath()
		crowd(mesh, cells[k], null, k[3])
		for f in cells[k]:
			await solids(mesh, f)


# ---------------------------------------------------------------- air

## Pocket of mist that catches the sun (needs the volumetric fog of the higher settings).
func mist(center: Vector3, size: Vector3, density: float, color: Color, shape := RenderingServer.FOG_VOLUME_SHAPE_BOX) -> FogVolume:
	var v := FogVolume.new()
	v.shape = shape
	v.size = size
	v.position = center
	var m := FogMaterial.new()
	m.density = density
	m.albedo = color
	m.edge_fade = 0.25
	v.material = m
	host.add_child(v)
	return v


## Dust and pollen hanging in the light of a closed place.
func motes(center: Vector3, half: Vector3, amount: int, color := Color(1.0, 0.95, 0.75), size := 0.022) -> void:
	var g := particles(center, amount, 14.0, 1.0)
	g.visibility_aabb = AABB(-half - Vector3.ONE, half * 2.0 + Vector3.ONE * 2.0)
	var m: ParticleProcessMaterial = g.process_material
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	m.emission_box_extents = half
	m.spread = 180.0
	m.initial_velocity_min = 0.02
	m.initial_velocity_max = 0.10
	m.gravity = Vector3(0, -0.004, 0)
	m.turbulence_enabled = true
	m.turbulence_noise_strength = 0.12
	m.turbulence_noise_scale = 3.0
	m.color_ramp = ramp([Color(1, 1, 1, 0), Color(1, 1, 1, 0.8), Color(1, 1, 1, 0)])
	g.draw_pass_1 = sprite(size, 1.1, true, color)


## Drops falling from an edge (from `a` to `b`) to the height `floor_y`.
func drips(a: Vector3, b: Vector3, floor_y: float, amount: int) -> GPUParticles3D:
	var fall := maxf(0.2, (a.y + b.y) * 0.5 - floor_y)
	var life := sqrt(2.0 * fall / 9.8)
	var g := particles((a + b) * 0.5, amount, life, fall + 1.0)
	g.preprocess = 0.0
	var m: ParticleProcessMaterial = g.process_material
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	m.emission_box_extents = ((b - a) * 0.5).abs() + Vector3(0.03, 0.02, 0.03)
	m.spread = 0.0
	m.initial_velocity_min = 0.0
	m.initial_velocity_max = 0.0
	m.gravity = Vector3(0, -9.8, 0)
	var q := QuadMesh.new()
	q.size = Vector2(0.012, 0.11)
	var skin := StandardMaterial3D.new()
	skin.billboard_mode = BaseMaterial3D.BILLBOARD_FIXED_Y
	skin.billboard_keep_scale = true
	skin.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	skin.albedo_color = Color(0.78, 0.88, 0.90, 0.55)
	skin.roughness = 0.1
	q.material = skin
	g.draw_pass_1 = q
	return g


## Many copies of one mesh in a single draw.
func crowd(mesh: Mesh, frames: Array, material: Material, reach := 0.0, shadow := GeometryInstance3D.SHADOW_CASTING_SETTING_ON) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = mesh
	mm.instance_count = frames.size()
	for i in frames.size():
		mm.set_instance_transform(i, frames[i])
	var n := MultiMeshInstance3D.new()
	n.multimesh = mm
	n.material_override = material
	n.cast_shadow = shadow
	n.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	if reach > 0.0:
		n.visibility_range_end = reach
		n.visibility_range_end_margin = reach * 0.1
	host.add_child(n)
	return n


## Tufts of leaves at the tips of giant trees, drawn at two levels of detail.
## tips: [Vector3, scale]; `name`: models <name>0..2 and <name>0..2_loin; skin: a leaf of skins.gd
func foliage(name: String, tips: Array, skin: String, swap := 75.0, cut := 40.0) -> void:
	var cells := {}
	for t in tips:
		var k := Vector3i(floori(t[0].x / cut), 0, floori(t[0].z / cut))
		k.y = hash("%.1f%.1f" % [t[0].x, t[0].z]) % 3
		if not cells.has(k):
			cells[k] = []
		var b := Basis(Vector3.UP, rng.randf() * TAU) * Basis(Vector3.RIGHT, rng.randf_range(-0.16, 0.16))
		cells[k].append(Transform3D(b.scaled(Vector3.ONE * float(t[1])), t[0]))
	for i in 3:
		var close: ArrayMesh = await skins.fetch(Skins.MODELS + "%s%d.res" % [name, i], quick)
		var wide: ArrayMesh = await skins.fetch(Skins.MODELS + "%s%d_loin.res" % [name, i], quick)
		if close == null or wide == null:
			return
		close.surface_set_material(0, skins.leaf(skin, Vector2.ZERO, Vector2(swap, swap * 1.35)))
		if close.get_surface_count() > 1:
			close.surface_set_material(1, skins.material("bark"))
		for k in cells:
			if k.y != i:
				continue
			step = name
			await breath()
			crowd(close, cells[k], null, swap * 1.35 + cut, GeometryInstance3D.SHADOW_CASTING_SETTING_OFF)
			crowd(wide, cells[k], skins.leaf(skin, Vector2(swap, swap * 1.35)), 0.0, GeometryInstance3D.SHADOW_CASTING_SETTING_OFF)
			crowd(wide, cells[k], skins.shade(skin), 260.0, GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY)
