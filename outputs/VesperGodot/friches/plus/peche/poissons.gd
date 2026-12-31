extends RefCounted
## Builds the fish out of table.gd: no picture, no model file. Skin, fins, eyes and lights are drawn by the
## shaders of this folder. One unit long, head towards -Z; whoever shows one gives it its size.
## build() may run on another thread; dress() puts the materials on.

const Table := preload("res://friches/plus/peche/table.gd")
const SKIN := preload("res://friches/plus/peche/ecailles.gdshader")
const FIN := preload("res://friches/plus/peche/nageoires.gdshader")
const EYE := preload("res://friches/plus/peche/oeil.gdshader")
const GEM := preload("res://friches/plus/peche/ambre.gdshader")
const AROUND := 44                     # facets around the body

static var made := {}
static var asked: Array = []
static var jobs: Array = []
static var one_at_a_time := Mutex.new()                  # key -> {mesh, kinds}


class Sheet:
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var t := PackedFloat32Array()
	var uv := PackedVector2Array()
	var uv2 := PackedVector2Array()
	var c := PackedColorArray()
	var i := PackedInt32Array()

	## A grid of points: rows x cols, normals and tangents (along the rows) taken from its neighbours.
	func grid(P: Array, rows: int, cols: int, uvs: PackedVector2Array, uv2s: PackedVector2Array, tint: PackedColorArray, closed := false, flip := false) -> void:
		var base := v.size()
		for r in rows:
			for k in cols:
				var at: Vector3 = P[r * cols + k]
				var a: Vector3 = P[mini(r + 1, rows - 1) * cols + k] - P[maxi(r - 1, 0) * cols + k]
				var ka := k - 1
				var kb := k + 1
				if closed:
					ka = cols - 2 if k == 0 else k - 1
					kb = 1 if k == cols - 1 else k + 1
				var b: Vector3 = P[r * cols + mini(kb, cols - 1)] - P[r * cols + maxi(ka, 0)]
				var m := a.cross(b)
				if m.length_squared() < 1e-16:
					m = Vector3(0, 0, -1) if r == 0 else Vector3(0, 0, 1)
				m = m.normalized() * (-1.0 if flip else 1.0)
				var tan := a.normalized() if a.length_squared() > 1e-16 else Vector3.BACK
				v.append(at)
				n.append(m)
				t.append_array([tan.x, tan.y, tan.z, 1.0])
				uv.append(uvs[r * cols + k])
				uv2.append(uv2s[r * cols + k])
				c.append(tint[r * cols + k])
		for r in rows - 1:
			for k in cols - 1:
				var q := base + r * cols + k
				if flip:
					i.append_array([q, q + cols, q + 1, q + 1, q + cols, q + cols + 1])
				else:
					i.append_array([q, q + 1, q + cols, q + 1, q + cols + 1, q + cols])

	func arrays() -> Array:
		var a := []
		a.resize(Mesh.ARRAY_MAX)
		a[Mesh.ARRAY_VERTEX] = v
		a[Mesh.ARRAY_NORMAL] = n
		a[Mesh.ARRAY_TANGENT] = t
		a[Mesh.ARRAY_TEX_UV] = uv
		a[Mesh.ARRAY_TEX_UV2] = uv2
		a[Mesh.ARRAY_COLOR] = c
		a[Mesh.ARRAY_INDEX] = i
		return a


# ---------------------------------------------------------------- numbers

## Smooth curve through [[x, y], ...] without overshoot.
static func curve(keys: Array, x: float) -> float:
	var n := keys.size()
	if x <= keys[0][0]:
		return keys[0][1]
	if x >= keys[n - 1][0]:
		return keys[n - 1][1]
	var k := 0
	while x > keys[k + 1][0]:
		k += 1
	var h: float = keys[k + 1][0] - keys[k][0]
	var s: float = (x - keys[k][0]) / h
	var d: float = (float(keys[k + 1][1]) - keys[k][1]) / h
	var m0: float = d if k == 0 else slope(d, (float(keys[k][1]) - keys[k - 1][1]) / (keys[k][0] - keys[k - 1][0]))
	var m1: float = d if k == n - 2 else slope(d, (float(keys[k + 2][1]) - keys[k + 1][1]) / (keys[k + 2][0] - keys[k + 1][0]))
	var s2: float = s * s
	var s3: float = s2 * s
	return (2 * s3 - 3 * s2 + 1) * keys[k][1] + (s3 - 2 * s2 + s) * h * m0 + (3 * s2 - 2 * s3) * keys[k + 1][1] + (s3 - s2) * h * m1


static func slope(a: float, b: float) -> float:
	return 0.0 if a * b <= 0.0 else 2.0 * a * b / (a + b)


## Height or width of the body at s, with a blunt snout.
static func girth(look: Dictionary, line: String, s: float) -> float:
	var h := curve(look[line], s)
	var b := float(look.get("snout", 0.055))
	if s < b:
		var k := 1.0 - s / b
		h = maxf(h, curve(look[line], b) * 0.94 * sqrt(1.0 - k * k))
	return h


## Place along the body -> z.
static func along(look: Dictionary, s: float) -> float:
	return -0.5 + s * float(look.body)


## A point of the skin. phi: 0 back, PI/2 left flank (+x), PI belly.
static func skin_point(look: Dictionary, s: float, phi: float) -> Vector3:
	var e := 2.0 / float(look.sq)
	var c := cos(phi)
	var q := sin(phi)
	var h := girth(look, "top" if c > 0.0 else "low", s)
	return Vector3(girth(look, "wide", s) * signf(q) * pow(absf(q), e), h * signf(c) * pow(absf(c), e), along(look, s))


# ---------------------------------------------------------------- building

## Fish that may be needed soon are made aside (10 to 30 ms each), never during a cast.
static func prepare(keys: Array) -> void:
	jobs = jobs.filter(func(j):
		var over := WorkerThreadPool.is_task_completed(j)
		if over:
			WorkerThreadPool.wait_for_task_completion(j)
		return not over)
	keys = keys.filter(func(k): return not k in asked)
	asked.append_array(keys)
	if not keys.is_empty():
		jobs.append(WorkerThreadPool.add_task(func():
			for k: String in keys:
				build(k)))


static func build(key: String) -> Dictionary:
	one_at_a_time.lock()
	var it := build_now(key)
	one_at_a_time.unlock()
	return it


static func build_now(key: String) -> Dictionary:
	if made.has(key):
		return made[key]
	var look: Dictionary = Table.LOOKS[key]
	var body := Sheet.new()
	var fins := Sheet.new()
	var eyes := Sheet.new()
	var gems := Sheet.new()
	if look.get("disc", false):
		ray_body(look, body, fins, eyes)
	else:
		trunk(look, body)
		for f: Array in look.fins:
			match f[0]:
				"back", "under":
					ridge(look, fins, f)
				"tail", "shark":
					rudder(look, fins, f)
				"pair":
					pair(look, fins, f)
		var e: Array = look.eye
		for side in [1.0, -1.0]:
			eyeball(look, eyes, e, side)
		for b: Array in look.get("barbels", []):
			for side in [1.0, -1.0]:
				var root := skin_point(look, b[0], b[1])
				root.x = absf(root.x) * side * 0.96
				var path := []
				for k in 9:
					var t := k / 8.0
					path.append(root + Vector3(side * (0.35 * t + 0.10 * sin(t * 4.0)), -0.75 * t - 0.12 * t * t, 0.30 * t * t + 0.06 * sin(t * 5.0)) * float(b[2]))
				whisker(body, path, 0.0042 if key != "ambre" else 0.0030, 0.0008)
		if look.get("legs", false):        # a gurnard walks on three free rays on each side
			for side in [1.0, -1.0]:
				for k in 3:
					var root := skin_point(look, 0.285 + 0.018 * k, 2.42)
					root.x = absf(root.x) * side * 0.96
					var path := []
					for j in 9:
						var t := j / 8.0
						path.append(root + Vector3(side * (0.55 * t - 0.25 * t * t), -0.62 * t + 0.05 * sin(t * 3.0), (-0.42 + 0.34 * k) * t + 0.25 * t * t) * 0.115)
					whisker(body, path, 0.0040, 0.0016)
		if look.get("keel", false):
			plates(look, gems)
	var mesh := ArrayMesh.new()
	var kinds := []
	for q: Array in [["skin", body], ["fin", fins], ["eye", eyes], ["gem", gems]]:
		if not (q[1] as Sheet).v.is_empty():
			mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, (q[1] as Sheet).arrays())
			kinds.append(q[0])
	mesh.custom_aabb = AABB(Vector3(-0.6, -0.5, -0.7), Vector3(1.2, 1.0, 1.4))
	made[key] = {"mesh": mesh, "kinds": kinds}
	return made[key]


static func trunk(look: Dictionary, out: Sheet) -> void:
	var rows: Array[float] = []
	var gill: float = look.gill
	for k in 34:
		rows.append(pow(k / 33.0, 1.25) * (gill + 0.03))
	for k in range(1, 43):
		rows.append(lerpf(gill + 0.03, 1.0, k / 42.0))
	var cols: int = look.cols
	var P := []
	var uvs := PackedVector2Array()
	var uv2s := PackedVector2Array()
	var tint := PackedColorArray()
	var e := 2.0 / float(look.sq)
	var mouth: Array = look.mouth
	var eye: Array = look.eye
	var row := 0.0
	var before := 0.0
	for s in rows:
		var top := girth(look, "top", s)
		var low := girth(look, "low", s)
		var wide := girth(look, "wide", s)
		var z := along(look, s)
		var around := PI * (3.0 * (wide + (top + low) * 0.5) - sqrt((3.0 * wide + (top + low) * 0.5) * (wide + 1.5 * (top + low))))
		row += (s - before) * float(look.body) * cols / maxf(around, 0.02) / 0.62
		before = s
		for k in AROUND + 1:
			var phi := TAU * k / AROUND
			var c := cos(phi)
			var q := sin(phi)
			var p := Vector3(wide * signf(q) * pow(absf(q), e), (top if c > 0.0 else low) * signf(c) * pow(absf(c), e), z)
			var near := absf(c)                # 0 on the flank, 1 on the back and the belly
			# Gill cover: a plate that swells and drops.
			var edge := gill + 0.030 * (1.0 - pow(near, 2.0)) - 0.022
			var plate := smoothstep(edge - 0.150, edge - 0.012, s) * (1.0 - smoothstep(edge - 0.004, edge + 0.010, s)) * smoothstep(1.0, 0.75, near)
			p.x *= 1.0 + 0.085 * plate
			# Socket of the eye, crease of the lips.
			var socket := Vector2(z - along(look, eye[0]), p.y - eye[1]).length() / float(eye[2])
			p.x *= 1.0 + 0.07 * exp(-pow((socket - 1.25) / 0.35, 2.0)) - 0.10 * smoothstep(1.2, 0.8, socket)
			if mouth[0] > 0.0:
				var line: float = mouth[1] + mouth[2] * s * float(look.body)
				var in_mouth := smoothstep(float(mouth[0]) * 1.05, float(mouth[0]) * 0.80, s)
				p.x *= 1.0 - 0.34 * in_mouth * exp(-pow((p.y - line) / 0.0045, 2.0))
				p.x *= 1.0 + 0.10 * in_mouth * exp(-pow((absf(p.y - line) - 0.0095) / 0.006, 2.0))
			P.append(p)
			var v := absf(k * 2.0 / AROUND - 1.0)   # 1 on the back, 0 on the belly
			uvs.append(Vector2(s, 1.0 - v))
			uv2s.append(Vector2(row, float(k) / AROUND * cols))
			tint.append(Color(1, 1.0 - 0.5 * smoothstep(edge - 0.004, edge + 0.004, s) * (1.0 - smoothstep(edge + 0.004, edge + 0.035, s)) * smoothstep(1.0, 0.75, near), 0, 1))
	out.grid(P, rows.size(), AROUND + 1, uvs, uv2s, tint, true)
	# The end of the body is closed inside the tail.
	var last := out.v.size()
	out.v.append(Vector3(0, 0, along(look, 1.0) + 0.012))
	out.n.append(Vector3.BACK)
	out.t.append_array([0, 1, 0, 1])
	out.uv.append(Vector2(1, 0.5))
	out.uv2.append(Vector2(row, 0))
	out.c.append(Color(1, 1, 0, 1))
	var ring := (rows.size() - 1) * (AROUND + 1)
	for k in AROUND:
		out.i.append_array([ring + k, last, ring + k + 1])


## One fin: a base line, the way of its first and last ray, the length of each ray.
static func membrane(out: Sheet, base: Callable, way: Callable, lengths: Array, rays: int, style: float, sweep: Vector3, side := 0.0, wave := 0.05, tail := false) -> void:
	var nu := rays * 2 + 1
	var nv := 9
	var P := []
	var uvs := PackedVector2Array()
	var uv2s := PackedVector2Array()
	var tint := PackedColorArray()
	for j in nu:
		var u := j / float(nu - 1)
		var from: Vector3 = base.call(u)
		var d: Vector3 = (way.call(u) as Vector3).normalized()
		var l := curve(lengths, u)
		var out_of := Vector3.RIGHT if side == 0.0 else d.cross((way.call(1.0) as Vector3 - way.call(0.0) as Vector3).normalized()).normalized()
		for k in nv:
			var v := k / float(nv - 1)
			var p := from + d * l * v + sweep * l * v * v
			p += out_of * l * v * v * wave * sin(u * 7.0 + v * 2.0 + style)
			P.append(p)
			uvs.append(Vector2(u, v))
			uv2s.append(Vector2(u * rays, l))
			tint.append(Color(style / 8.0, 0.0 if tail else 1.0, 0.5 + 0.5 * signf(side), 1))
	out.grid(P, nu, nv, uvs, uv2s, tint)


static func ridge(look: Dictionary, out: Sheet, f: Array) -> void:
	var up := 1.0 if f[0] == "back" else -1.0
	var line: Array = look.top if up > 0.0 else look.low
	var base := func(u: float) -> Vector3:
		var s := lerpf(f[1], f[2], u)
		return Vector3(0, up * curve(line, s) * 0.95, along(look, s))
	var way := func(u: float) -> Vector3:
		var a := deg_to_rad(lerpf(f[5], f[6], u))
		return Vector3(0, up * cos(a), sin(a))
	membrane(out, base, way, f[4], f[3], f[7] if f.size() > 7 else 0.0, Vector3(0, 0, 0.16))


static func rudder(look: Dictionary, out: Sheet, f: Array) -> void:
	var a := deg_to_rad(float(f[3]))
	var top := curve(look.top, 1.0) * 0.96
	var low := curve(look.low, 1.0) * 0.96
	var shark: bool = f[0] == "shark"
	var base := func(u: float) -> Vector3:
		var y := lerpf(-low, top, u)
		return Vector3(0, y, along(look, 1.0) - 0.020 * (1.0 - pow(absf(u * 2.0 - 1.0), 2.0)) - 0.010)
	var way := func(u: float) -> Vector3:
		var q := lerpf(-a * (1.25 if shark else 1.0), a * (0.72 if shark else 1.0), u)
		return Vector3(0, sin(q), cos(q))
	membrane(out, base, way, f[2], f[1], f[4] if f.size() > 4 else 0.0, Vector3.ZERO, 0.0, 0.03, true)


static func pair(look: Dictionary, out: Sheet, f: Array) -> void:
	for side in [1.0, -1.0]:
		var base := func(u: float) -> Vector3:
			var p := skin_point(look, float(f[1]) + 0.012 * u, float(f[2]) + 0.0)
			p.y -= float(f[3]) * u
			return Vector3(absf(p.x) * 0.93 * side, p.y, p.z)
		var way := func(u: float) -> Vector3:
			var d: Vector3 = (f[6] as Vector3).lerp(f[7], u)
			return Vector3(d.x * side, d.y, d.z)
		membrane(out, base, way, f[5], f[4], f[8] if f.size() > 8 else 0.0, Vector3(-0.10 * side, -0.05, 0.05), side, 0.07)


static func eyeball(look: Dictionary, out: Sheet, e: Array, side: float) -> void:
	# On the skin at this height: the flank is followed outwards until the height is right.
	var phi := PI * 0.5
	var h := curve(look.top, e[0])
	phi = acos(clampf(pow(clampf(float(e[1]) / h, 0.0, 1.0), float(look.sq) * 0.5), 0.0, 1.0))
	var p := skin_point(look, e[0], phi)
	var r: float = e[2]
	var out_dir := Vector3(side, 0.16, -0.18).normalized()
	globe(out, Vector3(p.x * side - side * r * 0.34, p.y, p.z), r, out_dir, 0.80)


## A ball whose picture is centred on `ahead`: UV.x = angle from there / PI, UV.y around.
static func globe(out: Sheet, at: Vector3, r: float, ahead: Vector3, flat := 1.0, tint := Color.WHITE) -> void:
	var x := ahead.cross(Vector3.UP).normalized()
	var y := x.cross(ahead).normalized()
	var P := []
	var uvs := PackedVector2Array()
	var cols := 19
	for a in 13:
		var t := PI * a / 12.0
		for k in cols:
			var q := TAU * k / (cols - 1)
			P.append(at + (ahead * cos(t) * flat + (x * cos(q) + y * sin(q)) * sin(t)) * r)
			uvs.append(Vector2(t / PI, q / TAU))
	var tints := PackedColorArray()
	tints.resize(P.size())
	tints.fill(tint)
	var first := out.v.size()
	out.grid(P, 13, cols, uvs, uvs, tints, true, true)
	# Normals of a ball, whatever the pole.
	for k in P.size():
		out.n[first + k] = ((out.v[first + k] - at) as Vector3).normalized()


static func whisker(out: Sheet, path: Array, r0: float, r1: float) -> void:
	var P := []
	var uvs := PackedVector2Array()
	var tint := PackedColorArray()
	var n := path.size()
	for k in n:
		var d: Vector3 = (path[mini(k + 1, n - 1)] - path[maxi(k - 1, 0)]).normalized()
		var x := d.cross(Vector3(0.3, 0.2, 1.0)).normalized()
		var y := d.cross(x)
		var r := lerpf(r0, r1, pow(k / float(n - 1), 0.8))
		for j in 7:
			var a := TAU * j / 6.0
			P.append(path[k] + (x * cos(a) + y * sin(a)) * r)
			uvs.append(Vector2(0.06, 0.55))
			tint.append(Color(0, 1, 0, 1))
	out.grid(P, n, 7, uvs, uvs, tint, true)


## Rows of bony plates, keeled like small roofs, for the sturgeon.
static func plates(look: Dictionary, out: Sheet) -> void:
	for line: Array in [[0.0, 0.25, 0.78, 12, 0.052, 0.036], [1.42, 0.25, 0.97, 27, 0.027, 0.034], [-1.42, 0.25, 0.97, 27, 0.027, 0.034],
			[2.42, 0.30, 0.68, 9, 0.034, 0.024], [-2.42, 0.30, 0.68, 9, 0.034, 0.024]]:
		var count: int = line[3]
		for k in count:
			var u := k / float(count - 1)
			var s := lerpf(line[1], line[2], u)
			var phi: float = line[0]
			var at := skin_point(look, s, absf(phi))
			at.x *= signf(phi) if phi != 0.0 else 0.0
			var far := skin_point(look, minf(s + 0.02, 1.0), absf(phi))
			far.x *= signf(phi) if phi != 0.0 else 0.0
			var back := (far - at).normalized()
			var normal := Vector3(sin(phi), cos(phi), 0)
			normal = (normal - back * normal.dot(back)).normalized()
			var across := back.cross(normal)
			var size := (0.55 + 0.45 * sin(PI * minf(u * 1.15 + 0.12, 1.0)))
			var l := float(line[4]) * size
			var w := float(line[5]) * size
			# Seven outline points around a crest that ends in a spur.
			var rim := [Vector2(-0.55, 0.0), Vector2(-0.30, 0.42), Vector2(0.05, 0.50), Vector2(0.38, 0.26), Vector2(0.72, 0.0), Vector2(0.38, -0.26), Vector2(0.05, -0.50), Vector2(-0.30, -0.42), Vector2(-0.55, 0.0)]
			var P := []
			var uvs := PackedVector2Array()
			var uv2s := PackedVector2Array()
			var tint := PackedColorArray()
			for ring in 4:
				var q := [1.0, 0.80, 0.42, 0.0][ring] as float
				var h := [-0.10, 0.10, 0.34, 0.52][ring] as float
				for c: Vector2 in rim:
					var g := c * q
					var up := h * w * (0.75 + 0.45 * g.x)
					P.append(at + back * (g.x + (0.16 if ring == 3 else 0.0)) * l + across * g.y * w - normal * 0.004 * size + normal * up)
					uvs.append(Vector2(g.x, g.y))
					uv2s.append(Vector2(k * 1.7 + phi * 3.1, h))
					tint.append(Color(1, 1, 1, 1))
			out.grid(P, 4, rim.size(), uvs, uv2s, tint, true, true)


## The ray: a sheet that swells in its middle and thins out into wings.
static func ray_body(look: Dictionary, body: Sheet, fins: Sheet, eyes: Sheet) -> void:
	var rings := 26
	var cols := 73
	for face in [1.0, -1.0]:
		var P := []
		var uvs := PackedVector2Array()
		var uv2s := PackedVector2Array()
		var tint := PackedColorArray()
		for a in rings:
			var r := a / float(rings - 1)
			for k in cols:
				var q := TAU * k / (cols - 1)            # 0 ahead, PI/2 right wing
				var x := sin(q)
				var z := -cos(q)
				# Outline: a soft lozenge with pointed wings and a small snout.
				var reach := 0.300 + 0.205 * pow(absf(x), 3.2) + 0.045 * pow(maxf(-z, 0.0), 10.0) - 0.035 * pow(absf(sin(2.0 * q)), 1.5)
				var flat := Vector2(x, z * (0.86 if z < 0.0 else 0.98)) * reach * r
				flat.y += 0.055 * pow(absf(x) * r, 2.0)
				var hump := exp(-pow(flat.x / 0.105, 2.0) - pow((flat.y + 0.03) / 0.200, 2.0))
				var thick := pow(maxf(1.0 - r * r, 0.0), 0.75) * 0.016 + hump * (0.052 if face > 0.0 else 0.026) * (1.0 - pow(r, 4.0))
				# The gills, five small steps on the pale side, and the ridge of the back.
				if face > 0.0:
					thick += 0.010 * exp(-pow(flat.x / 0.012, 2.0)) * smoothstep(0.30, 0.0, absf(flat.y)) * (1.0 - r)
				P.append(Vector3(flat.x, face * thick, flat.y - 0.18))
				uvs.append(Vector2(flat.y / 0.62 + 0.5, 0.5 - face * 0.5))
				uv2s.append(Vector2(flat.x, flat.y))
				tint.append(Color(0.0, 1.0, 1.0, r))
		body.grid(P, rings, cols, uvs, uv2s, tint, true, face > 0.0)
	# Tail: a whip with two small sails.
	var path := []
	for k in 22:
		var t := k / 21.0
		path.append(Vector3(0.012 * sin(t * 5.0) * t, 0.012 - 0.004 * t, 0.075 + 0.62 * t))
	whisker(body, path, 0.0150, 0.0012)
	for f: Array in [[0.30, 0.050, 7], [0.42, 0.042, 6]]:
		var base := func(u: float) -> Vector3: return Vector3(0, 0.018, f[0] + 0.045 * u)
		var way := func(u: float) -> Vector3: return Vector3(0, 0.8 - 0.3 * u, 0.5 + 0.4 * u)
		membrane(fins, base, way, [[0, f[1]], [0.4, f[1] * 1.15], [1, f[1] * 0.45]], f[2], 0.0, Vector3(0, 0, 0.2))
	for side in [1.0, -1.0]:
		globe(eyes, Vector3(0.050 * side, 0.047, -0.315), 0.0165, Vector3(0.72 * side, 0.66, -0.20).normalized(), 0.8)


# ---------------------------------------------------------------- materials

static func dress(node: MeshInstance3D, key: String) -> void:
	var it := build(key)
	var look: Dictionary = Table.LOOKS[key]
	node.mesh = it.mesh
	for k in it.kinds.size():
		var m := ShaderMaterial.new()
		var from := {}
		match it.kinds[k]:
			"skin":
				m.shader = SKIN
				from = look.skin
				m.set_shader_parameter("head", look.get("head", 0.0))
				if look.has("eye"):
					m.set_shader_parameter("mouth", Vector3(look.mouth[0], look.mouth[1], look.mouth[2]))
					m.set_shader_parameter("eye_at", Vector3(along(look, look.eye[0]), look.eye[1], look.eye[2]))
					m.set_shader_parameter("body", look.body)
					m.set_shader_parameter("gill", look.gill)
			"fin":
				m.shader = FIN
				from = look.fin
				if look.skin.has("flank"):
					m.set_shader_parameter("flesh", Color(String(look.skin.flank)).lerp(Color(String(look.skin.back)), 0.35))
			"eye":
				m.shader = EYE
				m.set_shader_parameter("iris", Color(String(look.iris)))
				m.set_shader_parameter("lamp", 1.0 if look.skin.has("lamp") else (0.6 if look.skin.has("veins") else 0.0))
			"gem":
				m.shader = GEM
		for p: String in from:
			m.set_shader_parameter(p, Color(String(from[p])) if from[p] is String else from[p])
		m.set_shader_parameter("lean", 1.0 if look.get("long", false) else 0.0)
		m.set_shader_parameter("wing", 1.0 if look.get("disc", false) else 0.0)
		node.set_surface_override_material(k, m)


static func fish(key: String) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	dress(node, key)
	return node


## Same number for every surface of a fish.
static func put(node: MeshInstance3D, name: String, value) -> void:
	for k in node.get_surface_override_material_count():
		(node.get_surface_override_material(k) as ShaderMaterial).set_shader_parameter(name, value)
