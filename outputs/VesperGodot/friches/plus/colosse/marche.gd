extends RefCounted
## The walk of the Berce-Colline: where it is at any time of its two-day round, and the place of every bone.
## Everything here is a pure function of the way covered `s`, of a clock for the breath, and of a few moods:
## the same numbers always give the same creature, so that a reloaded game finds it where it was.
## The round (parcours.json) is drawn by outputs/Blender/friches/colosse_parcours.py: way, height of the
## body, one spot for each step of each foot, and the stops with their hours.
##
## A bone is a Transform3D that carries the resting body to the world: anything drawn or built in the
## coordinates of the rest pose (front = -z, soles at y = 0) follows by taking the transform of its bone.

enum { TORSO, THIGH, SHIN = 5, FOOT = 9, NECK = 13, HEAD = 21, EAR_L = 22, EAR_R = 23, BONES = 24 }
const SIDES := [["ag", -1.0, -1.0], ["ad", 1.0, -1.0], ["rg", -1.0, 1.0], ["rd", 1.0, 1.0]]    # front/rear, left/right: signs of x and z
const MIDDLE := Vector3(0, 27, 0)
const GLIDE := 0.27                 # the shoulder follows its leg, up to GLIDE_MAX metres
const GLIDE_MAX := 3.6
const RAMP := 4.0                   # seconds to leave or to come to rest
const LIFT := 4.3                   # height of a step
const TOE := 3.7
const BOW := [-15.0, -21.0, -24.0, -23.0, -20.0, -10.0, 6.0, 18.0]      # degrees per joint of the neck, head at the ground
const NOD := [-2.0, -3.0, -4.0, -5.0, -5.0, -5.0, -4.0, -3.0]           # asleep

var total := 1.0
var steps := 1
var stride := 1.0
var duty := 0.8
var day := 2056.0
var ds := 2.0
var xs := PackedFloat32Array()
var zs := PackedFloat32Array()
var ys := PackedFloat32Array()
var yaws := PackedFloat32Array()
var slopes := PackedFloat32Array()
var feet: Array[PackedFloat32Array] = []      # per leg, x, y, z, yaw, slope x, slope z of every step
var offset := PackedFloat32Array([0.25, 0.75, 0.0, 0.5])
var stops: Array = []                         # [s, arrives, leaves, what], seconds from the first midnight
var rest := PackedVector3Array()              # pivot of every bone
var upper := 12.0
var lower := 12.0
var ground := Callable()                      # height(x, z)
var bones: Array[Transform3D] = []


func open(book: Dictionary, pivots: PackedVector3Array) -> void:
	total = book.total
	steps = int(book.n)
	stride = book.stride
	duty = book.duty
	day = book.day
	ds = book.ds
	xs = PackedFloat32Array(book.x)
	zs = PackedFloat32Array(book.z)
	ys = PackedFloat32Array(book.y)
	yaws = PackedFloat32Array(book.yaw)
	slopes = PackedFloat32Array(book.pitch)
	stops = book.stops
	for i in 4:
		feet.append(PackedFloat32Array(book.feet[SIDES[i][0]]))
		offset[i] = book.offsets[SIDES[i][0]]
	rest = pivots
	upper = rest[THIGH].distance_to(rest[SHIN])
	lower = rest[SHIN].distance_to(rest[FOOT])
	bones.resize(BONES)


# ---------------------------------------------------------------- time and way



static var table := PackedFloat32Array()


static func rate(h: float) -> float:
	var along := (h - 5.4) / (20.2 - 5.4)
	var height := sin(PI * along) * 58.0 if along > -0.15 and along < 1.15 else -26.1
	var night := 1.0 - smoothstep(-11.0, -2.0, maxf(height, -26.0))
	return 24.0 / 2160.0 * lerpf(0.85, 1.9, night)


static func clock_table() -> PackedFloat32Array:
	if table.is_empty():
		table.resize(2402)
		var t := 0.0
		for i in 2402:
			table[i] = t
			for k in 4:
				t += 0.0025 / rate((i + (k + 0.5) / 4.0) / 100.0)
	return table


static func since_midnight(hour: float) -> float:
	var t := clock_table()
	var x := clampf(hour, 0.0, 24.0) * 100.0
	var i := int(x)
	return lerpf(t[i], t[i + 1], x - i)


## Seconds into the two-day round.
func moment(day_index: int, hour: float) -> float:
	return posmod(day_index, 2) * day + since_midnight(hour)


## [way covered, speed, index of the stop where it stands or -1] at a moment of the round.
func plan(t: float) -> Array:
	var first: float = stops[0][1]
	t = fposmod(t - first, day * 2.0) + first
	for i in stops.size() - 1:
		var a: Array = stops[i]
		var b: Array = stops[i + 1]
		if t <= a[2]:
			return [a[0], 0.0, i]
		if t < b[1]:
			var length: float = b[1] - a[2]
			var v: float = (b[0] - a[0]) / (length - RAMP)
			var u: float = t - a[2]
			if u < RAMP:
				return [a[0] + v * u * u / (2.0 * RAMP), v * u / RAMP, -1]
			if u > length - RAMP:
				var w := length - u
				return [b[0] - v * w * w / (2.0 * RAMP), v * w / RAMP, -1]
			return [a[0] + v * (u - RAMP * 0.5), v, -1]
	return [stops[-1][0], 0.0, 0]


## The next place of the way, from s, where the four feet are down.
func footing(s: float) -> float:
	return (ceilf((s / stride - 0.025) * 4.0) / 4.0 + 0.025) * stride


func sample(a: PackedFloat32Array, s: float) -> float:
	var x := fposmod(s, total) / ds
	var i := mini(int(x), a.size() - 1)
	return lerpf(a[i], a[(i + 1) % a.size()], x - i)


func heading(s: float) -> float:
	var x := fposmod(s, total) / ds
	var i := mini(int(x), yaws.size() - 1)
	return lerp_angle(yaws[i], yaws[(i + 1) % yaws.size()], x - i)


func middle(s: float) -> Vector3:
	return Vector3(sample(xs, s), sample(ys, s), sample(zs, s))


# ---------------------------------------------------------------- feet

## Number of the step on which a leg stands or that it is leaving; phase in it, 0 landed, `duty` lifted.
func beat(leg: int, s: float) -> Vector2:
	var u := s / stride - offset[leg]
	var k := floorf(u)
	return Vector2(k, u - k)


## [spot, yaw, slope x, slope z] of a step.
func print_of(leg: int, k: int) -> Array:
	var i := posmod(k, steps) * 6
	var f := feet[leg]
	return [Vector3(f[i], f[i + 1], f[i + 2]), f[i + 3], f[i + 4], f[i + 5]]


static func lean(sx: float, sz: float, k := 1.0) -> Basis:
	return Basis(Quaternion(Vector3.UP, Vector3(-sx * k, 1.0, -sz * k).normalized()))


func sole(leg: int, s: float) -> Transform3D:
	var b := beat(leg, s)
	var a := print_of(leg, int(b.x))
	var at: Vector3 = a[0]
	var yaw: float = a[1]
	var tilt := lean(a[2], a[3])
	var heel := 19.0 * smoothstep(duty - 0.13, duty, b.y)
	if b.y > duty:
		var n := print_of(leg, int(b.x) + 1)
		var t := (b.y - duty) / (1.0 - duty)
		var k := smoothstep(0.0, 1.0, t)
		at = a[0].lerp(n[0], k)
		var high := sin(PI * minf(t * 1.04, 1.0))
		var up := LIFT * high * high
		if ground.is_valid():       # a bank between two steps
			at.y = lerpf(at.y, maxf(at.y, ground.call(at.x, at.z)), smoothstep(0.0, 0.25, t) * (1.0 - smoothstep(0.75, 1.0, t)))
		at.y += up
		yaw = lerp_angle(yaw, n[1], k)
		tilt = tilt.slerp(lean(n[2], n[3]), k)
		heel = lerpf(19.0, -7.0, smoothstep(0.0, 0.72, t)) if t < 0.72 else lerpf(-7.0, 0.0, smoothstep(0.72, 1.0, t))
	var frame := Transform3D(tilt * Basis(Vector3.UP, yaw), at)
	if absf(heel) > 0.01:
		var toe := Vector3(0, 0, -TOE)
		frame = frame * Transform3D(Basis(), toe) * Transform3D(Basis(Vector3.RIGHT, -deg_to_rad(heel)), Vector3.ZERO) * Transform3D(Basis(), -toe)
	return frame


# ---------------------------------------------------------------- the whole creature

## Axes of a limb: y along it, x to the right of the creature.
static func limb(dir: Vector3, right: Vector3) -> Basis:
	var x := (right - dir * right.dot(dir)).normalized()
	return Basis(x, dir, x.cross(dir))


func torso(s: float, clock: float, mood: Dictionary) -> Transform3D:
	var p := s / stride * TAU
	var at := middle(s)
	var yaw := heading(s)
	var bow: float = mood.bow
	var lean_side := cos(p - 0.13)
	at += Basis(Vector3.UP, yaw) * Vector3(0.55 * lean_side, 0, 0.35 * sin(p * 2.0 + 0.6))
	at.y += -0.16 + 0.17 * cos(p * 2.0 - 0.9) + 0.07 * cos(p * 4.0 - 1.3) + 0.045 * sin(clock * TAU / 9.0) - 3.2 * bow - 1.1 * float(mood.sleep)
	var pitch := sample(slopes, s) + deg_to_rad(0.45 * sin(p * 2.0 + 0.4) - 8.5 * bow)
	var roll := deg_to_rad(-0.85 * cos(p - 0.55))
	var basis := Basis(Vector3.UP, yaw + deg_to_rad(0.7 * sin(p + 0.3))) * Basis(Vector3.RIGHT, pitch) * Basis(Vector3.BACK, roll)
	return Transform3D(basis, at) * Transform3D(Basis(), -MIDDLE)


## mood: bow (0..1, the head comes down), floor (height where the chin rests), look (yaw, pitch), sleep (0..1),
## ears (0..1, pricked), sing (0..1).
func pose(s: float, clock: float, mood: Dictionary) -> Array[Transform3D]:
	var body := torso(s, clock, mood)
	bones[TORSO] = body
	var right := body.basis.x
	var front := -body.basis.z
	for i in 4:
		var home := Vector3(rest[FOOT + i].x, 0.0, rest[FOOT + i].z)
		var foot := sole(i, s) * Transform3D(Basis(), -home)
		bones[FOOT + i] = foot
		var ankle := foot * rest[FOOT + i]
		var hip := body * rest[THIGH + i]
		var away := body.basis.inverse() * (ankle - hip)
		hip += body.basis * Vector3(clampf((away.x - (rest[FOOT + i].x - rest[THIGH + i].x)) * 0.14, -0.6, 0.6), 0, clampf(away.z * GLIDE, -GLIDE_MAX, GLIDE_MAX))
		var line := ankle - hip
		var far := line.length()
		var dir := line / far
		var most := (upper + lower) * 0.996
		var stretch := maxf(1.0, far / most)
		var a := upper * stretch
		var b := lower * stretch
		var along := clampf((a * a - b * b + far * far) / (2.0 * far), -a, a)
		var side := sqrt(maxf(a * a - along * along, 0.0))
		var ahead := (front + -foot.basis.z).normalized()
		var pole := (ahead - dir * ahead.dot(dir)).normalized()
		var knee := hip + dir * along + pole * side
		var up_rest := (rest[SHIN + i] - rest[THIGH + i]).normalized()
		var low_rest := (rest[FOOT + i] - rest[SHIN + i]).normalized()
		var stretched := Basis.from_scale(Vector3(1, stretch, 1))
		var across := pole.cross(dir)            # to the right, like body.basis.x
		if across.dot(right) < 0.0:
			across = -across
		var thigh := limb((knee - hip).normalized(), across) * stretched * limb(up_rest, Vector3.RIGHT).transposed()
		var shin := limb((ankle - knee).normalized(), across) * stretched * limb(low_rest, Vector3.RIGHT).transposed()
		bones[THIGH + i] = Transform3D(thigh, hip) * Transform3D(Basis(), -rest[THIGH + i])
		bones[SHIN + i] = Transform3D(shin, knee) * Transform3D(Basis(), -rest[SHIN + i])
	neck(body, s, clock, mood)
	return bones


func neck(body: Transform3D, s: float, clock: float, mood: Dictionary) -> void:
	var p := s / stride * TAU
	var bow: float = mood.bow
	var sleep: float = mood.sleep
	var look: Vector2 = mood.look
	var turn := clampf(angle_difference(heading(s), heading(s + 38.0)), -0.7, 0.7) * (1.0 - bow) * 0.8
	var level := -sample(slopes, s) * 0.8
	var yaws_ := PackedFloat32Array()
	var tilts := PackedFloat32Array()
	yaws_.resize(8)
	tilts.resize(8)
	for i in 8:
		var late := i * 0.24
		yaws_[i] = deg_to_rad(0.75 * sin(p - 0.7 - late)) + (turn + look.x * 0.72) / 8.0 * (0.55 + 0.9 * i / 7.0)
		tilts[i] = deg_to_rad(0.55 * sin(p * 2.0 - 0.5 - late) + 0.28 * sin(clock * TAU / 9.0 - 0.6 - late) + NOD[i] * sleep) + (level / 3.0 if i < 3 else 0.0) * (1.0 - bow) + look.y * 0.5 / 8.0
	var gain := 1.0
	if bow > 0.004:
		# The chin comes to rest on the ground, whatever the ground is.
		var low := 0.55
		var high := 1.35
		for k in 9:
			gain = (low + high) * 0.5
			var end := chain(body, yaws_, tilts, gain)
			if end.y > float(mood.floor):
				low = gain
			else:
				high = gain
	for i in 8:
		tilts[i] += deg_to_rad(BOW[i]) * bow * gain
	var m := body
	for i in 8:
		var pivot := rest[NECK + i]
		m = m * Transform3D(Basis(Vector3.UP, yaws_[i]) * Basis(Vector3.RIGHT, tilts[i]), pivot) * Transform3D(Basis(), -pivot)
		bones[NECK + i] = m
	var pivot := rest[HEAD]
	var yaw := heading(s) + turn + look.x + deg_to_rad(1.1 * sin(p - 2.7))
	var tilt := look.y + deg_to_rad(-2.0 + 1.2 * sin(p * 2.0 - 2.4) + 0.8 * sin(clock * TAU / 9.0 - 2.2) - 13.0 * sleep - 7.0 * bow + 9.0 * float(mood.sing))
	var head := Transform3D(Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, tilt) * Basis(Vector3.BACK, deg_to_rad(1.6 * sin(p - 2.2))), m * pivot) * Transform3D(Basis(), -pivot)
	bones[HEAD] = head
	var swing := 5.0 * sin(p - 3.2) + 2.2 * sin(clock * 0.61) + 1.4 * sin(clock * 1.37 + 1.0)
	var flick: float = mood.get("flick", 0.0)
	for k in 2:
		var side := -1.0 if k == 0 else 1.0
		var ear := rest[EAR_L + k]
		var open := deg_to_rad(swing * side * 0.5 - side * (26.0 * float(mood.ears) + 16.0 * flick * (1.0 if k == int(mood.get("which", 0)) else 0.2) - 5.0 * sleep) * -1.0)
		bones[EAR_L + k] = head * Transform3D(Basis(Vector3.BACK, open) * Basis(Vector3.RIGHT, deg_to_rad(3.0 * sin(p * 2.0 - 3.0))), ear) * Transform3D(Basis(), -ear)


## Where the head joint would be with that much bow.
func chain(body: Transform3D, yaws_: PackedFloat32Array, tilts: PackedFloat32Array, gain: float) -> Vector3:
	var m := body
	for i in 8:
		var pivot := rest[NECK + i]
		m = m * Transform3D(Basis(Vector3.UP, yaws_[i]) * Basis(Vector3.RIGHT, tilts[i] + deg_to_rad(BOW[i]) * gain), pivot) * Transform3D(Basis(), -pivot)
	return m * rest[HEAD]
