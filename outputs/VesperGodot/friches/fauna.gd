extends Node3D
## The quiet animals of Les Friches: deer, sheep, wild boars and their young, foxes, herons, gulls and terns.
## Nobody hunts them. They graze, look up, wander, lie down at night, and run or fly off together when the
## hunter runs, shoots or walks too close, and when a great beast roars.
##
##     var fauna = preload("res://friches/fauna.gd").new()
##     add_child(fauna)
##     fauna.setup(self)          # the game: world, player, beasts, here(), sfx()
##     fauna.update(delta)        # every frame
##     fauna.scare(at, radius)    # any loud thing; also through the group "fauna"
##
## One MultiMesh per model: the limbs are moved by beast_fauna.gdshader, the processor only steers.

const Model := preload("res://friches/beast_model.gd")
const DIR := "res://friches/models/beasts/fauna_"
const TEX := "res://friches/tex/beasts/fauna_"
const CROWD := 22                  # animals at once
const ROOM := 24                   # places in each MultiMesh
const NEAR := 60.0                 # herds are born between these distances of the hunter
const FAR := 215.0
const LOST := 290.0                # beyond, a herd is forgotten
const HIDDEN := Transform3D(Basis(Vector3.ZERO, Vector3.ZERO, Vector3.ZERO), Vector3.ZERO)

## mesh: model file; walk, run: metres per second; duty: share of the gallop on the ground; turn: radians per second.
const MODELS := {
	"hind": {"mesh": "hind", "walk": 1.05, "run": 10.5, "duty": 0.30, "size": 1.0, "shine": 1.0, "coat": Color(0.76, 0.86, 0.98)},
	"stag": {"mesh": "stag", "walk": 1.05, "run": 10.0, "duty": 0.30, "size": 1.14, "shine": 1.0, "coat": Color(0.76, 0.86, 0.98)},
	"sheep": {"mesh": "sheep", "walk": 0.75, "run": 6.2, "duty": 0.25, "size": 1.0},
	"ram": {"mesh": "ram", "walk": 0.75, "run": 6.2, "duty": 0.25, "size": 1.1},
	"fox": {"mesh": "fox", "walk": 1.5, "run": 9.0, "duty": 0.17, "size": 1.05, "shine": 1.6, "coat": Color(0.74, 0.84, 0.96)},
	"boar": {"mesh": "boar", "walk": 1.0, "run": 8.0, "duty": 0.22, "size": 1.05},
	"piglet": {"mesh": "piglet", "walk": 0.9, "run": 7.0, "duty": 0.15, "size": 1.0},
	"heron": {"mesh": "heron", "walk": 0.45, "run": 1.2, "duty": 0.5, "size": 1.05, "air": "heron_fly", "beat": 1.9, "speed": 8.5},
	"heron_fly": {"mesh": "heron_fly", "walk": 1.0, "run": 2.0, "duty": 0.3, "size": 1.05},
	"gull": {"mesh": "gull", "walk": 0.40, "run": 1.4, "duty": 0.5, "size": 1.12, "air": "gull_fly", "beat": 2.7, "speed": 10.5},
	"gull_fly": {"mesh": "gull_fly", "walk": 1.0, "run": 2.0, "duty": 0.3, "size": 1.12},
	"tern": {"mesh": "gull", "walk": 0.35, "run": 1.2, "duty": 0.5, "size": 0.80, "air": "tern_fly", "beat": 3.4, "speed": 10.0, "cap": 1.0},
	"tern_fly": {"mesh": "gull_fly", "walk": 1.0, "run": 2.0, "duty": 0.3, "size": 0.80, "cap": 1.0},
}

## make: [model, least, most, ...]; near: metres before they take fright (x 2.4 when the hunter runs, x 0.55 crouched).
const HERDS := [
	{"key": "deer", "in": {"forest": 3.0, "meadow": 2.2, "marsh": 0.4, "village": 0.5, "highland": 0.4}, "make": ["stag", 1, 1, "hind", 3, 6], "spread": 9.0, "near": 17.0, "voice": "fauna_deer", "drift": 26.0},
	{"key": "sheep", "in": {"highland": 3.4, "meadow": 0.5}, "make": ["ram", 1, 1, "sheep", 6, 9], "spread": 7.5, "near": 9.0, "voice": "fauna_sheep", "drift": 16.0},
	{"key": "boar", "in": {"town": 2.2, "meadow": 1.2, "forest": 1.0, "rust": 0.5}, "make": ["boar", 1, 1, "piglet", 4, 6], "spread": 4.0, "near": 12.0, "voice": "fauna_boar", "drift": 30.0, "file": 0.85},
	{"key": "fox", "in": {"town": 1.2, "forest": 1.0, "meadow": 1.0, "highland": 0.9, "rust": 1.6, "village": 1.0, "coast": 0.4, "marsh": 0.4}, "make": ["fox", 1, 1], "spread": 14.0, "near": 13.0, "voice": "fauna_fox", "drift": 45.0, "dusk": true},
	{"key": "heron", "in": {"marsh": 3.6, "town": 0.5, "coast": 0.4, "meadow": 0.4}, "make": ["heron", 1, 3], "spread": 12.0, "near": 20.0, "voice": "fauna_heron", "drift": 10.0, "shore": true},
	{"key": "gull", "in": {"coast": 3.4, "rust": 0.15}, "make": ["gull", 7, 11], "spread": 7.0, "near": 11.0, "voice": "fauna_gull", "drift": 8.0, "sea": true},
	{"key": "tern", "in": {"coast": 1.6, "marsh": 0.4}, "make": ["tern", 5, 8], "spread": 5.0, "near": 14.0, "voice": "fauna_gull", "drift": 6.0, "sea": true},
]

## For the notebook and the camera: [key, name, one sentence].
const PORTRAITS := [
	["f_stag", "Cerf", "Il porte ses bois comme on porte une maison : la tête haute, en faisant attention aux portes."],
	["f_hind", "Biche", "Elle t’a entendu bien avant que tu ne la voies. Elle a seulement choisi de rester."],
	["f_sheep", "Mouton de la lande", "Plus personne ne les tond. Ils ont gardé le chemin de la bergerie et tout l’hiver sur le dos."],
	["f_boar", "Laie", "Elle laboure les squares chaque nuit. Au printemps, c’est là que poussent les fleurs."],
	["f_piglet", "Marcassin", "Rayé comme un sous-bois au soleil, et persuadé d’être invisible."],
	["f_fox", "Renard", "À l’heure où la rue rougit, il la traverse au milieu : il sait qu’il ne passera plus de voiture."],
	["f_heron", "Héron", "Il attend. L’eau finit toujours par lui donner raison."],
	["f_gull", "Goéland", "Il se dispute avec le vent depuis que le port s’est tu, et aucun des deux ne veut avoir tort."],
	["f_tern", "Sterne", "Elle a vu les deux bouts de la mer et revient chaque été sur le même galet."],
]
const WHO := {"stag": 0, "hind": 1, "sheep": 2, "ram": 2, "boar": 3, "piglet": 4, "fox": 5, "heron": 6, "gull": 7, "tern": 8}

enum {CALM, ALERT, FLEE, AIR}
enum {STAND, WALK, RUN, WAIT, FLY, LAND}


class Animal:
	var model: String
	var slot := -1
	var pos := Vector3.ZERO
	var goal := Vector3.ZERO
	var yaw := 0.0
	var slope := 0.0
	var tilt := 0.0
	var roll := 0.0
	var speed := 0.0
	var phase := 0.0
	var head := 0.0
	var head_goal := 0.0
	var lie := 0.0
	var lie_goal := 0.0
	var timer := 0.0
	var task := STAND
	var size := 1.0
	var tint := Color.WHITE
	var seen := 0.0
	var seed := 0.0
	var fleet := 1.0               # its own share of the top speed
	var velocity := Vector3.ZERO
	var radius := 18.0
	var rise := 12.0
	# copied from the model
	var walk := 1.0
	var run := 8.0
	var leg := 0.8
	var duty := 0.3


class Herd:
	var recipe: Dictionary
	var members: Array[Animal] = []
	var centre := Vector3.ZERO
	var state := CALM
	var since := 0.0
	var think := 0.0
	var drift := 0.0
	var voice := 10.0
	var gap := 999.0
	var threat := Vector3.ZERO
	var leaving := false
	var turn := 1.0
	var debt := 0.0


var game
var world
var atlas
var journey
var herds: Array[Herd] = []
var nodes := {}                    # model -> MultiMeshInstance3D
var free := {}                     # model -> unused places
var legs := {}                     # mesh -> length of the hind leg
var clock := 0.0
var frame := 0
var births := 0.0
var bounds := 0.0
var last := Vector3.INF            # where the hunter was
var pace := 0.0                    # how fast the hunter moves
var crouched := false
var shots := -1
var night := 0.0
var hour := 12.0
var rng := RandomNumberGenerator.new()
static var meshes := {}


func setup(owner) -> void:
	game = owner
	world = game.world
	atlas = world.atlas
	journey = game.journey if "journey" in game else null
	rng.randomize()
	add_to_group("fauna")
	for key: String in MODELS:
		var d: Dictionary = MODELS[key]
		var made := read(d.mesh)
		var info: Dictionary = made.info
		var joints := PackedVector3Array()
		for p in info.pivots:
			joints.append(Model.vec(p))
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true
		mm.use_custom_data = true
		mm.mesh = made.mesh
		mm.instance_count = ROOM
		for i in ROOM:
			mm.set_instance_transform(i, HIDDEN)
		var node := MultiMeshInstance3D.new()
		node.name = key
		node.multimesh = mm
		node.material_override = Model.material("beast_fauna", {
			"color_map": Model.texture(TEX + d.mesh + "_color.webp"), "normal_map": Model.texture(TEX + d.mesh + "_normal.jpg", true), "mask_map": Model.texture(TEX + d.mesh + "_mask.webp"),
			"P": joints, "graze": Model.vec(info.graze), "bow": info.get("bow", 0.0), "leg_len": maxf(info.leg, 0.05), "size": info.size, "belly": info.belly, "duty": d.duty, "biped": info.biped, "flying": info.fly,
			"cap": d.get("cap", 0.0), "shine": d.get("shine", 0.0)})
		node.visible = false
		node.extra_cull_margin = 0.0
		add_child(node)
		nodes[key] = node
		free[key] = range(ROOM - 1, -1, -1)
		legs[key] = maxf(info.leg, 0.05)


## Mesh and joints written by beast_fauna.py: positions, normals, uv, bones, painted colours, triangles.
static func read(key: String) -> Dictionary:
	if meshes.has(key):
		return meshes[key]
	var info: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(DIR + key + ".json"))
	var raw := FileAccess.get_file_as_bytes(DIR + key + ".bin")
	var n := int(info.count)
	var p := raw.slice(0, n * 12).to_float32_array()
	var q := raw.slice(n * 12, n * 24).to_float32_array()
	var t := raw.slice(n * 24, n * 32).to_float32_array()
	var bones := raw.slice(n * 32, n * 48).to_float32_array()
	var paint := raw.slice(n * 48, n * 64).to_float32_array()
	var index := raw.slice(n * 64, n * 64 + int(info.tris) * 12).to_int32_array()
	var points := PackedVector3Array()
	var normals := PackedVector3Array()
	var uv := PackedVector2Array()
	points.resize(n)
	normals.resize(n)
	uv.resize(n)
	for i in n:
		points[i] = Vector3(p[3 * i], p[3 * i + 1], p[3 * i + 2])
		normals[i] = Vector3(q[3 * i], q[3 * i + 1], q[3 * i + 2])
		uv[i] = Vector2(t[2 * i], t[2 * i + 1])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_INDEX] = index
	var plain := ArrayMesh.new()
	plain.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var st := SurfaceTool.new()
	st.create_from(plain, 0)
	st.generate_tangents()
	var done := st.commit_to_arrays()
	if done[Mesh.ARRAY_VERTEX].size() == n:
		arrays = done
	arrays[Mesh.ARRAY_CUSTOM0] = bones
	arrays[Mesh.ARRAY_CUSTOM1] = paint
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {},
		(Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT) | (Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT))
	meshes[key] = {"mesh": mesh, "info": info}
	return meshes[key]


# ---------------------------------------------------------------- every frame

func update(delta: float) -> void:
	if delta <= 0.0:
		return
	clock += delta
	frame += 1
	var me: Vector3 = game.here() if game.has_method("here") else game.player.global_position
	if last == Vector3.INF or last.distance_to(me) > 90.0:      # arrival, or a journey: the country is already inhabited
		clear()
		last = me
		for i in 24:
			birth(me, true)
	pace = lerpf(pace, Vector2(me.x - last.x, me.z - last.z).length() / delta, minf(delta * 6.0, 1.0))
	last = me
	listen(me)
	births -= delta
	if births <= 0.0:
		births = 1.3
		birth(me, false)
	for i in range(herds.size() - 1, -1, -1):
		var h := herds[i]
		h.think -= delta
		if h.think <= 0.0:
			h.think = 0.25
			think(h, me)
			if h.members.is_empty():
				herds.remove_at(i)
				continue
		h.debt += delta
		if h.gap > 120.0 and (frame + i) & 1:                    # far away, every other frame is enough
			continue
		var dt := h.debt
		h.debt = 0.0
		for a in h.members:
			if a.task >= FLY:
				glide(a, h, dt)
			else:
				step(a, h, dt)
			draw(a, h, dt)
	bounds -= delta
	if bounds <= 0.0:
		bounds = 0.3
		frame_them()


func listen(me: Vector3) -> void:
	var p = game.player
	if p:
		crouched = p.crouched if "crouched" in p else false
		var n: int = p.weapons.shots_fired if "weapons" in p and p.weapons and "shots_fired" in p.weapons else 0
		if shots >= 0 and n > shots:
			scare(me, 125.0)
		shots = n
	var air = world.light if "light" in world else null
	night = float(air.night) if air != null and "night" in air else 0.0
	hour = float(air.hour) if air != null and "hour" in air else 12.0


## Something loud happened there: whoever hears it leaves.
func scare(at: Vector3, radius: float) -> void:
	for h in herds:
		if h.gap < 400.0 and h.centre.distance_to(at) < radius:
			flee(h, at)


## Number of animals about.
func count() -> int:
	var n := 0
	for h in herds:
		n += h.members.size()
	return n


## Who can be photographed from there: [[key, name, middle of the body, height in metres, on the move], ...].
func sitters(from: Vector3, reach: float) -> Array:
	var out := []
	for h in herds:
		for a in h.members:
			if a.slot < 0 or a.seen < 0.5 or a.pos.distance_squared_to(from) > reach * reach:
				continue
			var kind := a.model.trim_suffix("_fly")
			var who: Array = PORTRAITS[WHO[kind]]
			var info: Dictionary = meshes[MODELS[kind].mesh].info
			var tall: float = info.height * MODELS[kind].size * a.size
			var airy := a.task >= FLY
			var middle := a.pos if airy else a.pos + Vector3.UP * tall * lerpf(0.55, 0.30, a.lie)
			out.append([who[0], who[1], middle, tall * (1.0 if airy else lerpf(1.0, 0.6, a.lie)), airy or a.task == RUN])
	return out


func clear() -> void:
	for h in herds:
		for a in h.members:
			release(a)
	herds.clear()


# ---------------------------------------------------------------- births

func ok(p: Vector3) -> bool:
	return p.y > atlas.WATER + 0.12 and world.walkable(p)


func ground(x: float, z: float) -> Vector3:
	return Vector3(x, world.terrain.height(x, z), z)


func birth(me: Vector3, at_once: bool) -> void:
	var total := count()
	if total > CROWD - 4:
		return
	var ahead := Vector3.FORWARD
	if game.cam:
		ahead = -game.cam.global_basis.z
	var way := Vector2.from_angle(rng.randf() * TAU)
	var far := rng.randf_range(38.0 if at_once else NEAR, FAR)
	if not at_once and way.dot(Vector2(ahead.x, ahead.z)) > 0.2:      # never appears under the hunter's eyes
		far = rng.randf_range(135.0, FAR)
	var at := ground(me.x + way.x * far, me.z + way.y * far)
	var region: String = atlas.region(at.x, at.z)
	var bag := 0.0
	for r: Dictionary in HERDS:
		bag += weight(r, region)
	if bag <= 0.0:
		return
	var pick := rng.randf() * maxf(bag, 3.0)                          # poor countries stay quieter
	for r: Dictionary in HERDS:
		pick -= weight(r, region)
		if pick <= 0.0:
			settle(r, at, me, at_once, CROWD - total)
			return


func weight(r: Dictionary, region: String) -> float:
	if r.has("dusk") and not (hour > 16.5 or hour < 9.0):
		return 0.0
	for h in herds:
		if h.recipe == r:
			return 0.0 if r.key == "fox" else float(r.in.get(region, 0.0)) * 0.35
	return float(r.in.get(region, 0.0))


func settle(r: Dictionary, at: Vector3, me: Vector3, at_once: bool, room: int) -> void:
	var spot := Vector3.INF
	for i in 10:
		var p := ground(at.x + rng.randf_range(-26, 26), at.z + rng.randf_range(-26, 26)) if i > 0 else at
		if suits(r, p) and p.distance_to(me) > 30.0:
			spot = p
			break
	if spot == Vector3.INF or journey and journey.home_at(spot, 6.0 if r.key in ["sheep", "gull", "fox"] else 26.0) != "":
		return
	for b in game.beasts:
		if is_instance_valid(b) and b.position.distance_to(spot) < 70.0 and b.state != "dead":
			return
	for h in herds:
		if h.centre.distance_to(spot) < 42.0:
			return
	var h := Herd.new()
	h.recipe = r
	h.centre = spot
	h.gap = spot.distance_to(me)
	h.think = rng.randf() * 0.25
	h.drift = rng.randf_range(12, 40)
	h.voice = rng.randf_range(4, 25)
	h.turn = 1.0 if rng.randf() < 0.5 else -1.0
	var yaw := rng.randf() * TAU
	for k in range(0, r.make.size(), 3):
		for i in rng.randi_range(r.make[k + 1], r.make[k + 2]):
			if h.members.size() >= room:
				break
			var a := Animal.new()
			var p := spot
			for t in 6:
				var o: Vector2 = Vector2.from_angle(rng.randf() * TAU) * r.spread * sqrt(rng.randf())
				p = ground(spot.x + o.x, spot.z + o.y)
				if suits(r, p):
					break
			if r.has("file"):
				p = ground(spot.x + sin(yaw) * h.members.size() * r.file, spot.z + cos(yaw) * h.members.size() * r.file)
			a.pos = p
			a.goal = p
			a.yaw = yaw if r.has("file") else rng.randf() * TAU
			a.seed = rng.randf()
			a.fleet = rng.randf_range(0.90, 1.06)
			a.timer = rng.randf_range(0.0, 5.0)
			a.head = -1.0 if rng.randf() < 0.5 else 0.0
			a.head_goal = a.head
			a.size = rng.randf_range(0.93, 1.07)
			var warm := rng.randf_range(-0.05, 0.05)
			a.tint = Color(1.0 + warm, 1.0, 1.0 - warm, 1.0) * rng.randf_range(0.86, 1.10)
			a.tint *= MODELS[r.make[k]].get("coat", Color.WHITE)
			a.seen = 1.0 if at_once else 0.0
			if night > 0.6 and not r.has("dusk") and not r.has("file"):
				a.lie = 1.0
				a.lie_goal = 1.0
				a.head = 0.0
				a.timer = rng.randf_range(10, 60)
			if not dress(a, r.make[k]):
				break
			h.members.append(a)
	if not h.members.is_empty():
		herds.append(h)


## Is this ground good for them? Herons want a hand of water, seabirds go anywhere flat, the others keep dry.
func suits(r: Dictionary, p: Vector3) -> bool:
	var deep: float = atlas.WATER - p.y
	if r.has("shore"):
		return deep > -0.10 and deep < 0.30
	if r.has("sea"):
		return deep > 0.0 or p.y < 14.0 and atlas.normal(p.x, p.z).y > 0.93
	return ok(p) and atlas.normal(p.x, p.z).y > 0.84


## Takes a place among the animals drawn with this model.
func dress(a: Animal, model: String) -> bool:
	if free[model].is_empty():
		return false
	release(a)
	a.model = model
	a.slot = free[model].pop_back()
	var d: Dictionary = MODELS[model]
	a.walk = d.walk
	a.run = d.run
	a.duty = d.duty
	a.leg = legs[model]
	nodes[model].visible = true
	return true


func release(a: Animal) -> void:
	if a.slot >= 0:
		nodes[a.model].multimesh.set_instance_transform(a.slot, HIDDEN)
		free[a.model].append(a.slot)
		a.slot = -1


# ---------------------------------------------------------------- the herd, four times a second

func think(h: Herd, me: Vector3) -> void:
	var r := h.recipe
	h.since += 0.25
	var gap := 9999.0
	var middle := Vector3.ZERO
	for a in h.members:
		gap = minf(gap, a.pos.distance_squared_to(me))
		middle += a.pos
	h.gap = sqrt(gap)
	middle /= h.members.size()
	if h.leaving or h.gap > LOST:
		h.leaving = true
		for a in h.members:
			if a.seen <= 0.0:
				release(a)
		h.members.assign(h.members.filter(func(a: Animal) -> bool: return a.slot >= 0))
		return
	# what frightens them
	var near: float = r.near * (0.55 if crouched else 1.0)
	if h.state != AIR:
		if h.gap < near or pace > 6.0 and h.gap < near * 2.4:
			flee(h, me)
		else:
			for b in game.beasts:
				if is_instance_valid(b) and not b.state in ["dead", "sleep"]:
					var small: bool = b.species.get("small", false)
					if b.position.distance_to(middle) < (17.0 if small else 38.0):
						flee(h, b.position)
						break
	match h.state:
		CALM:
			if h.gap < near * 1.7 and h.since > 6.0:                 # someone is there: every head goes up
				h.state = ALERT
				h.since = 0.0
				h.threat = me
				for a in h.members:
					a.timer = rng.randf_range(2.0, 3.5)
					if a.task == STAND or not r.has("file"):
						a.task = STAND
						a.head_goal = 1.0
				if rng.randf() < 0.35:                               # and one of them says so
					call_out(h, -9.0, 5.0)
			h.drift -= 0.25
			if h.drift <= 0.0 and night < 0.6:
				h.drift = rng.randf_range(16, 45)
				wander(h)
			h.voice -= 0.25
			if h.voice <= 0.0:
				h.voice = rng.randf_range(28, 85)
				if h.gap < 75.0 and (night < 0.6 or r.has("dusk")):      # those who sleep say nothing
					call_out(h, -6.0, 12.0)
		ALERT:
			if h.since > 4.0:
				h.state = CALM
				h.since = 0.0
		FLEE:
			var arrived := true
			for a in h.members:
				arrived = arrived and a.task != RUN
			if h.since > 9.0 or arrived and h.since > 1.5:
				h.state = ALERT
				h.since = 0.0
				h.centre = middle
				for a in h.members:
					a.task = STAND
					a.head_goal = 1.0
					a.timer = rng.randf_range(1.5, 4.0)
		AIR:
			h.voice -= 0.25
			if h.voice <= 0.0 and h.gap < 90.0:                      # they complain while they circle
				h.voice = rng.randf_range(7, 18)
				call_out(h, -7.0, 4.0)
			if h.since > (22.0 if r.has("sea") else 9.0) + h.turn * 4.0 and h.since < 200.0:
				var place := landing(h, me)
				if place != Vector3.INF:
					h.centre = place
					h.since = 200.0
					for a in h.members:
						a.task = LAND
						var o: Vector2 = Vector2.from_angle(rng.randf() * TAU) * r.spread * sqrt(rng.randf())
						a.goal = perch(place.x + o.x, place.z + o.y)
			elif h.since >= 200.0 and h.members.all(func(a: Animal) -> bool: return a.task < WAIT):
				h.state = CALM
				h.since = 0.0
	for a in h.members:                                                # lie of the land under their feet
		if a.task < WAIT:
			var f := Vector3(-sin(a.yaw), 0, -cos(a.yaw)) * 0.6
			a.tilt = clampf(atan2(world.terrain.height(a.pos.x + f.x, a.pos.z + f.z) - world.terrain.height(a.pos.x - f.x, a.pos.z - f.z), 1.2), -0.5, 0.5)


## A little further, towards fresh grass, or water when there is some.
func wander(h: Herd) -> void:
	for i in 6:
		var o: Vector2 = Vector2.from_angle(rng.randf() * TAU) * h.recipe.drift * rng.randf_range(0.5, 1.0)
		var p := ground(h.centre.x + o.x, h.centre.z + o.y)
		if suits(h.recipe, p) and path(h.centre, p) > 0.95 and (journey == null or journey.home_at(p, 12.0) == "" or h.recipe.key == "sheep"):
			h.centre = p
			if i < 3 and p.y > atlas.WATER + 1.2 and rng.randf() < 0.5:   # looks for a bank to drink at
				continue
			return


## Share of a straight line that can be walked.
func path(a: Vector3, b: Vector3) -> float:
	if a.y < atlas.WATER + 0.12:
		return 1.0
	var n := maxi(int(a.distance_to(b) / 5.0), 1)
	for i in range(1, n + 1):
		var p := a.lerp(b, float(i) / n)
		if not ok(ground(p.x, p.z)):
			return float(i - 1) / n
	return 1.0


func perch(x: float, z: float) -> Vector3:
	var p := ground(x, z)
	p.y = maxf(p.y, atlas.WATER - 0.05)
	return p


func landing(h: Herd, me: Vector3) -> Vector3:
	for i in 8:
		var o: Vector2 = Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(25, 95)
		var p := perch(h.centre.x + o.x, h.centre.z + o.y)
		if p.distance_to(me) > 45.0 and suits(h.recipe, ground(p.x, p.z)):
			return p
	return Vector3.INF


func flee(h: Herd, from: Vector3) -> void:
	if h.state == AIR or h.state == FLEE and h.since < 2.2:
		return
	var winged: bool = MODELS[h.recipe.make[0]].has("air")
	var first := h.state != FLEE
	h.state = AIR if winged else FLEE
	h.since = 0.0
	h.threat = from
	var middle := Vector3.ZERO
	for a in h.members:
		middle += a.pos
	middle /= h.members.size()
	h.centre = middle
	if winged:
		for a in h.members:
			a.task = WAIT
			a.timer = rng.randf_range(0.0, 0.55) + a.pos.distance_to(from) * 0.004
			a.radius = rng.randf_range(12, 26) if h.recipe.has("sea") else rng.randf_range(30, 45)
			a.rise = rng.randf_range(8, 18) if h.recipe.has("sea") else rng.randf_range(7, 13)
			a.lie_goal = 0.0
		if h.gap < 110.0:
			if h.members.size() > 3:
				game.sfx("fauna_flock", middle + Vector3.UP * 2.0)
				h.voice = minf(h.voice, rng.randf_range(0.8, 2.0))   # wings first, then the first cry
			else:
				call_out(h, 0.0)
		return
	var away := Vector2(middle.x - from.x, middle.z - from.z)
	away = away.normalized() if away.length() > 0.5 else Vector2.from_angle(rng.randf() * TAU)
	var best := -1.0
	var goal := middle
	for k: float in [0.0, 0.5, -0.5, 1.0, -1.0, 1.5, -1.5]:
		var d := away.rotated(k + rng.randf_range(-0.15, 0.15))
		var end := ground(middle.x + d.x * 62.0, middle.z + d.y * 62.0)
		var share := path(middle, end)
		var worth := share * (1.0 - 0.18 * absf(k))
		if worth > best:
			best = worth
			var q := middle.lerp(end, share)
			goal = ground(q.x, q.z)
	for i in h.members.size():
		var a := h.members[i]
		var o := (a.pos - middle).limit_length(h.recipe.spread) * 0.8
		var q := ground(goal.x + o.x, goal.z + o.z)
		a.goal = q if ok(q) else goal
		a.task = RUN
		a.head_goal = 0.6
		a.lie_goal = 0.0
		a.timer = rng.randf_range(0.0, 0.35)
	if first and h.gap < 90.0:
		call_out(h, -1.0)


## One of the animals is heard, from where it stands: one that is drawn, the closest to the hunter's ear if possible.
## `rest`: seconds since that voice was last heard anywhere, or it keeps quiet.
func call_out(h: Herd, db: float, rest := 0.0) -> void:
	var sound: String = h.recipe.voice
	if rest > 0.0 and "audio" in game and game.audio:
		if game.audio.clock - float(game.audio.last_played.get(sound, -100.0)) < rest:
			return
	var who: Animal = null
	for i in 3:
		var a: Animal = h.members.pick_random()
		if who == null or a.seen > 0.5 and (who.seen <= 0.5 or a.pos.distance_squared_to(last) < who.pos.distance_squared_to(last)):
			who = a
	if who:
		game.sfx(sound, who.pos + Vector3.UP * who.leg * 1.3, db)


# ---------------------------------------------------------------- one animal

## What a quiet animal does next.
func choose(a: Animal, h: Herd) -> void:
	var r := h.recipe
	if night > 0.6 and not r.has("dusk"):
		a.lie_goal = 1.0
		a.head_goal = 0.0 if rng.randf() < 0.6 else 0.35
		a.timer = rng.randf_range(15, 60)
		return
	a.lie_goal = 0.0
	var dice := rng.randf()
	var astray: bool = Vector2(a.pos.x - h.centre.x, a.pos.z - h.centre.z).length() > r.spread * 1.15
	if not astray and dice < 0.52:
		a.head_goal = -1.0
		a.timer = rng.randf_range(4, 12)
	elif not astray and dice < 0.70:
		a.head_goal = rng.randf_range(0.5, 1.0)
		a.timer = rng.randf_range(1.5, 4.5)
	else:
		for i in 4:
			var o: Vector2 = Vector2.from_angle(rng.randf() * TAU) * r.spread * sqrt(rng.randf())
			var p := ground(h.centre.x + o.x, h.centre.z + o.y)
			if suits(r, p) and (r.has("sea") or r.has("shore") or path(a.pos, p) > 0.95):
				a.goal = p
				a.task = WALK
				a.head_goal = 0.0
				a.timer = 25.0
				return
		a.head_goal = 0.0
		a.timer = 3.0


func step(a: Animal, h: Herd, dt: float) -> void:
	a.timer -= dt
	var want := 0.0
	match a.task:
		STAND:
			if a.timer <= 0.0 and h.state != FLEE:
				choose(a, h)
			if h.state == ALERT and a.lie < 0.1:                         # turns to look at what is coming
				var look := atan2(a.pos.x - h.threat.x, a.pos.z - h.threat.z)
				a.yaw += clampf(wrapf(look - a.yaw, -PI, PI), -0.5 * dt, 0.5 * dt)
		WALK:
			want = a.walk * a.fleet
			if a.timer <= 0.0:
				a.task = STAND
		RUN:
			want = a.run * a.fleet if a.timer <= 0.0 else 0.0
		WAIT:
			if a.timer <= 0.0 and dress(a, MODELS[a.model].air):
				a.task = FLY
				a.phase = rng.randf()
				a.lie = 1.0
				var away := (a.pos - h.threat).normalized()
				a.velocity = Vector3(away.x, 0.9, away.z) * 4.0
				return
	if h.recipe.has("file") and a != h.members[0]:                           # the young follow, nose to tail
		var lead := h.members[h.members.find(a) - 1]
		var room: float = h.recipe.file * (1.0 if lead != h.members[0] else 1.5)
		a.goal = lead.pos + Vector3(sin(lead.yaw), 0, cos(lead.yaw)) * room
		var late := Vector2(a.goal.x - a.pos.x, a.goal.z - a.pos.z).length()
		want = clampf(late * 1.7 - 0.25, 0.0, a.run * 1.1) if late > 0.22 else 0.0
		if want < 0.2:
			want = 0.0
			if a.timer <= 0.0 and h.state == CALM:
				a.head_goal = -1.0 if rng.randf() < 0.65 else 0.2
				a.timer = rng.randf_range(2, 6)
		elif h.state != CALM:
			a.head_goal = 0.2
	if want > 0.0 or a.speed > 0.05:
		if a.lie > 0.12:
			a.lie_goal = 0.0
			want = 0.0
		var to := Vector2(a.goal.x - a.pos.x, a.goal.z - a.pos.z)
		var left := to.length()
		if left < 0.5 + 0.10 * a.speed and a.task in [WALK, RUN]:
			a.task = STAND
			a.timer = rng.randf_range(0.2, 1.2)
		elif left > 0.15 and want > 0.0:
			var turn := wrapf(atan2(-to.x, -to.y) - a.yaw, -PI, PI)
			var quick := 2.0 + 0.35 * a.speed
			a.yaw += clampf(turn, -quick * dt, quick * dt)
			want *= clampf(1.25 - absf(turn) * 0.6, 0.25, 1.0)               # slows down in a sharp turn
		a.speed = move_toward(a.speed, want, dt * (9.0 if a.task == RUN or h.state == FLEE else 1.8))
		var x := a.pos.x - sin(a.yaw) * a.speed * dt
		var z := a.pos.z - cos(a.yaw) * a.speed * dt
		var y: float = world.terrain.height(x, z)
		if y < atlas.WATER - 0.18 and y < a.pos.y and not h.recipe.has("sea") and not h.recipe.has("shore"):
			# The bank: it stops short of deep water and climbs back, whatever the herd does.
			var bank := Vector2(world.terrain.height(x + 1.5, z) - world.terrain.height(x - 1.5, z), world.terrain.height(x, z + 1.5) - world.terrain.height(x, z - 1.5))
			bank = bank.normalized() if bank.length() > 0.02 else Vector2(sin(a.yaw), cos(a.yaw))
			a.goal = ground(a.pos.x + bank.x * 12.0, a.pos.z + bank.y * 12.0)
			a.speed = move_toward(a.speed, 0.0, dt * 14.0)
		else:
			a.pos = Vector3(x, y, z)
		if h.recipe.has("sea"):
			a.pos.y = maxf(a.pos.y, atlas.WATER - 0.05)
	a.slope = lerpf(a.slope, a.tilt * (0.8 if a.lie < 0.5 else 1.0), minf(dt * 4.0, 1.0))
	a.roll = 0.0
	a.head = move_toward(a.head, a.head_goal if a.speed < 1.6 or h.state == FLEE else 0.0, dt * (2.6 if h.state == CALM else 4.5))
	a.lie = move_toward(a.lie, a.lie_goal, dt * (0.45 if h.state == CALM else 1.8))


## In the air: they climb, wheel above the place, then come down together somewhere quieter.
func glide(a: Animal, h: Herd, dt: float) -> void:
	var top: float = MODELS[a.model.trim_suffix("_fly")].speed * a.fleet
	var aim: Vector3
	if a.task == FLY:
		var out := Vector2(a.pos.x - h.centre.x, a.pos.z - h.centre.z)
		var round_ := out.angle() + h.turn * (0.75 + 4.0 / a.radius)
		aim = Vector3(h.centre.x + cos(round_) * a.radius, maxf(h.centre.y, atlas.WATER) + a.rise + 1.5 * sin(clock * 0.5 + a.seed * 9.0), h.centre.z + sin(round_) * a.radius)
	else:
		aim = a.goal
		var left := Vector2(aim.x - a.pos.x, aim.z - a.pos.z).length()
		aim.y += minf(left * 0.28, a.rise)
		top *= clampf(left / 9.0, 0.25, 1.0)
		if left < 0.7 and absf(a.pos.y - a.goal.y) < 0.8:
			if dress(a, a.model.trim_suffix("_fly")):
				a.pos = a.goal
				a.task = STAND
				a.timer = rng.randf_range(0.5, 3.0)
				a.lie = 0.0
				a.lie_goal = 0.0
				a.speed = 0.0
				a.slope = 0.0
				a.head = 0.6
				a.head_goal = 0.6
				return
	var to := aim - a.pos
	a.velocity = a.velocity.lerp(to.normalized() * top, minf(dt * (1.5 if a.task == FLY else 2.4), 1.0))
	a.pos += a.velocity * dt
	var floor_: float = maxf(world.terrain.height(a.pos.x, a.pos.z), atlas.WATER) + (0.7 if a.task == FLY else 0.02)
	if a.pos.y < floor_:
		a.pos.y = floor_
		a.velocity.y = maxf(a.velocity.y, 2.0 if a.task == FLY else 0.0)
	var flat := Vector2(a.velocity.x, a.velocity.z).length()
	if flat > 0.4:
		var yaw := atan2(-a.velocity.x, -a.velocity.z)
		var turn := wrapf(yaw - a.yaw, -PI, PI)
		a.yaw += turn * minf(dt * 6.0, 1.0)
		a.roll = lerpf(a.roll, clampf(turn * 3.2, -0.75, 0.75), minf(dt * 3.0, 1.0))
	a.slope = lerpf(a.slope, clampf(atan2(a.velocity.y, flat + 1.0), -0.5, 0.7), minf(dt * 4.0, 1.0))
	# strong beats to climb or to brake, long glides in between
	var strong: bool = a.velocity.y > 0.5 or a.task == LAND and to.length() < 7.0 or sin(clock * 0.45 + a.seed * 40.0) > 0.25
	a.lie = move_toward(a.lie, 1.0 if strong else 0.10, dt * 1.6)


func draw(a: Animal, h: Herd, dt: float) -> void:
	if a.slot < 0:
		return
	a.seen = move_toward(a.seen, 0.0 if h.leaving else 1.0, dt * 0.7)
	var mm: MultiMesh = nodes[a.model].multimesh
	var d: Dictionary = MODELS[a.model]
	var size: float = d.size * a.size
	var way := 0.0
	if a.task >= FLY:
		a.phase = fmod(a.phase + dt * MODELS[a.model.trim_suffix("_fly")].beat * a.fleet, 1.0)
	elif a.speed > 0.01:
		way = a.speed / a.walk
		var g := 0.0
		if way > 1.0:
			g = clampf((a.speed - a.walk) / (a.run - a.walk), 0.0, 1.0)
			way = 1.0 + g
		var stride := a.leg * size * lerpf(0.62, 1.05, g) / lerpf(0.62, a.duty, g)   # the shader pushes the ground back by as much
		a.phase = fmod(a.phase + a.speed * dt / (stride * maxf(minf(way, 1.0), 0.2)), 1.0)
	mm.set_instance_transform(a.slot, Transform3D(Basis.from_euler(Vector3(a.slope, a.yaw, a.roll)) * size, a.pos))
	mm.set_instance_custom_data(a.slot, Color(a.phase, way, a.head, a.lie))
	mm.set_instance_color(a.slot, Color(a.tint.r, a.tint.g, a.tint.b, a.seen))


## Tight boxes, so that a herd behind the hunter costs nothing.
func frame_them() -> void:
	var boxes := {}
	for h in herds:
		for a in h.members:
			if a.slot >= 0:
				if boxes.has(a.model):
					boxes[a.model] = boxes[a.model].expand(a.pos)
				else:
					boxes[a.model] = AABB(a.pos, Vector3.ZERO)
	for key: String in nodes:
		var node: MultiMeshInstance3D = nodes[key]
		node.visible = boxes.has(key)
		if node.visible:
			node.custom_aabb = boxes[key].grow(5.5)
