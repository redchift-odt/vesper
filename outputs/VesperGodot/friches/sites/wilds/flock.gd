extends RefCounted
## A flight: pigeons, swallows, butterflies. vol.gdshader moves every wing; here are only drawn one bird
## (or one butterfly) and kept the seconds since they were let go.

var skin: ShaderMaterial
var node: MultiMeshInstance3D
var since := 1e5
var birds := false


## homes: one Transform3D for each, z forward, where it sits (or anything when it has no perch).
func _init(site, kind: String, homes: Array, reach := 220.0) -> void:
	birds = kind != "butterfly"
	skin = site.skins.own("vol")
	skin.set_shader_parameter("moth", 0.0 if birds else 1.0)
	var mesh := bird() if birds else butterfly()
	mesh.surface_set_material(0, skin)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = mesh
	mm.instance_count = homes.size()
	var box := AABB(homes[0].origin, Vector3.ZERO)
	for i in homes.size():
		mm.set_instance_transform(i, homes[i])
		mm.set_instance_custom_data(i, Color(site.rng.randf(), site.rng.randf(), site.rng.randf(), site.rng.randf()))
		box = box.expand(homes[i].origin)
	node = MultiMeshInstance3D.new()
	node.multimesh = mm
	node.custom_aabb = box.grow(3.0)
	node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	node.visibility_range_end = reach
	site.host.add_child(node)


## Where they wheel. `box` is grown to hold the whole flight.
func circle(source: Vector3, center: Vector3, ring: Vector2, high: Vector2) -> void:
	for k in [["source", source], ["center", center], ["ring", ring], ["high", high]]:
		skin.set_shader_parameter(k[0], k[1])
	var r := ring.y * 1.3 + 3.0
	node.custom_aabb = node.custom_aabb.merge(AABB(center + Vector3(-r, high.x - 4.0, -r), Vector3(r * 2.0, high.y - high.x + 8.0, r * 2.0))).expand(source)


func set_all(values: Dictionary) -> void:
	for k in values:
		skin.set_shader_parameter(k, values[k])


func go() -> void:
	since = 0.0


func update(delta: float, night := 0.0) -> void:
	since += delta
	skin.set_shader_parameter("since", since)
	if not birds:
		skin.set_shader_parameter("night", night)


# ---------------------------------------------------------------- one of them

func bird() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	# Body: rings along z, from the tail to the beak: [z, radius, height, dark, throat].
	var rings := [[-0.17, 0.010, 0.012, 0.0, 0.0], [-0.10, 0.034, 0.004, 0.0, 0.0], [0.0, 0.055, 0.0, 0.0, 0.0], [0.07, 0.050, 0.010, 0.0, 0.5],
		[0.115, 0.031, 0.030, 0.0, 1.0], [0.145, 0.030, 0.042, 0.1, 0.4], [0.170, 0.016, 0.040, 0.3, 0.0], [0.195, 0.003, 0.034, 0.9, 0.0]]
	const N := 7
	var corner := func(i: int, k: int) -> void:
		var r: Array = rings[i]
		var a := TAU * k / N
		st.set_color(Color(0.0, r[3], r[4], 1.0))
		st.set_uv(Vector2(float(k) / N, 0.0))
		st.set_normal(Vector3(cos(a), sin(a), 0.0))
		st.add_vertex(Vector3(cos(a) * r[1], sin(a) * r[1] + r[2], r[0]))
	for i in rings.size() - 1:
		for k in N:
			for p in [[i, k], [i + 1, k], [i + 1, k + 1], [i, k], [i + 1, k + 1], [i, k + 1]]:
				corner.call(p[0], p[1])
	# Tail and wings: [across, front, back, dark at the back] at each station.
	sheet_of(st, [[0.0, -0.13, -0.25, 0.7], [0.022, -0.13, -0.255, 0.8], [0.062, -0.20, -0.235, 0.9]], 0.014, false)
	sheet_of(st, [[0.040, 0.085, -0.060, 0.05], [0.140, 0.105, -0.085, 0.45], [0.235, 0.085, -0.075, 0.7], [0.335, 0.010, -0.075, 1.0]], 0.020, true)
	return st.commit()


## The same strip on both sides. For a wing, COLOR.r is the distance to the shoulder.
func sheet_of(st: SurfaceTool, rows: Array, y: float, moving: bool) -> void:
	for d in [-1.0, 1.0]:
		for i in rows.size() - 1:
			var a: Array = rows[i]
			var b: Array = rows[i + 1]
			for p in [[a, 1], [b, 1], [b, 2], [a, 1], [b, 2], [a, 2]]:
				var r: Array = p[0]
				var far: float = r[0] - rows[0][0]
				st.set_color(Color(maxf(far, 0.0005) if moving else 0.0, r[3] if p[1] == 2 else r[3] * 0.35, 0.0, 1.0))
				st.set_uv(Vector2(r[0], r[p[1]]))
				st.set_normal(Vector3.UP)
				st.add_vertex(Vector3(d * r[0], y, r[p[1]]))


func butterfly() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for d in [-1.0, 1.0]:
		# Each wing is a fan from the shoulder: [angle from the front, length].
		for fan in [[[62.0, 0.040], [48.0, 0.066], [60.0, 0.068], [78.0, 0.056], [96.0, 0.044]], [[92.0, 0.040], [108.0, 0.052], [128.0, 0.054], [146.0, 0.046], [160.0, 0.030]]]:
			var root := Vector3(d * 0.003, 0.0, 0.008 if fan[0][0] < 80.0 else -0.004)
			for i in fan.size() - 1:
				for q in [null, fan[i], fan[i + 1]]:
					var p := root
					var uv := Vector2((i + 0.5) / (fan.size() - 1.0), 0.0)
					if q != null:
						var a := deg_to_rad(q[0])
						p += Vector3(d * sin(a), 0.0, cos(a)) * float(q[1])
						uv = Vector2(float(fan.find(q)) / (fan.size() - 1.0), 1.0)
					st.set_color(Color(maxf(absf(p.x) - 0.003, 0.0005), 0.0, 0.0, 1.0))
					st.set_uv(uv)
					st.set_normal(Vector3.UP)
					st.add_vertex(p)
	# A thin dark body.
	for k in 4:
		var a := TAU * k / 4.0
		var b := TAU * (k + 1) / 4.0
		for q in [[a, -0.022], [b, -0.022], [b, 0.018], [a, -0.022], [b, 0.018], [a, 0.018]]:
			st.set_color(Color(0.0, 1.0, 0.0, 1.0))
			st.set_uv(Vector2(0.0, 0.95))
			st.set_normal(Vector3(cos(q[0]), sin(q[0]), 0.0))
			st.add_vertex(Vector3(cos(q[0]) * 0.0028, sin(q[0]) * 0.0028, q[1]))
	return st.commit()
