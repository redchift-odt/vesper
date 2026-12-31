extends "res://friches/sites/refuge.gd"
## One of the small abandoned places along the paths: the coaching inn, the street of the lilacs, the school,
## the end of the tram line, the caravans. They borrow the matter, the windows, the tiles and the building
## steps of Le Refuge, a century older. Made by outputs/Blender/friches/chemin_*.py and laid out by
## chemin_plan.py; what is particular to a place stands in sites/<key>.gd.

const SHARED := "res://friches/models/chemins/"
const WRITINGS := "res://friches/tex/chemins/ecrits.webp"
const SOUNDS := "res://friches/sites/chemins/sons/"
## There is something to do in each of these places. Take a name off, and its gesture alone leaves the game.
const GESTURES := ["relais", "lilas", "ecole", "terminus", "roulottes"]
const DAWN := 6.6                 # hour at which what was lit goes out

var folder := ""
var moving := {}                   # name -> node: what the place sets in motion
var rest_pose := {}                # name -> its transform at rest
var cut := {}                      # plant -> the transforms it waits with, until settle()
var dormant := false               # the lanterns stay out until somebody wakes the place
var woken := -1.0                  # seconds since then, negative: asleep
var source := Vector3.ZERO         # where the light spreads from
var voices := {}                   # name -> player


func plan() -> void:
	folder = SHARED + key + "/"
	shift = origin()
	var text := FileAccess.get_file_as_string(folder + "plan.json")
	if text == "":
		push_error(key + " : plan.json absent")
		return
	doc = JSON.parse_string(text)
	for f in doc.footprints:           # x, z, yaw, width, depth, how far the middle is from the origin
		footprints.append(Transform2D(-f[2], Vector2(f[0] + shift.x, f[1] + shift.z)) * Rect2(-f[3] * 0.5, f[5] - f[4] * 0.5, f[3], f[4]))
	for c in doc.clearings:
		clearings.append([Vector3(c[0] + shift.x, c[1] + shift.z, c[2]), c[3]])
	for a in doc.anchors:
		anchors.append(vec(a))
	for w in doc.climb:
		climb_walls.append({"center": vec(w.p), "normal": People.vec(w.n), "side": People.vec(w.x), "half_w": w.w, "half_h": w.h})
	for m in marks_of("vue"):
		vistas.append({"at": m.at, "name": m.name})
	for m in marks_of("relique"):
		relics.append({"id": key + "_" + m.id, "at": m.at, "title": m.title, "text": m.text})
	for m in marks_of("recolte"):
		gather.append({"kind": m.sort, "item": m.item, "at": m.at})


## Where the models were made to stand: the ground at the centre of the place.
func origin() -> Vector3:
	return at(0, 0)


## What a century without anybody did to the walls.
func weathering() -> Dictionary:
	return {"age": 1.0, "level": shift.y - 0.95}


## The roofs and masts one steers by, while the place itself sleeps.
func far(node: Node3D) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_smooth_group(-1)
	for h in doc.get("skyline", []):    # x, y, z, yaw, width, depth, wall, top
		house(st, Transform3D(Basis(Vector3.UP, h[3]), vec(h)), h[4], h[5], h[6], h[7])
	st.generate_normals()
	var n := MeshInstance3D.new()
	n.mesh = st.commit()
	if n.mesh.get_surface_count() == 0:
		n.free()
		return
	var skin := StandardMaterial3D.new()
	skin.vertex_color_use_as_albedo = true
	skin.vertex_color_is_srgb = true
	skin.cull_mode = BaseMaterial3D.CULL_DISABLED
	skin.roughness = 0.95
	n.material_override = skin
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	n.visibility_range_begin = 500.0
	node.add_child(n)


func build() -> void:
	if doc.is_empty():
		return
	look = Look.new()
	look.folders = [folder, SHARED + "commun/", FOLDER]
	look.lamp_folder = "res://friches/tex/chemins/%s/" % key
	look.years = weathering()
	if world.has_meta("writings"):
		look.pictures.ecrits = world.get_meta("writings")
	else:
		look.more = {"ecrits": WRITINGS}
	look.setup(world)
	var names := {}
	for m in doc.moving:
		names[m[0]] = true
	for n in doc.get("loose", []):        # put together later by a script
		names[n] = true
	await raise(names, {})
	world.set_meta("writings", look.pictures.ecrits)
	for m in doc.moving:
		var f := Transform3D(Basis(Vector3.UP, m[4]), vec([m[1], m[2], m[3]]))
		var n := put(look.model(m[0]), f)
		n.layers = LAYER
		moving[m[0]] = n
		rest_pose[m[0]] = f
		await breath()
	await waters()
	await growth()
	lights = Lamps.new()
	lights.most = 4 if dormant else 2
	var list := []
	for l in doc.lamps:
		if l[4] == 1:
			list.append({"p": vec(l), "e": l[3], "inside": true})
	await lights.setup(host, list, world.quality, breath)
	if dormant:                        # its lanterns, too, follow the hunter once lit
		for l in doc.lamps:
			if l[4] == 0:
				lights.lamps.append({"p": vec(l), "e": l[3], "inside": false})
	await dress_up()


## What only this place has: called at the end of build().
func dress_up() -> void:
	pass


## Everything alive, asked from the plant engine of the world (the preview only knows a few of them).
func growth() -> void:
	var flora = world.flora
	var dice = flora.get("rng")
	if dice:
		var was: int = dice.state
		dice.seed = hash(key)              # always the same garden
		garden_dice = dice.state
		dice.state = was
	var knows: bool = "kinds" in flora
	for m in marks_of("pousse"):
		await tend(func() -> void:
			if knows:
				grow(m.what, m.at, m.s)
			else:
				flora.tree(m.at, m.s * 0.6))
	await tend(func() -> void:
		for m in marks_of("buisson"):
			flora.bush(m.at - Vector3(0, 0.05, 0), m.s))
	var vines: Array = doc.get("ivy", [])
	for i in range(0, vines.size(), 4):
		await tend(func() -> void:
			for v in vines.slice(i, i + 4):
				flora.wall_ivy(vec(v.p), People.vec(v.n), v.w, v.h))
	if not knows:
		return
	await tend(func() -> void:
		for m in marks_of("tapis"):
			flora.ivy_carpet(m.at, People.vec(m.n), m.w, m.h)
		for m in marks_of("rideau"):
			flora.curtain(m.at, People.vec(m.n), m.w, m.h))
	await tend(func() -> void:             # ivy lying on what does not move any more
		for m in marks_of("couverture"):
			var flat := Basis(Vector3.UP, m.yaw)
			for i in ceili(m.w * m.d * 1.3) + 2:
				var p: Vector3 = m.at + flat * Vector3(flora.rng.randf_range(-0.5, 0.5) * m.w, 0.02, flora.rng.randf_range(-0.5, 0.5) * m.d)
				flora.patch("dense%d" % (i % 2), p, flat * Basis(Vector3.UP, flora.rng.randf() * TAU) * Basis(Vector3.RIGHT, -PI * 0.5), flora.rng.randf_range(0.6, 0.9), 0.3))
	await tend(func() -> void:
		for m in marks_of("toit"):
			flora.roof_garden(m.at, m.w, m.d, Basis(Vector3.UP, m.yaw), m.rich))
	var drifts := {}
	for m in marks_of("semis"):
		if flora.under_count.has(m.what):
			drifts.get_or_add(m.what, []).append(m)
	for what in drifts:
		await tend(func() -> void:
			for m in drifts[what]:
				flora.drift(what, m.at.x, m.at.z, m.r, int(m.count), m.lo, m.hi))
	# Floors, steps, gutters: rooted exactly there, whatever stands around.
	var rooted := marks_of("brin")
	for i in range(0, rooted.size(), 60):
		await tend(func() -> void:
			for m in rooted.slice(i, i + 60):
				if flora.under_count.has(m.what):
					flora.add(flora.plant(m.what), Transform3D(Basis(Vector3.UP, flora.rng.randf() * TAU).scaled(Vector3.ONE * m.s), m.at - Vector3(0, 0.02, 0))))


	await settle()


## Plants a share of the garden, but keeps it in hand: one species is set down in one go, so it is drawn in one go.
func tend(job: Callable) -> void:
	var flora = world.flora
	if not "kinds" in flora:
		await super(job)
		return
	var was: int = flora.rng.state
	flora.rng.state = garden_dice
	job.call()
	garden_dice = flora.rng.state
	flora.rng.state = was
	for species in flora.kinds:
		var waiting: Array = flora.kinds[species].xforms
		if not waiting.is_empty():
			cut.get_or_add(species, []).append_array(waiting)
			waiting.clear()
	await breath()


func settle() -> void:
	var flora = world.flora
	for species in cut:
		flora.kinds[species].xforms.append_array(cut[species])
		flora.flush(host)
		await breath()
	cut.clear()


## The game itself, when there is one (not in the previews): to let a thing be heard.
func game():
	var g = world.get_parent()
	return g if g and g.has_method("sfx") else null


func update(camera: Camera3D, delta: float) -> void:
	if look == null or lights == null:
		return
	var sky = world.light
	night = float(sky.night) if sky and "night" in sky else 0.0
	var sun_height := float(sky.height) if sky and "height" in sky else 40.0
	lit = maxf(smoothstep(0.02, 0.4, night), 1.0 - smoothstep(4.0, 12.0, sun_height))
	if dormant:
		awaken(delta, sky)
	look.light_up(lit)
	lights.update(camera, delta, night, lit)
	move(delta, Time.get_ticks_msec() * 0.001)


## The wind in what hangs. t: seconds.
func move(_delta: float, _t: float) -> void:
	pass


# ---------------------------------------------------------------- gestures

func offers() -> bool:
	return key in GESTURES


func spot(name: String) -> Vector3:
	for m in marks_of("geste"):
		if m.name == name:
			return m.at
	return Vector3.INF


## Lights the lanterns of a sleeping place, from a point outwards, until dawn.
func wake(from: Vector3) -> void:
	source = from
	woken = 0.0


func awaken(delta: float, sky) -> void:
	if woken < 0.0:
		lit = 0.0
		return
	woken += delta
	if woken < 9.0:
		look.sweep(source, woken * 5.0)
	elif woken - delta < 9.0:
		look.sweep(source, -1.0)
	var hour := float(sky.hour) if sky and "hour" in sky else 0.0
	if woken > 20.0 and hour > DAWN and hour < DAWN + 1.0:
		lit *= 1.0 - smoothstep(DAWN, DAWN + 0.25, hour)
		if lit <= 0.001:
			woken = -1.0


## A sound of this place's own. loop: goes on until hush().
func voice(name: String, at: Vector3, db := 0.0, reach := 9.0, loop := false) -> AudioStreamPlayer3D:
	var p: AudioStreamPlayer3D = voices.get(name)
	if p == null:
		var stream := AudioStreamOggVorbis.load_from_file(SOUNDS + name + ".ogg")
		if stream == null:
			return null
		stream.loop = loop
		p = AudioStreamPlayer3D.new()
		p.stream = stream
		p.unit_size = reach
		p.max_distance = reach * 14.0
		p.attenuation_filter_cutoff_hz = 9000.0
		if AudioServer.get_bus_index("FrichesWorld") >= 0:
			p.bus = &"FrichesWorld"
		host.add_child(p)
		voices[name] = p
	p.global_position = at
	p.volume_db = db
	p.play()
	return p


## The music of the game leaves the floor to a sound of the place.
func hush(seconds: float) -> void:
	var g = game()
	if g and "audio" in g and g.audio and g.audio.has_method("hold_evening"):
		g.audio.hold_evening(seconds)


## The first time a gesture is made, it gives something: shards, a few things, and one line.
func gift(shards: int, text: String, items := {}) -> bool:
	var g = game()
	if g == null or not "progress" in g or not "plus" in g.progress:
		return false
	var done: Dictionary = g.progress.plus.get_or_add("gestes", {})
	if done.has(key):
		return false
	done[key] = true
	g.progress.shards += shards
	var extra := ""
	for id in items:
		g.progress.add(id, items[id])
		extra += " · " + g.progress.label(id) + (" ×%d" % items[id] if items[id] > 1 else "")
	g.progress.save()
	g.hud.show_banner(place.name, text, "good")
	g.notify("+%d éclats%s" % [shards, extra], "good")
	g.sfx("relic")
	return true


## Later on, if the place still stands.
func later(seconds: float, action: Callable) -> void:
	host.get_tree().create_timer(seconds, false).timeout.connect(action)
