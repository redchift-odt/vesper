extends SceneTree
## Pictures of the hunter at work in the real valley, a Broussard standing in for the prey.
##   godot --path outputs/VesperGodot --position 9000,9000 --resolution 1280x720 --fixed-fps 60 \
##     -s res://friches/player_shots.gd -- <dir> <quality> <class>:<pose> [...]
## Poses: idle run ads fire reload a e f hit wall soil leaf water glide climb swim vault hook
## parry melee drink carve gather rest bomb frozen. A pose may ask for its own frame and distance: "0:a@12~9". Pictures of one run are also tiled in a sheet.

const Stage := preload("res://friches/stage.gd")
const Player := preload("res://friches/player.gd")
const Model := preload("res://friches/beast_model.gd")
const Looks := preload("res://friches/beast_looks.gd")

var stage
var p
var prey
var out := ""
var sheet: Array = []
var away := -1.0                 # distance to the prey asked with "~"


class Prey extends Node3D:
	var state := "combat"
	var species := {"id": 0, "parts": {"head": {"weak": true}, "body": {}, "legs": {}, "bush": {}, "heart": {"weak": true}}}
	var boxes: Array = []

	func hitboxes() -> Array:
		return boxes.map(func(b): return {"part": b[0], "center": to_global(b[1]), "radius": b[2]})

	func take_hit(part: String, damage: float, _point: Vector3, info: Dictionary) -> Dictionary:
		var weak: bool = species.parts.get(part, {}).get("weak", false)
		return {"damage": roundi(damage * (float(info.weak_mult) if weak else 1.0)), "weak": weak, "broken": "", "severed": false}

	func focus_point() -> Vector3:
		return to_global(Vector3(0, 2.0, 0))

	func body_circles() -> Array:
		return boxes.filter(func(b): return b[0] == "body").map(func(b): var c := to_global(b[1]); return Vector3(c.x, c.z, b[2]))


func _initialize() -> void:
	call_deferred("run")


func _process(_delta: float) -> bool:
	if stage != null and p != null and p.camera:
		stage.world.update_fx(p.camera, _delta)
	return false


func frames(n: int) -> void:
	for i in n:
		await process_frame


func run() -> void:
	var args := OS.get_cmdline_user_args()
	out = args[0]
	DirAccess.make_dir_recursive_absolute(out)
	set_meta("quality", int(args[1]))
	seed(4)
	stage = Stage.new()
	root.add_child(stage)
	p = Player.new()
	stage.player = p
	stage.add_child(p)
	p.setup(stage)
	prey = Prey.new()
	var m := Model.new()
	m.build("broussard")
	Looks.dress(m, int(args[1]))
	prey.add_child(m)
	var h: float = m.info.height
	var l: float = m.info.length
	prey.boxes = [["head", Vector3(0, h * 0.42, -l * 0.42), h * 0.18], ["body", Vector3(0, h * 0.5, -l * 0.18), h * 0.33], ["body", Vector3(0, h * 0.48, l * 0.12), h * 0.33],
		["body", Vector3(0, h * 0.45, l * 0.32), h * 0.26], ["bush", Vector3(0, h * 0.82, -l * 0.05), h * 0.20], ["legs", Vector3(h * 0.2, h * 0.16, -l * 0.25), h * 0.13], ["legs", Vector3(-h * 0.2, h * 0.16, l * 0.25), h * 0.13]]
	stage.add_child(prey)
	stage.beasts.append(prey)
	p.show_reticle = true
	await frames(30)
	if args[2] == "perf":
		await perf()
		quit()
		return
	for a in args.slice(2):
		if "=" in a:                        # hour=19 weather=pluie tier=2 at=600,520 : holds for the poses that follow
			await setting(a.get_slice("=", 0), a.get_slice("=", 1))
			continue
		var bits: PackedStringArray = a.split(":")
		var near: PackedStringArray = bits[1].split("~")
		away = float(near[1]) if near.size() > 1 else -1.0
		var pose: PackedStringArray = near[0].split("@")
		await picture(int(bits[0]), pose[0], int(pose[1]) if pose.size() > 1 else -1)
	if sheet.size() > 1:
		tile()
	quit()


var place := Vector2.INF
var tag := ""


func setting(key: String, value: String) -> void:
	tag += "_" + value.replace(",", "x")
	match key:
		"hour":
			stage.world.light.set_hour(float(value))
		"weather":
			stage.world.light.set_weather(value, true)
		"tier":
			for id in 6:
				p.tiers[p.Classes.CLASSES[id].key] = int(value)
		"at":
			var bits := value.split_floats(",")
			place = Vector2(bits[0], bits[1])
			p.spawn_at(on_ground(place.x, place.y), 0.0)
			await frames(90)                # the forest and the houses of the place come up
	await frames(6)


## Frame times of the hunter alone at work, against the same view without him.
func perf() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var plaza: Vector2 = stage.world.terrain.PLAZA
	var g := on_ground(plaza.x - 2.0, plaza.y - 9.0)
	prey.global_position = g
	prey.rotation.y = 2.35
	var from := on_ground(g.x + 6.8, g.z + 8.6)
	await reset(0, from, g + Vector3.UP * 1.9)
	await frames(240)                   # the valley around finishes loading
	for id in 6:
		var t := Time.get_ticks_usec()
		p.set_class(id)
		var swap := (Time.get_ticks_usec() - t) / 1000.0
		await reset(id, from, g + Vector3.UP * 1.9)
		var idle: String = await cost()
		p.ultimate = 100.0
		var busy: String = await clocked(200, func(i):
			p.hp = 200.0
			p.ammo = maxi(p.ammo, 2)
			p.sim_hold("fire", i % 60 < 45)
			if i % 14 == 0:
				p.sim_press("fire")
			if i == 20: p.sim_press("ability_a")
			if i == 90: p.sim_press("ability_e")
			if i == 170: p.sim_press("ultimate"))
		print("perf classe %d  repos %s | combat %s | changement %.1f ms" % [id, idle, busy, swap])


## What the weapon and the hands add to a frame: shown and hidden in turn, medians compared.
func cost() -> String:
	var with_arms: Array = []
	var without: Array = []
	for turn in 8:
		p.vm.visible = turn % 2 == 0
		await frames(8)
		var last := Time.get_ticks_usec()
		for i in 40:
			await process_frame
			var now := Time.get_ticks_usec()
			(with_arms if p.vm.visible else without).append((now - last) / 1000.0)
			last = now
	p.vm.visible = true
	with_arms.sort()
	without.sort()
	var a: float = with_arms[with_arms.size() / 2]
	var b: float = without[without.size() / 2]
	return "%.2f ms avec, %.2f ms sans, coût %.2f ms" % [a, b, a - b]


func clocked(n: int, act: Callable) -> String:
	var worst: Array = []
	var slow: Array = []
	var start := Time.get_ticks_usec()
	var last := start
	for i in n:
		act.call(i)
		await process_frame
		var now := Time.get_ticks_usec()
		worst.append((now - last) / 1000.0)
		if worst[-1] > 28.0:
			slow.append("%d:%.0f" % [i, worst[-1]])
		last = now
	worst.sort()
	return "%.0f i/s, 99e centile %.1f ms, pire %.1f ms %s" % [n * 1e6 / (last - start), worst[int(n * 0.99) - 1], worst[-1], " ".join(slow)]


func tile() -> void:
	var cols := 2 if sheet.size() <= 6 else 3
	var size: Vector2i = sheet[0].get_size()
	var small := Vector2i(960, 540) if cols == 2 else Vector2i(768, 432)
	var rows := ceili(sheet.size() / float(cols))
	var big := Image.create(small.x * cols, small.y * rows, false, Image.FORMAT_RGB8)
	for i in sheet.size():
		var im: Image = sheet[i]
		im.convert(Image.FORMAT_RGB8)
		if size != small:
			im.resize(small.x, small.y, Image.INTERPOLATE_LANCZOS)
		big.blit_rect(im, Rect2i(Vector2i.ZERO, small), Vector2i(small.x * (i % cols), small.y * (i / cols)))
	big.save_jpg(out.path_join("sheet.jpg"), 0.9)


func save(name: String) -> void:
	await RenderingServer.frame_post_draw
	var im := root.get_texture().get_image()
	im.save_jpg(out.path_join(name + ".jpg"), 0.92)
	sheet.append(im)
	print("image ", name)


func on_ground(x: float, z: float) -> Vector3:
	return Vector3(x, stage.world.terrain.height(x, z), z)


func reset(id: int, from: Vector3, look: Vector3) -> void:
	p.sim_move = Vector2.ZERO
	p.sim_held.clear()
	p.queued.clear()
	p.set_class(id)
	p.spawn_at(from, 0.0)
	p.refill()
	p.dash_charges = 2
	p.abilities.marks.clear()
	p.look_at_point(look)
	await frames(26)
	p.vm.raise = 0.0
	p.look_at_point(look)


func picture(id: int, pose: String, at_frame: int) -> void:
	var plaza: Vector2 = stage.world.terrain.PLAZA if place == Vector2.INF else place
	var g := on_ground(plaza.x - 2.0, plaza.y - 9.0)
	prey.global_position = g
	prey.rotation.y = 2.35
	var far: float = [7.0, 9.5, 24.0, 15.0, 13.0, 18.0][id]
	if away > 0.0:
		far = away
	var dir := Vector3(0.62, 0, 0.78).normalized()
	var from := on_ground(g.x + dir.x * far, g.z + dir.z * far)
	var look := g + Vector3.UP * 1.9
	await reset(id, from, look)
	var name := "%d_%s%s%s" % [id, pose, "" if at_frame < 0 else str(at_frame), tag]
	match pose:
		"idle":
			await frames(12)
		"run":
			p.sim_move = Vector2(0, 1)
			p.yaw += 1.2
			await frames(44)
		"ads":
			p.sim_hold("ads", true)
			await frames(40)
			p.look_at_point(look)
			await frames(20)
		"fire", "hit":
			if p.gun.mode == "bow":
				p.sim_hold("fire", true)
				await frames(38)
				if pose == "fire":
					await save(name)
					return
				p.sim_hold("fire", false)
				await frames(at_frame if at_frame >= 0 else 14)
			else:
				if pose == "hit" and p.vm.scoped:
					p.sim_hold("ads", true)
					await frames(30)
				p.sim_press("fire")
				await frames(at_frame if at_frame >= 0 else 2)
		"reload":
			p.ammo = 0
			p.sim_press("reload")
			await frames(at_frame if at_frame >= 0 else int(p.gun.reload * 60.0 * 0.36))
		"a", "e", "f":
			if pose == "f":
				p.ultimate = 100.0
			if id == 1 and pose == "e":
				p.abilities.state_of(prey).charges = {"head": true, "body": true, "bush": true, "legs": true}
			p.sim_press({"a": "ability_a", "e": "ability_e", "f": "ultimate"}[pose])
			if id == 2 and pose == "f":
				await frames(30)
				p.sim_press("fire")
			await frames(at_frame if at_frame >= 0 else 20)
		"frozen":
			p.abilities.freeze(prey, 4.0, 1.5)
			await frames(at_frame if at_frame >= 0 else 40)
		"wall", "soil", "leaf", "water":
			await surface(pose, id)
			p.sim_press("fire")
			if p.gun.mode == "bow":
				p.sim_hold("fire", true)
				await frames(40)
				p.sim_hold("fire", false)
			await frames(at_frame if at_frame >= 0 else 6)
		"glide":
			p.spawn_at(from + Vector3(10, 26, 10), p.yaw)
			p.sim_hold("jump", true)
			p.velocity = Vector3(0, -3, 0)
			p.pitch = at_frame / 100.0 if at_frame >= 0 else -0.12
			await frames(50)
		"climb":
			var spot := ivy()
			p.spawn_at(spot[0], 0.0)
			p.look_at_point(spot[0] + Vector3.UP * 2.1 - spot[1] * 2.0)
			p.sim_move = Vector2(0, 1)
			await frames(at_frame if at_frame >= 0 else 40)
		"swim":
			var lake: Vector2 = stage.world.terrain.LAKE
			p.spawn_at(Vector3(lake.x, stage.world.terrain.WATER, lake.y), 1.2)
			p.sim_move = Vector2(0, 1)
			await frames(70)
		"vault":
			p.state = "mantle"
			p.mantle_from = from
			p.mantle_to = from + Vector3.UP * 0.01
			p.mantle_time = 5.0
			p.mantle_t = 0.3
			await frames(14)
		"hook":
			var best := Vector3.INF
			for a in stage.world.anchors:
				var d: float = a.distance_to(from + Vector3.UP * 1.6)
				if d > 12.0 and d < 34.0 and a.y > from.y + 6.0 and p.ray(from + Vector3.UP * 1.6, a - (a - from).normalized() * 0.8).is_empty():
					best = a
					break
			p.look_at_point(best)
			await frames(20)
			if at_frame == 0:
				await save(name)
				return
			p.sim_press("grapple")
			await frames(at_frame if at_frame >= 0 else 14)
		"parry":
			p.sim_press("parry")
			await frames(8)
		"melee":
			var close: Vector3 = g + dir * 3.4
			p.spawn_at(on_ground(close.x, close.z), p.yaw)
			p.look_at_point(look)
			await frames(6)
			p.sim_press("melee")
			await frames(at_frame if at_frame >= 0 else 12)
		"drink":
			p.hp = 60.0
			p.sim_press("item1")
			await frames(at_frame if at_frame >= 0 else 30)
		"carve", "gather", "rest":
			p.pitch = -0.7
			p.play_action(pose, 3.0)
			await frames(40)
		"bomb":
			p.sim_press("item3")
			await frames(at_frame if at_frame >= 0 else 9)
	print("etat ", name, " zones ", p.abilities.zones.map(func(z): return [z.kind, z.at.snapped(Vector3.ONE * 0.1)]), " vol ", p.weapons.flying.size(), " joueur ", p.global_position.snapped(Vector3.ONE * 0.1), " bete ", prey.global_position.snapped(Vector3.ONE * 0.1))
	await save(name)


## Something made of the wanted matter, a few metres ahead.
func surface(kind: String, id: int) -> void:
	var w = stage.world
	var t = w.terrain
	match kind:
		"water":
			var lake: Vector2 = t.LAKE
			for k in 60:
				var q := Vector2(lake.x - 60.0 + k, lake.y)
				if t.height(q.x, q.y) < t.WATER + 0.25 and t.height(q.x + 6.0, q.y) < t.WATER - 0.3:
					p.spawn_at(on_ground(q.x - 1.0, q.y), 0.0)
					p.look_at_point(Vector3(q.x + 6.0, t.WATER, q.y))
					break
		"soil":
			var c: Vector2 = t.CAMP
			p.spawn_at(on_ground(c.x + 12.0, c.y - 24.0), 0.0)
			p.look_at_point(on_ground(c.x + 12.0, c.y - 28.0))
		"leaf":
			var spot := ivy()
			p.spawn_at(spot[0] + spot[1] * 2.6, 0.0)
			p.look_at_point(spot[0] + Vector3.UP * 1.9)
		"wall":
			for r in 60:
				var a := r * 0.61
				var q := on_ground(sin(a) * (30.0 + r), cos(a) * (30.0 + r))
				var hit: Dictionary = p.ray(q + Vector3.UP * 1.6, q + Vector3.UP * 1.6 + Vector3(0, 0, -5))
				if not hit.is_empty() and absf(hit.normal.y) < 0.1 and p._fits(q + Vector3.UP * 0.1) and not w.climbable(hit.position, hit.normal):
					p.spawn_at(q, 0.0)
					p.look_at_point(hit.position)
					break
	await frames(24 if id >= 0 else 0)


func ivy() -> Array:
	var w = stage.world
	for r in 900:
		var a := r * 0.377
		var d := 12.0 + r * 0.11
		var q := on_ground(sin(a) * d, cos(a) * d)
		for k in 4:
			var n := Vector3(sin(k * PI * 0.5), 0, cos(k * PI * 0.5))
			var hit: Dictionary = p.ray(q + Vector3.UP * 1.6, q + Vector3.UP * 1.6 - n * 3.0)
			if hit.is_empty() or absf(hit.normal.y) > 0.1:
				continue
			var up: Dictionary = p.ray(hit.position + hit.normal * 0.5 + Vector3.UP * 3.0, hit.position - hit.normal * 0.5 + Vector3.UP * 3.0)
			if up.is_empty() or not w.climbable(hit.position, hit.normal) or not w.climbable(up.position, up.normal):
				continue
			var stand := on_ground(hit.position.x + hit.normal.x * 0.6, hit.position.z + hit.normal.z * 0.6)
			if p._fits(stand + Vector3.UP * 0.1) and hit.position.y > stand.y:
				return [stand, hit.normal]
	return [on_ground(0, 0), Vector3.BACK]
