extends SceneTree
## Loads the six first-person weapons in their three states and plays every movement.
##   godot --headless --path outputs/VesperGodot -s res://friches/arms_check.gd -- [class ids]
## Checks the pieces, the line of the sights, the muzzle, the hands on their holds, the framing,
## the reticle left free and the upgrades. Prints one line per weapon, then ARMS PASS or FAIL.

const Classes := preload("res://friches/classes.gd")
const Moves := preload("res://friches/arms_moves.gd")
const Store := preload("res://friches/arms_store.gd")
const Progress := preload("res://friches/progress.gd")
const NAMES := ["breakwater", "swift", "watch", "thorn", "flare", "glacier"]
const LIMIT := 30.0              # MB of models/arms and tex/arms
const STEP := 1.0 / 60.0
const ZONES := {"climb": 1.2, "glide": 0.0, "swim": 2.2, "carve": 0.4, "gather": 0.4, "rest": 0.0, "drink": 0.55, "vault": 0.4}

var cam := Camera3D.new()
var vm
var failures: Array = []
var where := ""


func _initialize() -> void:
	call_deferred("run")


func check(ok: bool, what: String) -> void:
	if not ok:
		failures.append(where + ": " + what)
		print("  FAIL ", where, ": ", what)


func run() -> void:
	cam.fov = 74
	cam.near = 0.03
	cam.position = Vector3(0, 1.62, 0)
	root.add_child(cam)
	vm = load("res://friches/viewmodel.gd").new()
	cam.add_child(vm)
	await process_frame
	var ids: Array = []
	for a in OS.get_cmdline_user_args():
		if a.is_valid_int():
			ids.append(int(a))
	if ids.is_empty():
		ids = range(NAMES.size())
	for c: int in ids:
		weapon(c)
	weight()
	print("ARMS PASS" if failures.is_empty() else "ARMS FAIL (%d)" % failures.size())
	quit(0 if failures.is_empty() else 1)


func rest() -> void:
	for k in ["raise", "free_l", "free_r", "lower_now", "sprint_now", "wall_now", "ads", "melee", "guard", "lower", "sprint", "cast", "draw", "vault", "wall", "hand_clock", "bob"]:
		vm.set(k, 0.0)
	vm.hands = ""
	vm.reload_cycle = -1.0
	vm.shot_cycle = 1.0
	vm.inspect_t = -1.0
	vm.inspect_w = 0.0
	vm.hook_target = Vector3.INF
	vm.rounds = 1.0
	vm.loaded = true
	for i in 40:
		vm.animate(STEP)


func weapon(c: int) -> void:
	var kit: Dictionary = Classes.CLASSES[c]
	var move: Dictionary = Moves.ARMS[NAMES[c]]
	var note: Array = []
	for tier in 3:
		where = "%s %d" % [NAMES[c], tier]
		vm.tier = tier
		vm.set_model(kit.model, kit.gun, kit.color)
		vm.scoped = false
		check(vm.arm.name == NAMES[c], "wrong model " + str(vm.arm.name))
		pieces(move)
		rest()
		var cover := framing()
		check(cover > 0.055 and cover < 0.24, "covers %.1f %% of the view" % (cover * 100.0))
		sights(note, tier)
		play(move)
		note.append("%d: %.0f %%, %d k tri" % [tier, cover * 100.0, triangles() / 1000])
	upgrades(kit)
	print(NAMES[c], "  ", "  |  ".join(note))


func pieces(move: Dictionary) -> void:
	for m in ["rear", "front", "muzzle", "port"]:
		check(vm.arm.marks.has(m), "no mark " + m)
	var seen := 0
	for piece: MeshInstance3D in vm.arm.pieces:
		if piece.visible:
			seen += 1
			check(piece.material_override != null, "piece without material")
	check(seen > 3, "too few pieces")
	for hold in [move.get("hold_left", "fore"), move.get("hold_right", "grip")]:
		check(vm.arm.holds.has(hold), "no hold " + hold)
	for act in ["shot", "reload", "draw", "inspect"]:
		if not move.has(act):
			check(false, "no movement " + act)
			continue
		for key in ["left", "right"]:
			for step in move[act].get(key, []):
				check(step[1] == "away" or vm.arm.holds.has(step[1]), "%s asks for the hold %s" % [act, step[1]])
		for key in move[act].get("parts", {}):
			check(vm.arm.parts.has(key), "%s moves the missing piece %s" % [act, key])
	for table in ["turns", "ticks", "beats", "count", "squeeze"]:
		for key in move.get(table, {}):
			check(vm.arm.parts.has(key), "%s: missing piece %s" % [table, key])


## Where a point of the lens falls on the screen, in pixels of a 1080 lines image from the centre.
func pixel(p: Vector3) -> Vector2:
	return Vector2(p.x, -p.y) / maxf(-p.z, 1e-4) * (540.0 / tan(deg_to_rad(vm.LENS) * 0.5))


func sights(note: Array, tier: int) -> void:
	vm.ads = 1.0
	for i in 90:
		vm.animate(STEP)
	var worst := 0.0
	for i in 60:
		vm.animate(STEP)
		worst = maxf(worst, maxf(pixel(vm.gun.transform * vm.rear).length(), pixel(vm.gun.transform * vm.front).length()))
	check(worst < 1.0, "sights %.2f px off the axis" % worst)
	if tier == 0:
		note.append("mire %.2f px" % worst)
	vm.ads = 0.0
	rest()


## Share of the view covered at rest, and nothing under the reticle.
func framing() -> float:
	const W := 192
	const H := 108
	var grid := PackedByteArray()
	grid.resize(W * H)
	var half := tan(deg_to_rad(vm.LENS) * 0.5)
	var nearest := INF
	var list: Array = []
	for piece: MeshInstance3D in vm.arm.pieces:
		if piece.visible and piece.is_visible_in_tree():
			list.append([piece, vm.lens.global_transform.affine_inverse() * piece.global_transform])
	for q in list:
		var xf: Transform3D = q[1]
		var mesh: Mesh = q[0].mesh
		for s in mesh.get_surface_count():
			var arrays := mesh.surface_get_arrays(s)
			var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var idx: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
			var flat := PackedVector2Array()
			flat.resize(verts.size())
			for i in verts.size():
				var v := xf * verts[i]
				flat[i] = Vector2(1e6, 0) if v.z > -0.03 else Vector2(v.x, -v.y) / (-v.z * half)
			for t in range(0, idx.size(), 3):
				var a := flat[idx[t]]
				var b := flat[idx[t + 1]]
				var e := flat[idx[t + 2]]
				if a.x > 9e5 or b.x > 9e5 or e.x > 9e5:
					continue
				nearest = minf(nearest, minf(a.length(), minf(b.length(), e.length())))
				var lo := Vector2(minf(a.x, minf(b.x, e.x)), minf(a.y, minf(b.y, e.y)))
				var hi := Vector2(maxf(a.x, maxf(b.x, e.x)), maxf(a.y, maxf(b.y, e.y)))
				var x0 := clampi(int((lo.x * 9.0 / 16.0 * 0.5 + 0.5) * W), 0, W)
				var x1 := clampi(int((hi.x * 9.0 / 16.0 * 0.5 + 0.5) * W), -1, W - 1)
				var y0 := clampi(int((lo.y * 0.5 + 0.5) * H), 0, H)
				var y1 := clampi(int((hi.y * 0.5 + 0.5) * H), -1, H - 1)
				for y in range(y0, y1 + 1):
					for x in range(x0, x1 + 1):
						var c := Vector2((x + 0.5) / W * 2.0 - 1.0, (y + 0.5) / H * 2.0 - 1.0) * Vector2(16.0 / 9.0, 1.0)
						if (x1 - x0 < 1 and y1 - y0 < 1) or Geometry2D.point_is_inside_triangle(c, a, b, e):
							grid[y * W + x] = 1
	check(nearest > 0.055, "something %.3f from the reticle" % nearest)
	var n := 0
	for v in grid:
		n += v
	return float(n) / (W * H)


func triangles() -> int:
	var n := 0
	for piece: MeshInstance3D in vm.arm.pieces:
		if piece.visible:
			for s in piece.mesh.get_surface_count():
				n += (piece.mesh as ArrayMesh).surface_get_array_index_len(s) / 3
	return n


func sane(what: String) -> void:
	check(vm.gun.transform.is_finite(), what + ": weapon out of numbers")
	for hand in [vm.left, vm.right]:
		check(hand.transform.is_finite(), what + ": hand out of numbers")
	for key in vm.arm.parts:
		check((vm.arm.parts[key] as Node3D).transform.is_finite(), what + ": %s out of numbers" % key)


## Both hands sit on the holds of the weapon.
func holding(what: String) -> void:
	var move: Dictionary = vm.move
	for side in ["left", "right"]:
		var hand: Node3D = vm.left if side == "left" else vm.right
		var name: String = move.get("hold_" + side, "fore" if side == "left" else "grip")
		var h: Dictionary = vm.arm.holds[name]
		var goal: Vector3 = vm.gun.transform * ((vm.arm.parts[h.part] as Node3D).transform * (h.at as Transform3D)).origin
		check(hand.visible and hand.rig != null, "%s: %s hand missing" % [what, side])
		check(hand.position.distance_to(goal) < 0.004, "%s: %s hand %.0f mm off its hold" % [what, side, hand.position.distance_to(goal) * 1000.0])


func muzzle(what: String) -> void:
	var at: Vector3 = cam.global_transform.affine_inverse() * vm.muzzle_global()
	check(at.z < -0.25 and at.z > -2.0 and absf(at.x) < 0.7 and absf(at.y) < 0.7, "%s: muzzle at %s" % [what, at])


func sweep(key: String, seconds: float) -> void:
	var n := maxi(8, int(seconds / STEP))
	for i in n + 1:
		vm.set(key, float(i) / n)
		vm.animate(STEP)
		sane(key)


func play(move: Dictionary) -> void:
	holding("rest")
	muzzle("rest")
	for i in 4:
		vm.fire_kick()
		sweep("shot_cycle", 0.35)
	vm.shot_cycle = 1.0
	muzzle("fire")
	for i in 90:
		vm.animate(STEP)
	check(vm.kick_p.length() < 0.0015, "recoil does not settle")
	holding("after the shots")
	vm.rounds = 0.0
	sweep("reload_cycle", 1.5)
	vm.reload_cycle = -1.0
	vm.rounds = 1.0
	for i in 20:
		vm.animate(STEP)
	holding("after the reload")
	for key in vm.arm.parts:
		if key in ["Charm", "Trigger", "Spool", "Hand", "Drum", "Flares", "Board", "Pleats", "Balance"] or key.begins_with("Gear"):
			continue
		var node: Node3D = vm.arm.parts[key]
		check(node.position.distance_to(vm.arm.rest[key]) < 0.002, "%s does not come back to its place" % key)
	sweep("draw", 0.5)
	sane("draw")
	vm.draw = 0.0
	vm.inspect()
	check(vm.inspect_t >= 0.0, "inspection refused")
	for i in int(float(move.inspect.time) / STEP) + 30:
		vm.animate(STEP)
		sane("inspect")
	check(vm.inspect_t < 0.0, "inspection never ends")
	vm.inspect()
	vm.animate(STEP)
	vm.fire_kick()
	vm.shot_cycle = 0.1
	vm.animate(STEP)
	check(vm.inspect_t < 0.0, "a shot does not stop the inspection")
	vm.shot_cycle = 1.0
	for style in ["push", "raise", "slam", "throw"]:
		vm.cast_style = style
		for i in 30:
			vm.cast = 1.0 - i / 30.0
			vm.animate(STEP)
			sane(style)
		vm.cast = 0.0
	vm.hook_target = Vector3(-4, 9, -20)
	for i in 20:
		vm.animate(STEP)
	check(vm.hook_gun.visible, "no launcher while grappling")
	sane("hook")
	vm.hook_target = Vector3.INF
	for name in ZONES:
		vm.hands = name
		vm.lower = 0.35 if name == "drink" else 1.0
		vm.hand_clock = ZONES[name]
		for i in 40:
			vm.animate(STEP)
			sane(name)
		check(vm.left.visible or vm.right.visible, name + ": no hand")
		check(vm.knife.visible == (name == "carve") and vm.vial.visible == (name == "drink") and vm.bar.visible == (name == "glide"), name + ": wrong tool in hand")
	vm.hands = ""
	vm.lower = 0.0
	for key in ["sprint", "wall", "guard", "melee", "vault", "crouch", "slide", "land"]:
		sweep(key, 0.4)
		vm.set(key, 0.0)
	rest()
	holding("at the end")


func upgrades(kit: Dictionary) -> void:
	where = kit.key
	var list: Array = Classes.UPGRADES.get(kit.key, [])
	check(list.size() == 2, "two upgrades wanted")
	var last := 1.0
	for u in list:
		for key in ["name", "text", "stat", "cost", "price"]:
			check(u.has(key), "upgrade without " + key)
		for id in u.cost:
			check(Progress.LABELS.has(id), "unknown material " + id)
		var power := float(u.stat.get("damage", 1.0)) * float(u.stat.get("fire_rate", 1.0))
		check(power > last and power < 1.40, "gain of %.2f" % power)
		last = power


func weight() -> void:
	where = "weight"
	var total := 0
	for dir in ["res://friches/models/arms/", "res://friches/tex/arms/"]:
		for f in DirAccess.get_files_at(dir):
			total += FileAccess.get_file_as_bytes(dir + f).size()
	print("weight  %.1f MB" % (total / 1048576.0))
	check(total / 1048576.0 <= LIMIT, "too heavy")
