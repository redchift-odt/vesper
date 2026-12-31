extends Node3D
## She who answers from the open sea when somebody blows in the hollow rib of La Grève: thirty-six metres of
## whale, with a small wood growing on her back. The tree tops come out of the water first, then the back; she
## breathes, goes along the coast, then her tail stands up and she is gone. The auctioneer of La Criée had told
## the truth. Her local +x is the way she goes, +z the open sea or the coast, y = 0 the surface.

const LONG := 36.0                   # the same numbers as in baleine.gdshaderinc
const GIRTH := 2.9
const PACE := 3.0
const SCALE := 2.3                   # everything above is multiplied by that: 83 m from head to tail
const TURN := Vector3(20.0, 30.0, 1.22)       # she turns there, on this radius, by so much
const START := -26.0                 # head, metres along the course
const LAST := 128.0
const WOOD := [["pine", 0.44, 0.0, 0.62], ["birch", 0.36, 0.5, 0.40], ["pine", 0.53, -0.3, 0.46], ["thorn", 0.29, -0.6, 0.62], ["apple", 0.485, 0.9, 0.55],
	["birch", 0.40, -0.9, 0.31], ["thorn", 0.57, 0.5, 0.55], ["laurel", 0.33, 0.1, 0.9], ["willow", 0.385, 0.95, 0.8], ["laurel", 0.47, -0.95, 0.9], ["willow", 0.545, -0.9, 0.7], ["laurel", 0.60, 0.0, 0.8], ["willow", 0.25, 0.3, 0.7], ["laurel", 0.42, 1.1, 0.7]]

var head := -1000.0                  # metres along the course, below START: she is not there
var skin := ShaderMaterial.new()
var foam := ShaderMaterial.new()
var wood: Array = []                 # {node, u, side, turn, size}
var breath: GPUParticles3D
var blows: Array = [4.0, 34.0]       # where she breathes out (head, metres)
var told := Callable()               # told(what): "breath", "tail"


static func course(s: float, u: float) -> float:
	var up := smoothstep(-34.0, -4.0, s) * (1.0 - smoothstep(46.0, 78.0, s))
	return lerpf(-12.0, -0.40, up) + 0.22 * sin(s * 0.23) * up + 9.0 * smoothstep(0.70, 1.0, u) * exp(-pow((s - 53.0) / 10.0, 2.0))


## Seen from above: place and heading.
static func plan(s: float) -> Transform2D:
	var a := clampf((s - TURN.x) / TURN.y, 0.0, TURN.z)
	var d := Vector2(cos(a), sin(a))
	return Transform2D(d, Vector2(-d.y, d.x), Vector2(minf(s, TURN.x), 0.0) + TURN.y * Vector2(d.y, 1.0 - d.x) + d * maxf(s - TURN.x - TURN.y * TURN.z, 0.0))


static func girth(u: float) -> float:
	var h := clampf((0.30 - u) / 0.30, 0.0, 1.0)
	return GIRTH * pow(maxf(1.0 - h * h * h, 0.0), 0.62) * lerpf(1.0, 0.115, smoothstep(0.36, 0.93, u))


## Half width and height of the body at u: the tail spreads into two flukes.
static func section(u: float) -> Vector2:
	var r := girth(u)
	var fluke := smoothstep(0.905, 0.972, u)
	return Vector2(r * 1.08 + 4.4 * fluke, lerpf(r, 0.07, fluke))


## Arrays of her skin. Worked out on another thread: a few milliseconds.
static func flesh() -> Array:
	const NU := 72
	const NA := 24
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var uv := PackedVector2Array()
	var tri := PackedInt32Array()
	for i in NU + 1:
		var t := i / float(NU)
		var u := 0.98 * t
		var k := section(u) if i > 0 else Vector2(0.02, 0.02)
		var k0 := section(maxf(u - 0.008, 0.0))
		var k1 := section(minf(u + 0.008, 0.98))
		var grow := (k1 - k0) / (0.016 * LONG)
		for j in NA:
			var a := TAU * j / NA
			var c := Vector2(cos(a), sin(a))
			var p := Vector2(c.x * k.x, c.y * k.y)
			# The back is a little flat, the belly deeper; a low ridge runs behind the wood.
			if p.y > 0.0:
				p.y *= 1.0 - 0.10 * smoothstep(0.18, 0.4, u) * smoothstep(0.75, 0.6, u)
				p.y += 0.55 * exp(-pow((u - 0.70) / 0.022, 2.0)) * maxf(1.0 - absf(p.x) / 0.5, 0.0)
			var wing := smoothstep(0.90, 0.96, u)
			var back := wing * (0.050 * pow(absf(p.x) / 4.6, 1.35) - 0.010 * exp(-absf(p.x) * 3.0))
			p.y += wing * 0.30 * pow(absf(p.x) / 4.6, 2.0)
			v.append(Vector3(p.x, p.y, 0.0))
			uv.append(Vector2(u + back, j / float(NA)))
			var o := Vector2(c.x / maxf(k.x, 0.02), c.y / maxf(k.y, 0.02)).normalized()
			n.append(Vector3(o.x, o.y, clampf(absf(o.x) * grow.x + absf(o.y) * grow.y, -2.0, 2.0)).normalized())
			if i < NU:
				var q := i * NA + j
				var r := i * NA + (j + 1) % NA
				tri.append_array([q, q + NA, r, r, q + NA, r + NA])
	var data := []
	data.resize(Mesh.ARRAY_MAX)
	data[Mesh.ARRAY_VERTEX] = v
	data[Mesh.ARRAY_NORMAL] = n
	data[Mesh.ARRAY_TEX_UV] = uv
	data[Mesh.ARRAY_INDEX] = tri
	return data


## site: the place she belongs to (works/place.gd), which gives her its breaths.
func setup(site, spray: GPUParticles3D) -> void:
	visible = false
	var got := []
	var job := WorkerThreadPool.add_task(func() -> void: got.append(flesh()))
	if not site.quick:
		while not WorkerThreadPool.is_task_completed(job):
			await site.world.get_tree().process_frame
		site.clock = Time.get_ticks_usec()
	WorkerThreadPool.wait_for_task_completion(job)
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, got[0])
	await site.breath()
	var box := AABB(Vector3(-66, -16, -30), Vector3(170, 40, 150))
	skin.shader = load("res://friches/sites/works/baleine.gdshader")
	await site.breath()
	foam.shader = load("res://friches/sites/works/ecume.gdshader")
	await site.breath()
	foam.render_priority = 2
	foam.set_shader_parameter("pace", PACE)
	var body := MeshInstance3D.new()
	body.mesh = mesh
	body.material_override = skin
	var sheet := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(150, 130)
	plane.center_offset = Vector3(25, 0, 40)
	sheet.mesh = plane
	sheet.position.y = 0.07
	sheet.material_override = foam
	sheet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for m in [body, sheet]:
		m.custom_aabb = box
		m.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		add_child(m)
	scale = Vector3.ONE * SCALE
	breath = spray
	add_child(breath)
	var kinds = site.world.flora.get("kinds")
	if kinds == null:                    # a preview without its plants
		return
	for q in WOOD:
		await site.breath()
		var parts: Array = [q[0]] if q[0] in ["laurel", "willow"] else [q[0] + "_wood", q[0] + "_leaf"]
		var node := Node3D.new()
		for k: String in parts:
			if not kinds.has(k):
				continue
			await site.breath()
			var m := MeshInstance3D.new()
			m.mesh = kinds[k].lods[1].mesh.duplicate()
			for s in m.mesh.get_surface_count():
				var own: ShaderMaterial = m.mesh.surface_get_material(s).duplicate()
				own.set_shader_parameter("fade_in", Vector2.ZERO)
				own.set_shader_parameter("fade_out", Vector2(700, 740))
				m.mesh.surface_set_material(s, own)
			m.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
			node.add_child(m)
		add_child(node)
		wood.append({"node": node, "u": q[1], "side": q[2], "size": q[3], "turn": wood.size() * 2.4})


## Frame of the course on the water: x ahead, z to its side.
func on(s: float) -> Transform3D:
	var p := plan(s)
	return Transform3D(Basis(Vector3(p.x.x, 0, p.x.y), Vector3.UP, Vector3(p.y.x, 0, p.y.y)), Vector3(p.origin.x, 0, p.origin.y))


func rise() -> void:
	head = START
	visible = true
	advance(0.0)


func advance(delta: float) -> void:
	if head < START:
		return
	var before := head
	head += PACE * delta
	skin.set_shader_parameter("head", head)
	foam.set_shader_parameter("head", head)
	for t in wood:
		var s: float = head - t.u * LONG
		var y := course(s, t.u)
		var ahead := Vector2(0.4 * LONG * 0.03, course(s + 0.4 * LONG * 0.03, t.u - 0.012) - y).normalized()
		var r := girth(t.u)
		var x: float = t.side
		var top := r * 0.93 * sqrt(maxf(1.0 - pow(x / (r * 1.08), 2.0), 0.0)) - 0.12
		var up := Vector3(-ahead.y, ahead.x, 0.0)
		var lean := (up + Vector3(0, 0.6, x * 0.12)).normalized()
		var fore := lean.cross(Vector3.BACK).normalized()
		var b := Basis(fore, lean, fore.cross(lean)) * Basis(Vector3.UP, t.turn)
		t.node.transform = on(s) * Transform3D(b.scaled(Vector3.ONE * float(t.size)), Vector3(0, y, 0) + up * top + Vector3(0, 0, x))
	var nose := head - 0.15 * LONG
	breath.position = on(nose) * Vector3(0, course(nose, 0.15) + girth(0.15) * 0.9, 0)
	breath.emitting = false
	for b: float in blows:
		if head > b and head < b + PACE * 1.1:
			breath.emitting = true
		if before <= b and head > b and told.is_valid():
			told.call("breath")
	if before <= 96.0 and head > 96.0 and told.is_valid():
		told.call("tail")
	if head > LAST:
		head = -1000.0
		visible = false
