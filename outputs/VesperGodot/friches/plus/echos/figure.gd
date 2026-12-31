extends MeshInstance3D
## One of the people of before: a skeleton of eleven bones moved by its feet and hands, given to
## corps.gdshader limb by limb. A pose is an array of numbers so that two of them can be blended.
## Local axes: y up, looking towards +z.

# hips, lean (pitch, twist, roll), left hand, right hand, left foot, right foot, head (pitch, yaw, roll), foot pitch L/R, lift, tip
enum {HIPS, LEAN, HAND_L, HAND_R, FOOT_L, FOOT_R, HEAD, ROLL, FLY}
const THIGH := 0.445
const SHIN := 0.435
const ARM := 0.285
const FORE := 0.255
const REST := [Vector3(0, 0.93, 0), Vector3.ZERO, Vector3(0.27, 0.86, 0.06), Vector3(-0.27, 0.86, 0.06), Vector3(0.10, 0.075, 0), Vector3(-0.10, 0.075, 0),
	Vector3.ZERO, Vector3.ZERO, Vector3.ZERO]

var game
var tall := 1.0
var wear := ""                         # words: coat, dress, hat, cap, bun, pack
var hold := ""                         # plank, violin, stick, lamp, box
var acts: Array = []                   # [[seconds or 0 for "until done", name, argument], ...]
var home := Vector2.ZERO               # where the scene puts it
var home_yaw := 0.0
var up := 0.0                          # standing on something
var spot := Vector2.ZERO               # where it is now, in the axes of the scene
var yaw := 0.0
var ground := 0.0
var step := 0
var since := 0.0
var phase := 0.0
var from_pose: Array = []
var from_spot := Vector2.ZERO
var from_yaw := 0.0
var mix := 1.0
var pose: Array = REST.duplicate()
var a := PackedVector4Array()
var b := PackedVector4Array()
var glass := ShaderMaterial.new()
var rng := RandomNumberGenerator.new()


func setup(owner, data: Dictionary, number: int) -> void:
	game = owner
	tall = data.get("tall", 1.0)
	wear = data.get("wear", "")
	hold = data.get("hold", "")
	acts = data.acts
	home = data.at
	home_yaw = data.get("yaw", 0.0)
	up = data.get("up", 0.0)
	rng.seed = number * 77 + 5
	phase = rng.randf() * 10.0
	var box := BoxMesh.new()
	box.size = Vector3(2.0, 2.4, 2.0)
	mesh = box
	custom_aabb = AABB(Vector3(-1, -0.1, -1), Vector3(2, 2.4, 2))
	# The box sits around the body while the node stays at its feet.
	var arrays := box.get_mesh_arrays()
	var moved: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	for i in moved.size():
		moved[i].y += 1.1
	arrays[Mesh.ARRAY_VERTEX] = moved
	mesh = ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	glass.shader = preload("res://friches/plus/echos/corps.gdshader")
	glass.set_shader_parameter("seed", rng.randf() * 20.0)
	material_override = glass
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	a.resize(22)
	b.resize(22)
	restart()


func restart() -> void:
	step = 0
	since = 0.0
	mix = 1.0
	spot = home
	yaw = home_yaw
	from_spot = home
	from_yaw = home_yaw
	pose = REST.duplicate()
	if not acts.is_empty():
		pose = think(acts[0], 0.0)


## One more moment of its act; frozen: it holds the first pose.
func live(delta: float) -> void:
	if acts.is_empty():
		return
	since += delta
	mix = minf(1.0, mix + delta / 0.55)
	var act: Array = acts[step]
	if step < acts.size() - 1 and since >= length(act):
		since -= length(act)
		step += 1
		from_pose = pose.duplicate()
		from_spot = spot
		from_yaw = yaw
		mix = 0.0
		act = acts[step]
	var next := think(act, since)
	if mix < 1.0 and not from_pose.is_empty():
		var k := smoothstep(0.0, 1.0, mix)
		for i in next.size():
			next[i] = (from_pose[i] as Vector3).lerp(next[i], k)
	pose = next


func length(act: Array) -> float:
	if act[0] > 0.0:
		return act[0]
	if act[1] in ["walk", "run", "carry"]:
		return from_spot.distance_to(act[2]) / pace(act[1])
	return INF


func pace(name: String) -> float:
	return {"walk": 1.15, "carry": 0.95, "run": 3.7}.get(name, 1.0) * lerpf(0.75, 1.0, tall)


func turn_to(way: Vector2, k := 1.0) -> void:
	if way.length() > 0.01:
		yaw = lerp_angle(from_yaw, atan2(way.x, way.y), k)


## The legs of someone who goes at `speed`; `run` in metres walked.
func gait(p: Array, run: float, speed: float) -> void:
	var fast := smoothstep(2.0, 3.6, speed)
	var half := lerpf(0.30, 0.46, fast) * clampf(speed / 1.1, 0.25, 1.0)
	var full := half * lerpf(4.0, 5.6, fast)
	for side in 2:
		var u := fposmod(run / full / tall + 0.5 * side, 1.0)
		var stance := lerpf(0.55, 0.36, fast)
		var foot := Vector3(0.09 if side == 0 else -0.09, 0.075, 0)
		var pitch := 0.0
		if u < stance:
			foot.z = lerpf(half, -half, u / stance)
			pitch = lerpf(-0.25, 0.35, u / stance)
		else:
			var k := (u - stance) / (1.0 - stance)
			foot.z = lerpf(-half, half, smoothstep(0.0, 1.0, k))
			foot.y += sin(k * PI) * lerpf(0.13, 0.38, fast)
			pitch = lerpf(0.9, -0.3, k)
		p[FOOT_L + side] = foot
		if side == 0:
			p[ROLL].x = pitch
		else:
			p[ROLL].y = pitch
	var turn := run / full / tall * TAU
	p[HIPS].y += -0.02 - 0.05 * fast + absf(sin(turn)) * lerpf(0.02, 0.06, fast)
	p[LEAN] += Vector3(lerpf(0.04, 0.22, fast), sin(turn) * 0.10, 0)
	var swing := lerpf(0.20, 0.34, fast) * clampf(speed / 1.1, 0.3, 1.0)
	for side in 2:
		var s := cos(turn) * (-1.0 if side == 0 else 1.0)
		p[HAND_L + side] = Vector3((0.24 if side == 0 else -0.24), lerpf(0.90, 1.12, fast) + absf(s) * 0.05, 0.05 + s * swing + 0.10 * fast)


func think(act: Array, t: float) -> Array:
	var p := REST.duplicate()
	var beat := t + phase
	p[HIPS].y += sin(beat * 1.5) * 0.006
	p[LEAN] += Vector3(0.02 + sin(beat * 1.5) * 0.010, sin(beat * 0.37) * 0.06, sin(beat * 0.43) * 0.018)
	p[HEAD] = Vector3(sin(beat * 0.31) * 0.06, sin(beat * 0.53) * 0.28 * smoothstep(0.2, 0.9, sin(beat * 0.21)), 0)
	p[HIPS].x += sin(beat * 0.43) * 0.018
	var arg = act[2] if act.size() > 2 else null
	match act[1]:
		"walk", "run", "carry":
			var way: Vector2 = arg - from_spot
			var speed := pace(act[1])
			var done := minf(t * speed, way.length())
			spot = from_spot + way.normalized() * done
			turn_to(way, smoothstep(0.0, 0.5, t))
			gait(p, done + phase, speed if done < way.length() else 0.0)
			if act[1] == "carry":
				p[HAND_L] = Vector3(0.24, 1.02, 0.34)
				p[HAND_R] = Vector3(-0.24, 1.02, 0.34)
				p[LEAN].x -= 0.08
		"turn":                                   # argument: the way to look, in the axes of the scene
			yaw = lerp_angle(from_yaw, arg, smoothstep(0.0, 0.9, t))
			if t < 0.8:
				gait(p, t * 0.5, 0.35)
		"lever":                                  # pulls a big lever towards itself, again and again
			var u := fposmod(t / 3.4, 1.0)
			var k := smoothstep(0.10, 0.45, u) - smoothstep(0.70, 0.98, u)
			p[HAND_R] = Vector3(-0.10, lerpf(1.22, 0.98, k), lerpf(0.55, 0.20, k))
			p[HAND_L] = p[HAND_R] + Vector3(0.10, -0.10, 0.0)
			p[LEAN].x = lerpf(0.26, -0.16, k)
			p[HIPS] += Vector3(0, -0.05, lerpf(0.05, -0.12, k))
			p[FOOT_L] = Vector3(0.12, 0.075, 0.22)
			p[FOOT_R] = Vector3(-0.12, 0.075, -0.20)
		"crank":                                  # turns a wheel
			var w := t * 2.3
			p[HAND_R] = Vector3(-0.08, 1.16 + sin(w) * 0.20, 0.42 + cos(w) * 0.05) + Vector3(cos(w) * 0.20, 0, 0)
			p[HAND_L] = Vector3(0.10, 1.16 - sin(w) * 0.20, 0.42) - Vector3(cos(w) * 0.20, 0, 0)
			p[LEAN] = Vector3(0.14 + sin(w) * 0.06, cos(w) * 0.12, 0)
			p[HIPS].y -= 0.04 + 0.03 * sin(w)
			p[FOOT_L] = Vector3(0.17, 0.075, 0.10)
			p[FOOT_R] = Vector3(-0.17, 0.075, -0.12)
		"wave":
			p[HAND_R] = Vector3(-0.34 - sin(t * 6.5) * 0.13, 1.90, 0.14)
			p[LEAN].z += 0.05
			p[HEAD] = Vector3(-0.12, 0, 0.06)
		"small_wave":
			p[HAND_R] = Vector3(-0.28 - sin(t * 8.0) * 0.07, 1.46, 0.24)
			p[HEAD] = Vector3(-0.05, 0, 0.10)
		"point":                                  # argument: how high
			var up: float = arg if arg != null else 0.9
			p[HAND_R] = Vector3(-0.16, 1.40 + sin(up) * 0.55, cos(up) * 0.52)
			p[HEAD] = Vector3(-up * 0.6, 0, 0)
			p[LEAN].x = -up * 0.10
		"gaze":                                   # argument: how high; hands behind the back
			var up: float = arg if arg != null else 0.3
			p[HEAD] = Vector3(-up, sin(beat * 0.3) * 0.12, 0)
			p[HAND_L] = Vector3(0.05, 0.98, -0.18)
			p[HAND_R] = Vector3(-0.05, 0.96, -0.18)
			p[LEAN].x = -up * 0.10
		"shade":                                  # a hand above the eyes, looking far
			p[HAND_R] = Vector3(-0.13, 1.64, 0.17)
			p[HEAD] = Vector3(0.0, sin(beat * 0.5) * 0.25, 0)
		"cry":                                    # calls out to a crowd
			var k := 0.5 + 0.5 * sin(t * 1.9)
			p[HAND_R] = Vector3(-0.36, lerpf(1.30, 1.78, k), 0.30)
			p[HAND_L] = Vector3(0.40, lerpf(1.40, 1.14, k), 0.28)
			p[HEAD] = Vector3(-0.18, sin(t * 0.8) * 0.45, 0)
			p[LEAN].y = sin(t * 0.8) * 0.25
		"cheer":
			var k := absf(sin(t * 4.6 + phase))
			p[HAND_R] = Vector3(-0.24, 1.72 + k * 0.14, 0.16)
			p[HAND_L] = Vector3(0.24, 1.70 + k * 0.12, 0.16)
			p[HIPS].y -= 0.03 * (1.0 - k)
			p[FLY].x = maxf(0.0, k - 0.6) * 0.12
			p[HEAD].x = -0.15
		"talk":                                   # hands that speak a little
			p[HAND_R] = Vector3(-0.22, 1.14 + sin(beat * 2.1) * 0.10, 0.30 + sin(beat * 1.3) * 0.05)
			p[HEAD] += Vector3(sin(beat * 2.7) * 0.07, 0, 0)
		"listen":
			p[HAND_L] = Vector3(0.02, 1.08, 0.20)
			p[HAND_R] = Vector3(-0.04, 1.04, 0.22)
			p[HEAD] += Vector3(0.05 + sin(beat * 1.1) * 0.04, 0, 0.08)
		"sit":                                    # argument: height of the seat
			var seat: float = arg if arg != null else 0.46
			p[HIPS] = Vector3(0, seat + 0.09, 0)
			p[FOOT_L] = Vector3(0.12, 0.075, 0.42)
			p[FOOT_R] = Vector3(-0.12, 0.075, 0.38)
			p[HAND_L] = Vector3(0.14, seat + 0.22, 0.30)
			p[HAND_R] = Vector3(-0.14, seat + 0.22, 0.30)
			p[LEAN].x = 0.12
		"plant":                                  # on its knees, a hand in the earth
			var k := sin(t * 1.6)
			p[HIPS] = Vector3(0, 0.44, -0.10)
			p[LEAN].x = 0.62 + 0.08 * k
			p[FOOT_L] = Vector3(0.13, 0.10, -0.42)
			p[FOOT_R] = Vector3(-0.13, 0.10, -0.42)
			p[ROLL] = Vector3(1.3, 1.3, 0)
			p[HAND_R] = Vector3(-0.12, 0.10 + 0.06 * k, 0.46)
			p[HAND_L] = Vector3(0.14, 0.08, 0.40 + 0.05 * k)
			p[HEAD] = Vector3(0.25, 0, 0)
		"violin":
			var k := sin(t * 3.3) * 0.7 + sin(t * 7.1) * 0.3
			p[HAND_L] = Vector3(0.36, 1.38, 0.40)
			p[HAND_R] = Vector3(0.02 - 0.17 * k - 0.10, 1.36 - 0.10 * k, 0.36)
			p[HEAD] = Vector3(0.14, 0.35, -0.24)
			p[LEAN] += Vector3(sin(t * 1.65) * 0.05, sin(t * 1.65) * 0.14, sin(t * 0.8) * 0.05)
			p[HIPS].x += sin(t * 1.65) * 0.03
		"dance":                                  # argument: [centre, half of the turn, role]; a slow waltz
			var w := t * 0.95 + float(arg[1])
			spot = arg[0] + Vector2.from_angle(w) * 0.27
			yaw = atan2(-cos(w), -sin(w))
			gait(p, t * 0.75 + arg[1] * 0.4, 0.75)
			p[HIPS].y += absf(sin(t * 2.85)) * 0.02 - 0.015
			p[LEAN] = Vector3(-0.02, 0, sin(t * 1.4) * 0.06)
			if arg[2] == 0:
				p[HAND_R] = Vector3(-0.10, 1.14, 0.36)
				p[HAND_L] = Vector3(0.48, 1.42, 0.27)
			else:
				p[HAND_L] = Vector3(0.12, 1.42, 0.34)
				p[HAND_R] = Vector3(-0.48, 1.42, 0.27)
			p[HEAD] = Vector3(0.12, 0.2, 0.16)
		"round":                                  # argument: [centre, radius, place on the circle, metres per second, holding hands]
			var speed: float = arg[3]
			var w: float = t * speed / arg[1] + arg[2]
			spot = arg[0] + Vector2.from_angle(w) * arg[1]
			gait(p, t * absf(speed) + phase, absf(speed))
			if arg[4]:
				yaw = atan2(-cos(w), -sin(w)) - signf(speed) * 0.12        # turned towards the middle, going sideways
				p[HAND_L] = Vector3(0.70, 1.10 + 0.05 * sin(t * 3.6), 0.10)
				p[HAND_R] = Vector3(-0.70, 1.10 + 0.05 * sin(t * 3.6), 0.10)
				p[HEAD] = Vector3(-0.12, 0.3, 0)
				p[FLY].x = absf(sin(t * 3.6)) * 0.05
			else:
				yaw = atan2(-sin(w), cos(w)) if speed > 0.0 else atan2(sin(w), -cos(w))
		"dive":                                   # argument: metres ahead; a run-up, a leap, gone
			var k := clampf(t / 1.25, 0.0, 1.0)
			var ahead := Vector2(sin(from_yaw), cos(from_yaw))
			spot = from_spot + ahead * float(arg) * k
			p[FLY] = Vector3(1.5 * sin(PI * minf(k * 0.75, 1.0)) * smoothstep(0.0, 0.15, k), lerpf(-0.1, 2.5, smoothstep(0.1, 1.0, k)), smoothstep(0.75, 1.0, k))
			p[HAND_L] = Vector3(0.10, 1.95, 0.10)
			p[HAND_R] = Vector3(-0.10, 1.95, 0.10)
			p[FOOT_L] = Vector3(0.07, 0.075, -0.05)
			p[FOOT_R] = Vector3(-0.07, 0.075, -0.05)
			p[ROLL] = Vector3(1.0, 1.0, 0) * k
		"key":                                    # looks at something small in its hand
			p[HAND_R] = Vector3(-0.06, 1.18, 0.27)
			p[HAND_L] = Vector3(0.06, 1.10, 0.24)
			p[HEAD] = Vector3(0.42, 0, 0)
	return p


static func bend(from: Vector3, to: Vector3, one: float, two: float, pole: Vector3) -> Array:
	var way := to - from
	var far := clampf(way.length(), 0.06, one + two - 0.004)
	var dir := way.normalized() if way.length() > 0.001 else Vector3.DOWN
	var x := (one * one - two * two + far * far) / (2.0 * far)
	var side := pole - dir * pole.dot(dir)
	side = side.normalized() if side.length() > 0.001 else Vector3.RIGHT
	return [from + dir * x + side * sqrt(maxf(one * one - x * x, 0.0)), from + dir * far]


func limb(i: int, p: Vector3, r: float, q: Vector3, s: float) -> void:
	a[i] = Vector4(p.x, p.y, p.z, r)
	b[i] = Vector4(q.x, q.y, q.z, s)


## From the pose to the limbs.
func show_pose() -> void:
	var p := pose
	var lean := Basis.from_euler(Vector3(p[LEAN].x, p[LEAN].y, p[LEAN].z))
	var hips: Vector3 = p[HIPS]
	var chest := hips + lean * Vector3(0, 0.36, 0)
	var neck := chest + lean * Vector3(0, 0.17, 0)
	var nod := lean * Basis.from_euler(Vector3(p[HEAD].x, p[HEAD].y, p[HEAD].z))
	var skull := neck + nod * Vector3(0, 0.135, 0.018)
	var top := skull + nod * Vector3(0, 0.075, -0.012)
	var small := clampf((1.0 - tall) * 1.4, 0.0, 0.5)             # children have bigger heads
	var n := 0
	limb(0, hips + Vector3(0, -0.02, 0), 0.115, chest + lean * Vector3(0, -0.02, 0), 0.125)
	limb(1, chest + lean * Vector3(0.125, 0.10, 0), 0.062, chest + lean * Vector3(-0.125, 0.10, 0), 0.062)
	limb(2, chest + lean * Vector3(0, 0.12, 0), 0.055, neck + nod * Vector3(0, 0.05, 0), 0.045)
	limb(3, skull + nod * Vector3(0, -0.045, 0.035), 0.052 * (1.0 + small), top, 0.093 * (1.0 + small))
	n = 4
	for side in 2:
		var s := 1.0 if side == 0 else -1.0
		var shoulder := chest + lean * Vector3(s * 0.175, 0.09, 0)
		var arm := bend(shoulder, p[HAND_L + side], ARM, FORE, lean * Vector3(s * 0.55, -0.6, -0.75))
		limb(n, shoulder, 0.050, arm[0], 0.040)
		limb(n + 1, arm[0], 0.040, arm[1], 0.028)
		var palm: Vector3 = arm[1] + ((arm[1] - arm[0]) as Vector3).normalized() * 0.075
		limb(n + 2, arm[1], 0.030, palm, 0.026)
		var hip := hips + Vector3(s * 0.085, -0.03, 0)
		var leg := bend(hip, p[FOOT_L + side], THIGH, SHIN, Vector3(s * 0.12, 0.0, 1.0))
		limb(n + 3, hip, 0.082, leg[0], 0.056)
		limb(n + 4, leg[0], 0.055, leg[1], 0.043)
		var pitch: float = p[ROLL].x if side == 0 else p[ROLL].y
		limb(n + 5, leg[1] + Vector3(0, -0.03, -0.02), 0.036, leg[1] + Basis(Vector3.RIGHT, pitch) * Vector3(s * 0.02, -0.035, 0.145), 0.030)
		n += 6
	var hand_l: Vector3 = Vector3(b[6].x, b[6].y, b[6].z)
	var hand_r: Vector3 = Vector3(b[12].x, b[12].y, b[12].z)
	var knees := (Vector3(b[7].x, b[7].y, b[7].z) + Vector3(b[13].x, b[13].y, b[13].z)) * 0.5
	var hem := Vector4.ZERO
	if "dress" in wear or "coat" in wear:
		var long := 1.28 if "dress" in wear else 0.95
		var low := hips + (knees - hips) * long + Vector3(0, 0, -0.03)
		var ankles: Vector3 = ((p[FOOT_L] + p[FOOT_R]) as Vector3) * 0.5
		if "dress" in wear:                        # below the knees the cloth hangs, it does not follow the shin
			low.z = lerpf(low.z, ankles.z, 0.4)
		low.y = maxf(low.y, 0.10)
		var stride: float = absf(p[FOOT_L].z - p[FOOT_R].z)
		hem = Vector4(low.x, low.y, low.z, (0.235 if "dress" in wear else 0.185) + stride * 0.10)
		var belt := hips + lean * Vector3(0, 0.10, 0)
		glass.set_shader_parameter("waist", Vector4(belt.x, belt.y, belt.z, 0.118))
	else:                                          # a loose shirt
		var belt := hips + lean * Vector3(0, 0.22, 0)
		var low := hips + ((knees - hips) * 0.36) + Vector3(0, 0, -0.01)
		hem = Vector4(low.x, low.y, low.z, 0.158 + absf(p[FOOT_L].z - p[FOOT_R].z) * 0.05)
		glass.set_shader_parameter("waist", Vector4(belt.x, belt.y, belt.z, 0.128))
	glass.set_shader_parameter("hem", hem)
	if "bun" in wear:
		limb(n, top + nod * Vector3(0, 0.055, -0.085), 0.045, top + nod * Vector3(0, 0.075, -0.10), 0.040)
		n += 1
	if "hair" in wear:
		limb(n, top + nod * Vector3(0, 0.0, -0.04), 0.085, chest + lean * Vector3(0, 0.05, -0.12), 0.045)
		n += 1
	if "cap" in wear:
		limb(n, top + nod * Vector3(0, 0.05, 0.02), 0.080, top + nod * Vector3(0, 0.045, 0.12), 0.030)
		n += 1
	if "pack" in wear:
		limb(n, chest + lean * Vector3(0, 0.05, -0.19), 0.105, hips + lean * Vector3(0, 0.10, -0.20), 0.120)
		n += 1
	var hat := Vector4.ZERO
	if "hat" in wear:
		var at := top + nod * Vector3(0, 0.055, 0)
		hat = Vector4(at.x, at.y, at.z, 0.185)
		limb(n, at, 0.088, at + nod * Vector3(0, 0.055, 0), 0.072)
		n += 1
	match hold:
		"plank":
			var side := (hand_l - hand_r).normalized()
			limb(n, hand_r - side * 0.45 + Vector3(0, 0.05, 0), 0.030, hand_l + side * 0.45 + Vector3(0, 0.05, 0), 0.030)
			limb(n + 1, hand_r - side * 0.45 + Vector3(0, 0.06, 0.16), 0.028, hand_l + side * 0.45 + Vector3(0, 0.06, 0.16), 0.028)
			n += 2
		"violin":
			var chin := neck + nod * Vector3(0.10, 0.0, 0.10)
			limb(n, chin, 0.062, chin.lerp(hand_l, 0.55), 0.045)
			limb(n + 1, chin.lerp(hand_l, 0.55), 0.016, hand_l + (hand_l - chin).normalized() * 0.10, 0.014)
			limb(n + 2, hand_r, 0.010, hand_r + (chin.lerp(hand_l, 0.45) + Vector3(0, 0.05, 0) - hand_r).normalized() * 0.60, 0.007)
			n += 3
		"stick":
			limb(n, hand_r + Vector3(0, 0.12, 0.02), 0.016, Vector3(hand_r.x - 0.02, 0.0, hand_r.z + 0.05), 0.012)
			n += 1
		"lamp":
			limb(n, hand_r + Vector3(0, -0.10, 0), 0.055, hand_r + Vector3(0, -0.16, 0), 0.060)
			n += 1
		"box":
			limb(n, (hand_l + hand_r) * 0.5 + Vector3(0.10, 0.04, 0.05), 0.11, (hand_l + hand_r) * 0.5 + Vector3(-0.10, 0.04, 0.05), 0.11)
			n += 1
		"spade":
			limb(n, hand_r + Vector3(0, 0.05, 0), 0.016, hand_r + Vector3(0.05, -0.12, 0.10), 0.040)
			n += 1
	glass.set_shader_parameter("from_end", a)
	glass.set_shader_parameter("to_end", b)
	glass.set_shader_parameter("limbs", n)
	glass.set_shader_parameter("brim", hat)
	glass.set_shader_parameter("crown", nod * Vector3.UP)
	var fly: Vector3 = p[FLY]
	position = Vector3(spot.x, ground + up + fly.x, spot.y)
	basis = Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, fly.y) * Basis.from_scale(Vector3.ONE * tall)


## there: how much of it is here; awake: frozen or alive.
func light(there: float, awake: float) -> void:
	visible = there > 0.01
	glass.set_shader_parameter("there", there * (1.0 - pose[FLY].z))
	glass.set_shader_parameter("awake", awake)
