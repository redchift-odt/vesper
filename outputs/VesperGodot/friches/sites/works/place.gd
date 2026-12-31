extends "res://friches/sites/site.gd"
## Base of the places of the port, the steelworks and the high moors: loads the models of
## models/works/ on a worker thread, sets them up a few milliseconds at a time, and turns their marks
## (climbable walls, grapple points, gardens) into what the game reads.

const FOLDER := "res://friches/models/works/"
const Skins := preload("res://friches/sites/works/skins.gd")
const Plants := preload("res://friches/sites/works/plants.gd")
const ITEMS := {"herb": "herbe_soin", "mushroom": "champignon_bleu", "copper": "cuivre_rouille", "crystal": "cristal_eau", "honey": "miel_sauvage"}
const WEEDS := {
	"azur": ["marram0", "fern1", "marram2", "heliophila0", "hogweed1", "gazania0"],
	"fonderies": ["fern0", "hogweed2", "fern2", "nettle1", "daisy0", "amaranth1"],
	"beffroi": ["heather0", "fern1", "heather2", "marram1", "gorse0", "daisy1"],
}
const FARAWAY := 520.0             # sites.gd hides a place beyond this, past its radius

var skins                         # materials shared by all these places
var silhouette: Node3D            # kept while the place is too far to be built
var hung: Array = []              # greenery asked for by the models, planted at the end of build()
var tick := 0.0
var glows: Array = []             # [light, energy]: daylight bounced inside the rooms
var lamps: Array = []             # [light, energy]: small flames, stronger once it is dark
var basins: Array = []            # {center, radius, level}: water above the sea, read as `pools`
var drifts := FastNoiseLite.new()
var waters: Array = []               # own copies of the world's water (pool())
var trace := false
var slices := PackedFloat32Array()   # length of every slice of build(), in ms (read by works_check.gd)


## Same as in site.gd, but remembers how long each slice held the game.
func breath() -> void:
	if quick:
		return
	var spent := Time.get_ticks_usec() - clock
	if trace and spent > 4000:
		print("  %.1f ms " % (spent / 1000.0), get_stack().slice(1, 4).map(func(s: Dictionary) -> String: return "%s:%d" % [s.function, s.line]))
	if spent > BUDGET:
		slices.append(spent / 1000.0)
		await world.get_tree().process_frame
		clock = Time.get_ticks_usec()



func _get(property: StringName) -> Variant:
	return basins if property == &"pools" else null


func begin(owner, data: Dictionary) -> void:
	super(owner, data)
	drifts.frequency = 0.11
	skins = Skins.of(owner)


## Loads a model without holding the game: Resource with metadata cells, solids, climb, anchors...
func fetch(name: String) -> Resource:
	var path := FOLDER + name + ".res"
	if skins.models.has(name):
		return skins.models[name]
	if quick:
		skins.models[name] = load(path)
	else:
		ResourceLoader.load_threaded_request(path, "", false)
		while ResourceLoader.load_threaded_get_status(path) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			await world.get_tree().process_frame
		clock = Time.get_ticks_usec()
		skins.models[name] = ResourceLoader.load_threaded_get(path)
	return skins.models[name]


## Shows a model with its collisions, and hands its marks to the game.
## options: paint (Color), moss, rust (0..1), solid (bool), plants (bool), marks (bool), shadow (bool)
func piece(name: String, frame: Transform3D, options := {}) -> Resource:
	var m: Resource = await fetch(name)
	if not quick:
		await skins.ready()
	for c in m.get_meta("cells"):
		show_cell(c, frame, options)
		await breath()
	if options.get("solid", true):
		for faces: PackedVector3Array in m.get_meta("solids"):
			hull(faces, frame)
			await breath()
	if options.get("marks", true):
		marks(m, frame)
	if options.get("plants", true):
		hung.append([m, frame])
	return m


func show_cell(c: Dictionary, frame: Transform3D, options: Dictionary) -> MeshInstance3D:
	var mesh: ArrayMesh = c.mesh
	var node := MeshInstance3D.new()
	node.mesh = mesh
	for s in mesh.get_surface_count():
		node.set_surface_override_material(s, skins.material(mesh.surface_get_name(s)))
	node.transform = frame
	node.set_instance_shader_parameter("paint", options.get("paint", Color(0.62, 0.60, 0.54)))
	node.set_instance_shader_parameter("mossy", options.get("moss", 0.8))
	node.set_instance_shader_parameter("rusty", options.get("rust", 0.5))
	node.set_instance_shader_parameter("seed", options.get("seed", fposmod(frame.origin.x * 0.137 + frame.origin.z * 0.071, 7.0)))
	var reach: float = options.get("reach", c.reach)
	if reach > 0.0:
		node.visibility_range_end = reach
		node.visibility_range_end_margin = reach * 0.12
		node.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
		node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	if not options.get("shadow", true) or c.reach > 200.0:
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	host.add_child(node)
	return node


## Frame saved by the generator with a model that has its own lie of the land (works_lib.Frame).
func stand(m: Resource) -> Transform3D:
	var f: Dictionary = m.get_meta("frame")
	return Transform3D(Basis(f.x, f.y, f.z), f.o + Vector3(place.at.x, 0, place.at.y))


## Models whose heights are already those of the map, drawn around the centre of the place.
func origin() -> Transform3D:
	return Transform3D(Basis(), Vector3(place.at.x, 0, place.at.y))


func marks(m: Resource, frame: Transform3D) -> void:
	for g in m.get_meta("gather", []):
		gather.append({"kind": g.kind, "item": ITEMS[g.kind], "at": frame * g.p})
	for q: Array in m.get_meta("foot", []):
		var box := frame * AABB(Vector3(q[0], 0, q[1]), Vector3(q[2], 0.1, q[3]))
		footprints.append(Rect2(box.position.x, box.position.z, box.size.x, box.size.z))
	for g in m.get_meta("glows", []):
		var light := lamp(frame * g.p, Color(g.c.x, g.c.y, g.c.z), g.e, g.l)
		light.light_specular = 0.1
		light.omni_attenuation = 0.45
		lamps.pop_back()
		glows.append([light, g.e])
	for a: Vector3 in m.get_meta("anchors", []):
		anchors.append(frame * a)
	for c in m.get_meta("climb", []):
		if c.look == "green":
			continue
		climb_walls.append({"center": frame * c.c, "normal": (frame.basis * c.n).normalized(), "side": (frame.basis * c.s).normalized(),
			"half_w": c.hw, "half_h": c.hh * absf((frame.basis * c.n.cross(c.s)).normalized().y), "ivy": c.look == "ivy"})


## A named point of a model, in the world.
func spot_of(m: Resource, frame: Transform3D, name: String) -> Vector3:
	return frame * (m.get_meta("spots")[name] as Vector3)


## Models of which only copies are shown (containers, wagons, benches): one draw per cell.
func repeat(name: String, frames: Array, options := {}) -> void:
	for f in frames:
		await piece(name, f, options)


## Plants everything the models asked for, a few at a time, then shows it.
func green() -> void:
	var flora = world.flora
	if not flora.has_method("add"):          # preview without plants
		hung.clear()
		return
	var plants = Plants.new(flora)
	plants.take()
	for h in hung:
		var m: Resource = h[0]
		var f: Transform3D = h[1]
		for c in m.get_meta("curtains", []):
			var p: Vector3 = f * c.p
			if p.y > atlas.height(p.x, p.z) + 1.0 and p.y > atlas.WATER + 0.8:
				flora.curtain(p, (f.basis * c.n).normalized(), c.w, c.l)
			plants.take()
			await breath()
		for s in m.get_meta("strands", []):
			var p: Vector3 = f * s.p
			var room := p.y - maxf(atlas.height(p.x, p.z), atlas.WATER) - 0.2
			if room > 0.8:
				flora.strand(p, minf(s.l, room), (f.basis * s.n).normalized())
				plants.take()
			await breath()
		for g in m.get_meta("meadows", []):
			meadow(f * g.p, g.hx, g.hz, f.basis, g.r)
			plants.take()
			await breath()
		for g in m.get_meta("gardens", []):
			flora.roof_garden(f * g.p, g.hx, g.hz, f.basis, g.r)
			plants.take()
			await breath()
		for b in m.get_meta("bushes", []):
			flora.bush(f * b.p, b.s)
			plants.take()
		var done := 0
		for t in m.get_meta("tufts", []):
			flora.add("roof_grass", flora.upright(f * t.p, t.s))
			done += 1
			if done % 60 == 0:
				plants.take()
				await breath()
		for t in m.get_meta("blooms", []):
			if int(flora.under_count.get(t.k, 0)) > 0:
				flora.add(flora.plant(t.k), flora.upright(f * t.p, t.s))
			done += 1
			if done % 60 == 0:
				plants.take()
				await breath()
		for c in m.get_meta("clumps", []):
			var n: Vector3 = (f.basis * c.n).normalized()
			var side := (Vector3.UP if absf(n.y) < 0.95 else Vector3.RIGHT).cross(n).normalized()
			flora.patch(["dense0", "dense1", "loose0", "loose1", "clump"][rng.randi() % 5], f * c.p, Basis(side, n.cross(side), n), c.s, 0.6)
			done += 1
			if done % 60 == 0:
				plants.take()
				await breath()
		plants.take()
		for t in m.get_meta("trees", []):
			flora.tree(f * t.p, t.s, false, t.s >= 0.95)
			plants.take()
			await breath()
		for c in m.get_meta("climb", []):
			if c.look == "ivy" or c.look == "green":
				var n: Vector3 = (f.basis * c.n).normalized()
				if c.r > 0.0:
					# Narrow strips that turn with the wall of a round tower.
					var strips := maxi(2, roundi(c.hw * 2.0 / 1.2))
					for i in strips:
						var turned := n.rotated(Vector3.UP, ((i + 0.5) / strips * 2.0 - 1.0) * c.hw / c.r)
						leaves(f * c.c + (turned - n) * c.r, turned, turned.cross(Vector3.UP), c.hw / strips + 0.1, c.hh)
				else:
					leaves(f * c.c, n, (f.basis * c.s).normalized(), c.hw, c.hh)
				plants.take()
				await breath()
	hung.clear()
	var sorted := []
	var job := WorkerThreadPool.add_task(func() -> void: sorted.append_array(plants.sort()))
	if not quick:
		while not WorkerThreadPool.is_task_completed(job):
			await world.get_tree().process_frame
		clock = Time.get_ticks_usec()
	WorkerThreadPool.wait_for_task_completion(job)
	for q in sorted:
		plants.show(q, host)
		await breath()


## Deep grass over a floor, in drifts, with weeds and bushes where the soil is thick.
func meadow(center: Vector3, half_x: float, half_z: float, frame: Basis, rich: float) -> void:
	var flora = world.flora
	var area := half_x * half_z * 4.0
	for i in roundi(area * 9.0 * rich):
		var p := center + frame * Vector3(rng.randf_range(-half_x, half_x), 0, rng.randf_range(-half_z, half_z))
		var soil := drifts.get_noise_2d(p.x, p.z) * 2.2 + rich * 0.55 - 0.4
		if soil < rng.randf_range(0.0, 0.2):
			continue
		flora.add("roof_grass", flora.upright(p, (0.55 + clampf(soil, 0.0, 1.0) * 1.35) * rng.randf_range(0.75, 1.3)))
	var weeds: Array = WEEDS.get(place.region, WEEDS.azur).filter(func(w: String) -> bool: return flora.kinds.has(w))
	for i in roundi(area * 0.7 * rich):
		var p := center + frame * Vector3(rng.randf_range(-half_x, half_x), -0.02, rng.randf_range(-half_z, half_z))
		var soil := drifts.get_noise_2d(p.x, p.z) * 2.2 + rich * 0.55 - 0.4
		if soil > 0.2:
			flora.add(weeds[int(clampf(drifts.get_noise_2d(p.z * 2.0, p.x * 2.0) * 0.9 + rng.randf(), 0.0, 0.999) * weeds.size())], flora.upright(p, rng.randf_range(0.8, 1.35)))
			if soil > 0.8 and rng.randf() < 0.07:
				flora.bush(p, rng.randf_range(0.5, 1.0))


## Daylight in the rooms follows the sky. Places that override this call super.
func update(_camera: Camera3D, _delta: float) -> void:
	var day: float = 1.0 - world.light.night
	# Water of another colour is a copy: what the world tells its own water every frame is passed on.
	if waters and _camera.global_position.distance_to(at(0, 0)) < place.radius + 260.0 and world.materials.has("water"):
		for m: ShaderMaterial in waters:
			for name in ["glass", "glass_size", "glass_view", "ripple", "steps"]:
				var told = world.materials.water.get_shader_parameter(name)
				if told != null:
					m.set_shader_parameter(name, told)
	for g in glows:
		g[0].light_energy = g[1] * (0.03 + 0.97 * day)
	for l in lamps:
		l[0].light_energy = l[1] * lerpf(1.6, 0.6, day)


## Leaves over a climbable wall; on a leaning wall the carpet is laid in short bands that follow it.
func leaves(center: Vector3, n: Vector3, side: Vector3, half_w: float, half_h: float) -> void:
	var up := n.cross(side).normalized()
	up *= signf(up.y)
	if absf(n.y) < 0.05:
		world.flora.ivy_carpet(center + n * 0.03 - Vector3.UP * 0.4, n, half_w * 2.0, half_h * 2.0 - 0.8)
		return
	var bands := maxi(1, roundi(half_h * 2.0 / 1.15))
	for i in bands:
		var c := center + up * ((i + 0.5) / bands * 2.0 - 1.0) * half_h
		world.flora.ivy_carpet(c + n * 0.05, Vector3(n.x, 0, n.z).normalized(), half_w * 2.0, half_h * 2.0 / bands)


# ---------------------------------------------------------------- scanned objects

func thing(name: String, frame: Transform3D, p := Vector3.ZERO, degrees := 0.0, solid := 0.0, reach := 90.0) -> Transform3D:
	var t := frame * Transform3D(Basis(Vector3.UP, deg_to_rad(degrees)), p)
	var node: MeshInstance3D = skins.props().put(host, name, t, 0.0, reach)
	node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	if solid > 0.0:
		var b: AABB = skins.props().box(name)
		self.solid(t * b.get_center(), t.basis, b.size * t.basis.get_scale() * Vector3(solid, 1.0, solid))
	return t


func frame_at(x: float, z: float, degrees := 0.0, up := 0.0) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, deg_to_rad(degrees)), at(x, z, up))


func lamp(p: Vector3, color: Color, energy: float, reach: float, shadow := false) -> OmniLight3D:
	var light := OmniLight3D.new()
	light.light_color = color
	light.light_energy = energy
	light.omni_range = reach
	light.omni_attenuation = 1.5
	light.shadow_enabled = shadow
	light.distance_fade_enabled = true
	light.distance_fade_begin = 60.0
	light.distance_fade_length = 20.0
	light.position = p
	host.add_child(light)
	lamps.append([light, energy])
	return light


# ---------------------------------------------------------------- water that is not the sea

## Still water at any height, with the material of the lake: it is only looked at and waded through (the
## hunter swims by atlas.WATER alone).  colors: {shallow, deep, weed, choppy}
func pool(center: Vector3, size: Vector2, turn := 0.0, colors := {}) -> MeshInstance3D:
	var plane := PlaneMesh.new()
	plane.size = size
	var node := MeshInstance3D.new()
	node.mesh = plane
	node.transform = Transform3D(Basis(Vector3.UP, turn), center)
	var m: ShaderMaterial = world.materials.get("water")
	if m == null:
		m = world.shader("water")
	if not colors.is_empty():
		m = m.duplicate()
		waters.append(m)
		for key in colors:
			m.set_shader_parameter(key, colors[key])
	node.material_override = m
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	host.add_child(node)
	return node


## Puddle in the deepest hollow found near a point. The level stays under the whole rim, so that the
## ground alone draws its outline; returns false where the ground has no hollow.
func puddle(x: float, z: float, size: float, search := 4.0) -> bool:
	var best := 0.05
	var where := Vector3.ZERO
	for i in 25:
		var c := at(x + (i % 5 - 2) * search * 0.5, z + (i / 5 - 2) * search * 0.5)
		var rim := INF
		for k in 16:
			var q := Vector2.from_angle(k * TAU / 16.0) * size * 0.5 / maxf(absf(cos(k * TAU / 16.0)), absf(sin(k * TAU / 16.0)))
			rim = minf(rim, atlas.height(c.x + q.x, c.z + q.y))
		if rim - c.y > best:
			best = rim - c.y
			where = Vector3(c.x, rim - 0.01, c.z)
	if best <= 0.05:
		return false
	pool(where, Vector2(size, size))
	return true


# ---------------------------------------------------------------- what one does there

const VOICES := "res://friches/sites/works/sfx/"
static var tapes := {}             # sounds already read
static var spare := {}             # memory of the previews, which have no saved game


## The game around the world; null in a preview.
func the_game():
	var g = world.get_parent()
	return g if g and g.has_method("sfx") else null


func say(sound: String, p: Vector3, loud := 0.0) -> void:
	var g = the_game()
	if g:
		g.sfx(sound, p, loud)


func tell(text: String, tone := "info") -> void:
	var g = the_game()
	if g:
		g.notify(text, tone)


## What the save remembers of this place: progress.plus.lieux[key].
func kept() -> Dictionary:
	var g = the_game()
	if g == null or g.get("progress") == null:
		return spare.get_or_add(key, {})
	return g.progress.plus.get_or_add("lieux", {}).get_or_add(key, {})


func keep(id: String, value: Variant) -> void:
	kept()[id] = value
	var g = the_game()
	if g and g.get("progress"):
		g.progress.save()


## 0 by day, 1 as soon as people light their lamps: well before the night of the sky.
func dusk() -> float:
	return smoothstep(0.0, 0.32, float(world.light.night))


## A small reward, the first time only.
func gift(id: String, text: String, shards: int) -> void:
	if kept().has(id):
		return
	var g = the_game()
	if g and g.get("progress"):
		g.progress.shards += shards
		g.sfx("relic")
		g.notify("%s · +%d éclats" % [text, shards], "good")
	keep(id, true)


## Reads a sound of sites/works/sfx, or of the game ("amb_fall-1"), once for all: call it from hear().
func tape(sound: String, loop := false) -> AudioStreamOggVorbis:
	var id := sound + (":loop" if loop else "")
	if not tapes.has(id):
		var path := VOICES + sound + ".ogg"
		if not FileAccess.file_exists(path):
			path = "res://friches/sfx/" + sound + ".ogg"
		if not FileAccess.file_exists(path):
			push_error("son absent : " + sound)
			tapes[id] = null
			return null
		var s := AudioStreamOggVorbis.load_from_file(path)
		s.loop = loop
		tapes[id] = s
	return tapes[id]


## Reads these sounds on a worker thread, before anybody needs them ("name", or "name:loop"). Call it from build().
func hear(sounds: Array) -> void:
	var wanted := sounds.filter(func(s: String) -> bool: return not tapes.has(s))
	if wanted.is_empty():
		return
	var job := WorkerThreadPool.add_task(func() -> void:
		for s: String in wanted:
			tape(s.get_slice(":", 0), s.ends_with(":loop")))
	if not quick:
		while not WorkerThreadPool.is_task_completed(job):
			await world.get_tree().process_frame
		clock = Time.get_ticks_usec()
	WorkerThreadPool.wait_for_task_completion(job)


## A voice of the place, heard as far as `reach`. Null in a preview; a loop is left to the caller to stop.
func voice(sound: String, p: Vector3, loud := 0.0, reach := 120.0, loop := false, pitch := 1.0) -> AudioStreamPlayer3D:
	var s := tape(sound, loop)
	if s == null or the_game() == null:
		return null
	var v := AudioStreamPlayer3D.new()
	v.stream = s
	v.unit_size = reach * 0.12
	v.max_distance = reach
	v.volume_db = loud
	v.pitch_scale = pitch
	if AudioServer.get_bus_index("FrichesWorld") >= 0:
		v.bus = "FrichesWorld"
	v.position = p
	host.add_child(v)
	v.play()
	if not loop:
		v.finished.connect(v.queue_free)
	return v


## The grass lies down round a point as something great goes by, seen or not (radius 0: it stands up again).
func stir(p: Vector3, radius: float) -> void:
	var flora = world.get("flora")
	if flora == null or not flora.get("materials") or not flora.materials.has("grass"):
		return
	flora.materials.grass.set_shader_parameter("beast", p)
	for name in ["grass", "flowers", "fern", "roof_grass", "reed"]:
		if flora.materials.has(name):
			flora.materials[name].set_shader_parameter("beast_radius", radius)
	for m: ShaderMaterial in flora.followers:
		m.set_shader_parameter("beast_radius", radius)


## Is a great beast here, or a hunt on? Some things wait until it is over.
func threatened(game, p: Vector3, reach := 70.0) -> bool:
	if game == null or not game.get("beasts"):
		return false
	if game.get("hunting"):
		return true
	for b in game.beasts:
		if is_instance_valid(b) and b.state != "dead" and not game.is_small(b) and b.global_position.distance_to(p) < reach:
			return true
	return false


## Birds perched at these points; call away() on what it returns to send them off, then feed "since" each frame.
func flock(perches: Array, heart: Vector3, tint: Color) -> MultiMeshInstance3D:
	var v := PackedVector3Array([Vector3(0, 0, 0.30), Vector3(0.06, 0.02, 0.05), Vector3(-0.06, 0.02, 0.05), Vector3(0, 0, -0.34),
		Vector3(0.05, 0.02, 0.12), Vector3(0.42, 0.03, 0.14), Vector3(0.44, 0.02, -0.02), Vector3(0.05, 0.01, -0.08), Vector3(0.88, 0.0, -0.10),
		Vector3(-0.05, 0.02, 0.12), Vector3(-0.42, 0.03, 0.14), Vector3(-0.44, 0.02, -0.02), Vector3(-0.05, 0.01, -0.08), Vector3(-0.88, 0.0, -0.10)])
	var data := []
	data.resize(Mesh.ARRAY_MAX)
	data[Mesh.ARRAY_VERTEX] = v
	var n := PackedVector3Array()
	n.resize(v.size())
	n.fill(Vector3.UP)
	data[Mesh.ARRAY_NORMAL] = n
	data[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 1, 3, 2, 4, 5, 7, 5, 6, 7, 5, 8, 6, 9, 12, 10, 10, 12, 11, 10, 11, 13])
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, data)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = mesh
	mm.instance_count = perches.size()
	for i in perches.size():
		mm.set_instance_transform(i, Transform3D(Basis(), perches[i]))
		mm.set_instance_custom_data(i, Color(rng.randf(), rng.randf(), rng.randf(), rng.randf()))
	var node := MultiMeshInstance3D.new()
	node.multimesh = mm
	var skin := ShaderMaterial.new()
	skin.shader = load("res://friches/sites/works/envol.gdshader")
	skin.set_shader_parameter("heart", heart)
	skin.set_shader_parameter("tint", tint)
	node.material_override = skin
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	node.custom_aabb = AABB(heart - Vector3(40, 20, 40), Vector3(80, 60, 80))
	node.visible = false
	host.add_child(node)
	return node


static var globe: ArrayMesh        # one lamp of bulbs()


## Small lamps in one draw: [place, radius, colour] each. Light them with the shader parameter "lit" (0..1).
func bulbs(list: Array, parent: Node3D = null, by_day := 0.12) -> MultiMeshInstance3D:
	if globe == null:
		var data := SphereMesh.new()
		data.radius = 1.0
		data.height = 2.0
		data.radial_segments = 14
		data.rings = 7
		var a := data.get_mesh_arrays()
		var n: int = a[Mesh.ARRAY_VERTEX].size()
		var uv2 := PackedVector2Array()
		uv2.resize(n)
		for c: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]:
			a[Mesh.ARRAY_VERTEX].append(Vector3(c.x - 0.5, c.y - 0.5, 0.0) * 2.0)
			a[Mesh.ARRAY_NORMAL].append(Vector3.BACK)
			a[Mesh.ARRAY_TEX_UV].append(c)
			uv2.append(Vector2(0, 1))
		a[Mesh.ARRAY_INDEX].append_array([n, n + 1, n + 2, n, n + 2, n + 3])
		a[Mesh.ARRAY_TEX_UV2] = uv2
		a[Mesh.ARRAY_TANGENT] = null
		globe = ArrayMesh.new()
		globe.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = globe
	mm.instance_count = list.size()
	var box := AABB(list[0][0], Vector3.ZERO)
	for i in list.size():
		var c: Color = list[i][2]
		mm.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * float(list[i][1])), list[i][0]))
		mm.set_instance_custom_data(i, Color(c.r, c.g, c.b, i / maxf(list.size() - 1.0, 1.0)))
		box = box.expand(list[i][0])
	var node := MultiMeshInstance3D.new()
	node.multimesh = mm
	var skin := ShaderMaterial.new()
	skin.shader = load("res://friches/sites/works/bulb.gdshader")
	skin.set_shader_parameter("by_day", by_day)
	node.material_override = skin
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	node.custom_aabb = box.grow(4.0)
	(parent if parent else host).add_child(node)
	return node


## Soft sprites (steam, petals, sparks): slow to prepare, so make them in begin(), while the game loads.
## how: amount, life, box (Vector3), way, spread, speed (Vector2), fall (Vector3), damp, size (Vector2),
## grow (Vector2), colors (three), glow (additive when above 0), quad, turn
func breathe(how: Dictionary) -> GPUParticles3D:
	var g := GPUParticles3D.new()
	g.amount = maxi(4, roundi(how.amount * (1.0 if int(world.quality) > 0 else 0.45)))
	g.lifetime = how.life
	g.emitting = false
	g.one_shot = how.get("once", false)
	g.explosiveness = how.get("burst", 0.0)
	g.local_coords = false
	g.visibility_aabb = AABB(Vector3.ONE * -float(how.get("room", 14.0)), Vector3.ONE * 2.0 * float(how.get("room", 14.0)))
	g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var m := ParticleProcessMaterial.new()
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	m.emission_box_extents = how.get("box", Vector3.ONE * 0.1)
	m.direction = how.get("way", Vector3.UP)
	m.spread = how.get("spread", 30.0)
	m.initial_velocity_min = how.speed.x
	m.initial_velocity_max = how.speed.y
	m.gravity = how.get("fall", Vector3.ZERO)
	m.damping_min = how.get("damp", 0.0) * 0.7
	m.damping_max = how.get("damp", 0.0)
	m.scale_min = how.get("size", Vector2.ONE).x
	m.scale_max = how.get("size", Vector2.ONE).y
	if how.has("swirl"):
		m.turbulence_enabled = true
		m.turbulence_noise_strength = 1.0 + float(how.swirl) * 2.0
		m.turbulence_noise_scale = 3.0
		m.turbulence_influence_min = 0.015 * float(how.swirl)       # more, and they stay where they were born
		m.turbulence_influence_max = 0.075 * float(how.swirl)
	if how.has("turn"):
		m.angle_min = -180.0
		m.angle_max = 180.0
		m.angular_velocity_min = -float(how.turn)
		m.angular_velocity_max = how.turn
	var kit = load("res://friches/camp.gd").new()
	if how.has("grow"):
		# A curve stops at 1: the size takes the rest.
		var top: float = maxf(how.grow.x, how.grow.y)
		m.scale_min *= top
		m.scale_max *= top
		m.scale_curve = kit.curve([Vector2(0, how.grow.x / top), Vector2(1, how.grow.y / top)])
	var ramp := Gradient.new()
	var n: int = how.colors.size()
	# Four colours: steam, thick as soon as it leaves the pipe.
	ramp.offsets = PackedFloat32Array([0.0, 0.4, 1.0]) if n == 3 else PackedFloat32Array([0.0, 0.04, 0.42, 1.0]) if n == 4 else PackedFloat32Array(range(n).map(func(i: int) -> float: return pow(i / float(n - 1), 1.25)))
	ramp.colors = PackedColorArray(how.colors)
	var shades := GradientTexture1D.new()
	shades.gradient = ramp
	m.color_ramp = shades
	if how.has("hues"):                        # each one takes its own colour
		var hues := Gradient.new()
		hues.offsets = PackedFloat32Array(range(how.hues.size()).map(func(i: int) -> float: return i / float(how.hues.size())))
		hues.colors = PackedColorArray(how.hues)
		hues.interpolation_mode = Gradient.GRADIENT_INTERPOLATE_CONSTANT
		var t := GradientTexture1D.new()
		t.gradient = hues
		m.color_initial_ramp = t
	g.process_material = m
	g.draw_pass_1 = kit.sprite(how.get("quad", 1.0), Color(1, 1, 1), how.get("glow", 0.0) > 0.0, how.get("glow", 0.0))
	if how.has("streak"):                      # sparks: drawn out along their flight
		g.transform_align = GPUParticles3D.TRANSFORM_ALIGN_Z_BILLBOARD_Y_TO_VELOCITY
		g.draw_pass_1.size = Vector2(how.quad * 0.55, how.quad * float(how.streak))
		g.draw_pass_1.material.billboard_mode = BaseMaterial3D.BILLBOARD_DISABLED
		g.draw_pass_1.material.cull_mode = BaseMaterial3D.CULL_DISABLED
	if how.has("grow"):                        # steam: its own shader, torn and lit
		var puff := ShaderMaterial.new()
		puff.shader = load("res://friches/sites/works/bouffee.gdshader")
		puff.set_shader_parameter("soft", clampf(float(how.quad) * 0.35, 0.2, 1.4))
		g.draw_pass_1.material = puff
	return g


# ---------------------------------------------------------------- horizon

## Silhouette for the horizon: a light model shown until the real one is there, then beyond its reach.
func outline(node: Node3D, name: String, frame: Transform3D, options := {}) -> void:
	silhouette = Node3D.new()
	node.add_child(silhouette)
	var m: Resource = load(FOLDER + name + ".res")
	for c in m.get_meta("cells"):
		var before := host
		host = silhouette
		var n := show_cell(c, frame, options)
		host = before
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		n.gi_mode = GeometryInstance3D.GI_MODE_DISABLED


## Last line of every build(): plants, then the silhouette only shows beyond the reach of the real thing.
func settle() -> void:
	await green()
	if silhouette:
		for n: GeometryInstance3D in silhouette.get_children():
			n.visibility_range_begin = FARAWAY + float(place.radius) - 12.0


func near(camera: Camera3D) -> float:
	return Vector2(camera.global_position.x, camera.global_position.z).distance_to(place.at)
