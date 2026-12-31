extends Node3D
## Minimal stand-in for friches.gd used by the per-module checks (player, beasts, world, audio).
## Builds the real valley and implements the game API of CONTRAT.md (v2) with simple logging.

var world = preload("res://friches/world.gd").new()
var cam: Camera3D
var player = null
var hunter = null          # legacy alias, same object as player
var beasts: Array = []
var beast = null           # first beast, legacy alias
var audio = null
var input_enabled := true
var prompt := ""
var menu := ""
var stats := {
	"damage": 1.0, "fire_rate": 1.0, "magazine": 1.0, "weak_point": 1.0, "max_hp": 0.0,
	"lifesteal": 0.0, "speed": 1.0, "regen": 0.0, "ability": 1.0, "cooldown": 1.0,
	"storm_coil": false, "ultimate": 1.0, "attack": 180.0, "defense": 0.0,
}
var bag := {"potion": 10, "grande_potion": 3, "bomb": 3}
var log_lines: PackedStringArray = []
var hitstop_left := 0.0
var trauma := 0.0


func _ready() -> void:
	add_child(world)
	world.build(int(get_tree().get_meta("quality", 1)))
	cam = Camera3D.new()
	cam.fov = 70
	cam.far = 900
	add_child(cam)
	cam.current = true


func notify(text: String, tone := "info") -> void:
	log_lines.append("[%s] %s" % [tone, text])
	print("NOTIFY ", tone, " ", text)


func damage_number(at: Vector3, amount: int, weak: bool) -> void:
	log_lines.append("DMG %d%s" % [amount, " weak" if weak else ""])


func shake(strength: float) -> void:
	trauma = minf(1.0, trauma + strength)
	if player and player.has_method("add_trauma"):
		player.add_trauma(strength)


func hitstop(seconds: float) -> void:
	hitstop_left = maxf(hitstop_left, seconds)


func sfx(name: String, at := Vector3.INF, volume_db := 0.0) -> void:
	log_lines.append("SFX " + name)
	if audio:
		audio.play(name, at, volume_db)


func camp_point(key: String) -> Vector3:
	var p: Dictionary = world.camp_points if "camp_points" in world else {}
	if p.has(key) and p[key] is Vector3:
		return p[key]
	var c: Vector2 = world.terrain.CAMP
	return Vector3(c.x, world.terrain.height(c.x, c.y), c.y)


func add_beast(b) -> void:
	beasts.append(b)
	if beast == null:
		beast = b


## Nearest beast hitbox crossed by the segment from → to.
func ray_beasts(from: Vector3, to: Vector3) -> Dictionary:
	var best := {}
	var dir := to - from
	var length := dir.length()
	if length < 0.001:
		return best
	dir /= length
	for b in beasts:
		if not is_instance_valid(b) or b.state == "dead":
			continue
		for h in b.hitboxes():
			var oc: Vector3 = from - h.center
			var bq := oc.dot(dir)
			var c: float = oc.length_squared() - h.radius * h.radius
			var disc := bq * bq - c
			if disc < 0.0:
				continue
			var t := -bq - sqrt(disc)
			if t < 0.0:
				t = 0.0 if c < 0.0 else -1.0
			if t >= 0.0 and t <= length and (best.is_empty() or t < best.distance):
				best = {"beast": b, "part": h.part, "point": from + dir * t, "distance": t}
	return best


## One entry per beast with a hitbox inside the sphere: its closest part.
func beasts_near(center: Vector3, radius: float) -> Array:
	var out := []
	for b in beasts:
		if not is_instance_valid(b) or b.state == "dead":
			continue
		var pick := {}
		var best := INF
		for h in b.hitboxes():
			var d: float = center.distance_to(h.center) - h.radius
			if d < radius and d < best:
				best = d
				pick = {"beast": b, "part": h.part, "point": h.center + (center - h.center).normalized() * h.radius}
		if not pick.is_empty():
			out.append(pick)
	return out


func consume(item_id: String) -> bool:
	if int(bag.get(item_id, 0)) <= 0:
		return false
	bag[item_id] -= 1
	return true
