extends RefCounted
## Living in the great map: what has been discovered, names of regions and places, travel between
## outposts, beasts that roam their territory and packs met on the way. Owned by friches.gd.

const Model := preload("res://friches/beast_model.gd")
const CELLS := 64                  # discovery grid over the 2 km map: 32 m per cell
const SIGHT := 110.0               # what a walk reveals around the hunter
const LOOKOUT := 380.0             # what a vista reveals
const SURVEY := 270.0              # what the map of an outpost reveals
const ROAM_IN := 300.0
const ROAM_OUT := 520.0
const ROAM_BACK := 900.0           # seconds before a territory finds a new master
const PACK_MAX := 8

## Who holds which territory when no hunt has been accepted there.
const LAIRS := {
	"plaza": 0, "viaduct": 4, "court": 1, "lake": 3,
	"tunnels": 1, "greve": 5, "gazometre": 6, "lande": 3, "clairiere": 2, "velodrome": 0,
}

var game
var atlas
var seen := PackedByteArray()
var fog: ImageTexture
var fog_dirty := true
var region := ""
var place := ""
var tick := 0.0
var slow := 0.0
var roamers := {}                  # lair key -> beast
var gone := {}                     # lair key -> play time at which it is free again
var clock := 0.0
var waking := false                  # a master is about to appear: its body is being read
var litter: Array = []               # [species, place] of the small creatures still to be born
var due := 0                         # frames before the next birth
var travelling := false


func setup(owner) -> void:
	game = owner
	if "atlas" in game.world:
		atlas = game.world.atlas
	else:
		atlas = preload("res://friches/atlas.gd").new()
		atlas.open()
	seen = game.progress.seen
	if seen.size() != CELLS * CELLS:
		seen.resize(CELLS * CELLS)
		seen.fill(0)
	reveal(Vector2(30, 420), 170.0)
	paint_fog()


func ready() -> bool:
	return atlas != null


# ---------------------------------------------------------------- discovery

func reveal(p: Vector2, reach: float) -> bool:
	var size: float = 2.0 * atlas.HALF / CELLS if atlas else 32.0
	var c := (p + Vector2.ONE * size * CELLS * 0.5) / size
	var r := reach / size
	var fresh := false
	for j in range(maxi(int(c.y - r), 0), mini(int(c.y + r) + 1, CELLS)):
		for i in range(maxi(int(c.x - r), 0), mini(int(c.x + r) + 1, CELLS)):
			var d := Vector2(i + 0.5, j + 0.5).distance_to(c) / r
			var v := int(255.0 * (1.0 - smoothstep(0.62, 1.0, d)))
			if v > seen[j * CELLS + i]:
				seen[j * CELLS + i] = v
				fresh = true
	fog_dirty = fog_dirty or fresh
	return fresh


func known(p: Vector2) -> bool:
	var size: float = 2.0 * atlas.HALF / CELLS
	var i := clampi(int((p.x + atlas.HALF) / size), 0, CELLS - 1)
	var j := clampi(int((p.y + atlas.HALF) / size), 0, CELLS - 1)
	return seen[j * CELLS + i] > 110


func explored() -> float:
	var sum := 0
	for v in seen:
		sum += int(v > 110)
	return sum / float(CELLS * CELLS)


## Blank paper over what nobody has walked yet.
func paint_fog() -> void:
	fog_dirty = false
	var data := PackedByteArray()
	data.resize(CELLS * CELLS * 4)
	for k in CELLS * CELLS:
		data[k * 4] = 226
		data[k * 4 + 1] = 214
		data[k * 4 + 2] = 186
		data[k * 4 + 3] = 255 - seen[k]
	var img := Image.create_from_data(CELLS, CELLS, false, Image.FORMAT_RGBA8, data)
	img.resize(CELLS * 4, CELLS * 4, Image.INTERPOLATE_CUBIC)
	if fog:
		fog.update(img)
	else:
		fog = ImageTexture.create_from_image(img)


func found(key: String) -> bool:
	return key in game.progress.places_found


# ---------------------------------------------------------------- names

func city_zone(p: Vector3, margin := 6.0) -> Dictionary:
	for z in game.world.ZONES:
		if Vector2(p.x, p.z).distance_to(z.center) < z.radius + margin:
			return z
	return {}


func name_at(p: Vector3) -> String:
	var z := city_zone(p)
	if not z.is_empty():
		return z.name
	if atlas:
		var q := Vector2(p.x, p.z)
		var here: Dictionary = atlas.place_at(q)
		if not here.is_empty():
			return here.name
		var r: Dictionary = atlas.region_at(q)
		if not r.is_empty():
			return r.name
	return "Les Friches"


## Village, outpost or old camp: beasts keep away, the music rests, one may travel from here.
func home_at(p: Vector3, margin := 14.0) -> String:
	var q := Vector2(p.x, p.z)
	if atlas == null:
		return "porte" if q.distance_to(Vector2(game.world.terrain.CAMP)) < 34.0 else ""
	for key in atlas.places:
		var h: Dictionary = atlas.places[key]
		if h.kind in ["village", "outpost"] and q.distance_to(h.at) < h.radius + margin:
			return key
	return ""


## Where a hunt takes place: a lair of the place when it has one, its centre otherwise.
func centre(key: String) -> Vector3:
	for z in game.world.ZONES:
		if z.key == key:
			return game.ground(z.center)
	var site = game.world.sites.find(key) if "sites" in game.world else null
	if site and not site.lairs.is_empty():
		return site.lairs[0].at
	if atlas and atlas.places.has(key):
		return game.ground(atlas.places[key].at)
	return game.ground(Vector2(game.world.terrain.PLAZA))


func label(key: String) -> String:
	for z in game.world.ZONES:
		if z.key == key:
			return z.name
	if atlas and atlas.places.has(key):
		return atlas.places[key].name
	return key


func region_label(key: String) -> String:
	if atlas:
		if atlas.places.has(key):
			key = atlas.places[key].region
		elif not game.world.ZONES.filter(func(z): return z.key == key).is_empty():
			key = "halles"
		for r in atlas.plan.regions:
			if r.key == key:
				return r.name
	return ""


# ---------------------------------------------------------------- services

## Every service point around p: {key, at, home}.
func services(p: Vector3) -> Array:
	var out := []
	var w = game.world
	add_spots(out, w.camp_points, "refuge" if w.camp_points.has("kitchen") else "porte", p)
	if "porte_points" in w:
		add_spots(out, w.porte_points, "porte", p)
	if "sites" in w:
		for s in w.sites.list:
			if s.built and s.key != "refuge":
				add_spots(out, s.spots, s.key, p)
	return out


func add_spots(out: Array, spots: Dictionary, home: String, p: Vector3) -> void:
	for key in spots:
		if spots[key] is Vector3 and spots[key].distance_to(p) < 12.0 and game.SERVICES.has(key):
			out.append({"key": key, "at": spots[key], "home": home})


## Where one arrives when travelling to an outpost.
func arrival(key: String) -> Dictionary:
	var spots := {}
	var w = game.world
	if key == "refuge" and w.camp_points.has("kitchen"):
		spots = w.camp_points
	elif key == "porte" and "porte_points" in w and not w.porte_points.is_empty():
		spots = w.porte_points
	elif "sites" in w and w.sites.find(key):
		spots = w.sites.find(key).spots
	var yaw := float(spots.get("spawn_yaw", 0.0))
	for k in ["spawn", "tent", "maps"]:
		if spots.get(k) is Vector3:
			return {"at": spots[k], "yaw": yaw, "exact": k == "spawn"}
	if atlas and atlas.places.has(key):
		return {"at": game.ground(atlas.places[key].at), "yaw": 0.0, "exact": false}
	return {"at": game.camp_point("spawn"), "yaw": yaw, "exact": true}


## The closest place to wake up in: the village until an outpost has been found.
func shelter(p: Vector3) -> String:
	if atlas == null:
		return "porte"
	var best := "refuge"
	var near := Vector2(p.x, p.z).distance_to(atlas.places.refuge.at) if atlas.places.has("refuge") else INF
	for key in game.progress.places_found:
		if atlas.places.has(key) and atlas.places[key].kind == "outpost":
			var d := Vector2(p.x, p.z).distance_to(atlas.places[key].at)
			if d < near:
				near = d
				best = key
	return best


func can_travel() -> String:
	if travelling:
		return "En route"
	for b in game.beasts:
		if is_instance_valid(b) and b.state in game.COMBAT_STATES and game.here().distance_to(b.global_position) < 90.0:
			return "Une bête vous a repéré"
	return ""


## Fade out, get the surroundings ready, wake up there. Walking takes time: the clock moves on.
func travel(key: String, note := true, hours := true) -> void:
	if travelling:
		return
	travelling = true
	game.input_enabled = false
	game.fade_target = 1.0
	var way := arrival(key)
	await wait(0.7)
	if hours and "hour" in game.world.light:
		var far: float = way.at.distance_to(game.here())
		game.world.light.set_hour(game.world.light.hour + far / 1400.0)
	await place_player(way)
	game.fade_target = 0.0
	travelling = false
	if game.menu == "":
		game.set_playing(true)
	if note:
		game.notify("Arrivée : " + label(key), "info")
	region = ""
	place = ""


func place_player(way: Dictionary) -> void:
	if game.world.has_method("prepare"):
		await game.world.prepare(way.at)
	# The place may have been built just now: its own spots are more precise.
	var at: Vector3 = way.at
	if not way.exact:
		at = game.open_spot(at, 0.55, 9.0)
	if game.player:
		game.player.spawn_at(at, way.yaw)


func wait(seconds: float) -> void:
	await game.get_tree().create_timer(seconds, true, false, true).timeout


# ---------------------------------------------------------------- every frame

func update(delta: float) -> void:
	clock += delta
	tick -= delta
	slow -= delta
	if tick <= 0.0:
		tick = 0.5
		look_around()
	if slow <= 0.0:
		slow = 2.5
		if fog_dirty:
			paint_fog()
			game.progress.seen = seen
		roam()
		packs()
	elif waking:
		roam()
	if not litter.is_empty():
		bear()


func look_around() -> void:
	if atlas == null or game.player == null:
		return
	var p: Vector3 = game.here()
	var q := Vector2(p.x, p.z)
	reveal(q, SIGHT + clampf(p.y - atlas.height(q.x, q.y), 0.0, 60.0) * 2.0)
	var r: Dictionary = atlas.region_at(q)
	var named := String(r.get("key", ""))
	if named != region and named != "":
		region = named
		var first: bool = not (named in game.progress.regions_found)
		if first:
			game.progress.regions_found.append(named)
		if game.quest.is_empty() or first:
			game.hud.show_region(r.name, r.sub)
			if first:
				game.sfx("vista")
	var here: Dictionary = atlas.place_at(q, 4.0)
	var key := String(here.get("key", ""))
	if key != place:
		place = key
		if key != "" and not found(key):
			game.progress.places_found.append(key)
			game.progress.shards += 25
			game.progress.save()
			if here.kind == "outpost":
				game.hud.show_banner(here.name, "Avant-poste découvert · vous pourrez y voyager depuis la carte", "good")
			else:
				game.hud.show_banner(here.name, "Lieu découvert · +25 éclats", "warn")
			game.sfx("relic")


# ---------------------------------------------------------------- life met on the way

func lair_of(key: String) -> int:
	return int(LAIRS.get(key, -1))


## Each territory has its master, whether it is hunted or not.
func roam() -> void:
	waking = false
	if game.player == null:
		return
	var p: Vector3 = game.here()
	var hunted: String = game.quest.get("zone", "") if game.hunting else ""
	for key in LAIRS:
		var b = roamers.get(key)
		if b != null and (not is_instance_valid(b) or b.state == "dead"):
			roamers.erase(key)
			gone[key] = clock + ROAM_BACK
			continue
		var at := centre(key)
		var d := Vector2(at.x, at.z).distance_to(Vector2(p.x, p.z))
		if b != null:
			var away: float = b.global_position.distance_to(p)
			if key == hunted or (away > ROAM_OUT and not b.state in game.COMBAT_STATES):
				game.beasts.erase(b)
				b.queue_free()
				roamers.erase(key)
			continue
		if key == hunted or clock < float(gone.get(key, 0.0)) or d > ROAM_IN or d < 70.0:
			continue
		# The first hunt of the game waits in the square: no surprise there before it.
		if key == "plaza" and not game.progress.cleared.has("q0"):
			continue
		if game.hunting and roamers.size() > 0:
			continue
		if not Model.warm(game.species_data(LAIRS[key]).get("key", "")):
			waking = true
			continue
		var made = game.spawn_beast(LAIRS[key], game.open_spot(at, 3.0))
		if made:
			roamers[key] = made


## Small creatures appear out of sight, on open ground, and are forgotten once far behind.
func packs() -> void:
	if game.player == null or atlas == null:
		return
	var p: Vector3 = game.here()
	var alive := 0
	for b in game.beasts.duplicate():
		if is_instance_valid(b) and b.state != "dead" and game.is_small(b):
			if b.global_position.distance_to(p) > 230.0:
				game.beasts.erase(b)
				b.queue_free()
			else:
				alive += 1
	if not litter.is_empty() or alive >= PACK_MAX or home_at(p, 40.0) != "" or randf() < 0.45:
		return
	var fwd: Vector3 = -game.cam.global_basis.z
	for attempt in 6:
		var dir := Vector2.from_angle(randf() * TAU)
		var far := randf_range(75.0, 125.0)
		# In front of the hunter, only from further away.
		if dir.dot(Vector2(fwd.x, fwd.z)) > 0.35:
			far = randf_range(110.0, 150.0)
		var q := Vector2(p.x, p.z) + dir * far
		var at: Vector3 = game.ground(q)
		if at.y < atlas.WATER + 0.3 or atlas.normal(q.x, q.y).y < 0.86 or home_at(at, 50.0) != "":
			continue
		if game.world.has_method("walkable") and not game.world.walkable(at):
			continue
		var kind := kind_for(at)
		if kind < 0:
			return
		var sp: Dictionary = game.species_data(kind)
		var pack: Vector2i = sp.get("pack", Vector2i(3, 4))
		for i in randi_range(pack.x, pack.y):
			var spot: Vector3 = game.ground(q + Vector2.from_angle(randf() * TAU) * randf_range(1.5, 6.0))
			litter.append([kind, spot])
		return


## The creatures of a pack are born one after the other, never all in the same frame.
func bear() -> void:
	due -= 1
	if due > 0 or not Model.warm(game.species_data(litter[0][0]).get("key", "")):
		return
	due = 4
	var one: Array = litter.pop_front()
	game.spawn_beast(one[0], game.open_spot(one[1], 0.8, 9.0))


## A small species that lives here, at this hour ("regions" and "active" of species.gd).
func kind_for(at: Vector3) -> int:
	var here: String = atlas.region(at.x, at.z)
	var night: float = game.world.light.night if "night" in game.world.light else 0.0
	var bag := []
	for id in game.small_species():
		var sp: Dictionary = game.species_data(id)
		var lands: Array = sp.get("regions", [])
		if not lands.is_empty() and not here in lands:
			continue
		var active := String(sp.get("active", ""))
		if (active == "night" and night < 0.4) or (active == "day" and night > 0.6):
			continue
		for i in int(sp.get("odds", 2)):
			bag.append(id)
	return bag[randi() % bag.size()] if not bag.is_empty() else -1


func clear_wild() -> void:
	for key in roamers:
		var b = roamers[key]
		if is_instance_valid(b):
			game.beasts.erase(b)
			b.queue_free()
	roamers.clear()
