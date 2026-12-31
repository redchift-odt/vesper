extends RefCounted
## Procedural animation of a creature: feet planted in the world with IK, gaits whose stride
## follows the speed, keyframed pose clips passed through springs (weight, overshoot), tail and
## neck inertia, gaze, breathing, blinking, hits. Bones have identity rest rotations, so a bone
## basis in model space is simply the rotation applied to its rest shape.

const Model := preload("res://friches/beast_model.gd")

signal footfall(index: int, at: Vector3, weight: float)

## Pose channels: metres and radians, all 0 at rest. pitch > 0 lifts the nose.
const CH := ["x", "y", "z", "pitch", "roll", "yaw", "chest_p", "chest_y", "neck_p", "neck_y", "head_p", "head_y", "head_r", "jaw",
	"tail_p", "tail_y", "tail_c", "mand", "lid", "loose", "gaze", "ears",
	"fl_x", "fl_y", "fl_z", "fr_x", "fr_y", "fr_z", "hl_x", "hl_y", "hl_z", "hr_x", "hr_y", "hr_z", "fold", "flap", "wing_p"]
## Added for creatures with arms (cr right, cl left: place, pitch, yaw, twist, opening) or a borrowed house (ho).
const MORE := ["cr_x", "cr_y", "cr_z", "cr_p", "cr_w", "cr_t", "cr_o", "cl_x", "cl_y", "cl_z", "cl_p", "cl_w", "cl_t", "cl_o", "ho_p", "ho_r", "ho_y", "ho_z"]
const STIFF := {"cr_o": 24.0, "cl_o": 26.0, "ho_p": 10.0, "ho_r": 10.0, "ho_y": 10.0, "ho_z": 10.0, "cr_y": 14.0, "jaw": 26.0, "mand": 22.0, "roll": 11.0, "y": 13.0, "pitch": 13.0, "tail_y": 9.0, "tail_p": 8.0, "head_y": 16.0, "neck_y": 13.0, "loose": 14.0, "lid": 30.0, "fold": 7.0, "gaze": 9.0}
const LEGS := ["fl", "fr", "hl", "hr"]

## mass: slower springs and heavier steps. cadence: stride frequency. bounce, sway: body motion.
const TUNE := {
	"broussard": {"mass": 1.0, "cadence": 1.0, "bounce": 1.0, "sway": 1.0, "jaw": 0.0, "step": 1.0, "crouch": 0.85, "lean": 0.9},
	"verrelame": {"mass": 0.45, "cadence": 0.95, "bounce": 1.2, "sway": 0.7, "jaw": -0.16, "step": 0.35, "crouch": 1.0, "lean": 1.3},
	"couronne": {"mass": 0.7, "cadence": 0.85, "bounce": 1.0, "sway": 0.5, "jaw": -0.13, "step": 0.6, "crouch": 0.9, "lean": 1.0},
	"vouivre": {"mass": 0.6, "cadence": 0.9, "bounce": 1.1, "sway": 1.2, "jaw": -0.10, "step": 0.5, "crouch": 0.8, "lean": 1.0},
	"mange_pierre": {"mass": 1.2, "cadence": 1.0, "bounce": 0.8, "sway": 1.5, "jaw": -0.06, "step": 1.0, "crouch": 0.6, "lean": 0.6},
	"porte_epave": {"mass": 1.1, "cadence": 1.25, "bounce": 0.6, "sway": 0.8, "jaw": 0.0, "step": 0.8, "crouch": 0.3, "lean": 0.5, "look": Vector2(0.16, 0.26)},
	"sauteur": {"mass": 0.15, "cadence": 1.0, "bounce": 1.0, "sway": 0.5, "jaw": -0.10, "step": 0.0, "crouch": 1.0, "lean": 0.5},
	"pinceur": {"mass": 0.12, "cadence": 1.6, "bounce": 0.7, "sway": 0.5, "jaw": 0.0, "step": 0.0, "crouch": 0.4, "lean": 0.4},
	"gresillon": {"mass": 0.12, "cadence": 1.25, "bounce": 0.6, "sway": 1.7, "jaw": -0.12, "step": 0.0, "crouch": 0.7, "lean": 0.4},
	"glaneur": {"mass": 0.15, "cadence": 1.0, "bounce": 1.0, "sway": 0.8, "jaw": -0.06, "step": 0.0, "crouch": 1.0, "lean": 0.5},
}


class Leg:
	var ids := PackedInt32Array()       # up, lo, ft, to
	var tag := ""
	var front := true
	var side := 1.0
	var a := Vector3.ZERO
	var b := Vector3.ZERO
	var c := Vector3.ZERO
	var d := Vector3.ZERO
	var pole := Vector3.FORWARD         # knee direction, body space
	var n_up := Basis()                 # rest frames of the segments
	var n_lo := Basis()
	var l1 := 1.0
	var l2 := 1.0
	var reach := 1.0
	var home := Vector3.ZERO            # rest foot on the ground, body space
	var plant := Vector3.ZERO
	var from := Vector3.ZERO
	var t := -1.0                       # -1 planted, else progress of the step
	var dur := 0.4
	var phase := 0.0
	var done := false
	var foot := Vector3.ZERO            # current foot, world space
	var normal := Vector3.UP
	var stand := Vector3.ZERO           # home when still
	var stride := Vector3.ZERO          # home when moving: under the hip, where the reach is longest
	var half := 0.5                     # how far the foot can stay planted on each side of it


## A limb that never carries the body: two-bone IK towards a place held in front of the chest.
class Arm:
	var ids := PackedInt32Array()       # upper arm, forearm, hand, moving finger
	var tag := ""
	var c := Vector3.ZERO
	var dir := Vector3.FORWARD
	var hinge := Vector3.RIGHT          # opens the finger
	var pole := Vector3.UP
	var n_up := Basis()
	var n_lo := Basis()
	var l1 := 1.0
	var l2 := 1.0


enum {STAY, EAR, MAND, EYE, FLICK, FEELER, CARGO, FOLLOW}

var m: Model
var root: Node3D
var ground: Callable                    # (x, z) -> height
var tune: Dictionary
var S := 1.0                            # leg length, sets the scale of every motion
var legs: Array[Leg] = []
var G: Array[Basis] = []                # bone rotations in model space
var P := PackedVector3Array()           # joint positions in model space
var cur := {}                           # channel -> value
var vel := {}
var base := {}                          # held pose (combat crouch, sleep, topple)
var clip: Array = []
var clip_t := 0.0
var clip_rate := 1.0
var bump := {}                          # one-frame additions from the gait
var velocity := Vector3.ZERO            # world, from the actual displacement
var spin := 0.0
var last_pos := Vector3.INF
var last_yaw := 0.0
var phase := 0.0
var time := 0.0
var look := Vector3.INF
var gaze := Vector2.ZERO
var gaze_v := Vector2.ZERO
var tail := []                          # [pitch, yaw, vp, vy] per bone
var airborne := false                   # leaps: the feet follow the body
var open := 0.0                         # wings spread while standing on the hind legs
var flying := 0.0                       # 0 on the ground .. 1 wings open
var flap_phase := 0.0
var flap_power := 1.0
var bank := 0.0
var body_y := 0.0
var slope := Vector2.ZERO               # pitch, roll of the ground
var ready := false
var travel := 1.0                       # ground a planted foot can cover, set by the shortest leg
var drop := 0.0                         # the body sinks when a planted foot would come off the ground
var blink := 2.0
var lid := 0.0
var breath_t := 0.0
var exertion := 0.0
var limp_leg := -1
var limp := 0.0
var shiver := 0.0
var sunk := 0.0                         # metres under the ground (burrowing)
var fingers := {}
var wing_dirs := {}
var info_cut := -1                       # first bone of a severed tail
var cuts := PackedInt32Array()           # other bones that were broken off
var channels: Array = CH
var roles := PackedInt32Array()          # what each small bone does
var sides := PackedFloat32Array()
var arms: Array[Arm] = []
var feelers := {}                        # bone -> [pitch, yaw, vp, vy]
var stare := Vector2.ZERO                # what the eye stalks add to the turn of the head
var cargo := Vector2.ZERO                # the borrowed house lags behind: pitch, roll
var cargo_v := Vector2.ZERO
var before := Vector3.ZERO               # velocity of the last frame
var tumble := 0.0                        # rolls on itself inside its house, radians


static func ease_io(x: float) -> float:
	x = clampf(x, 0.0, 1.0)
	return x * x * (3.0 - 2.0 * x)


static func frame(dir: Vector3, normal: Vector3) -> Basis:
	var y := dir.normalized()
	var x := (normal - y * normal.dot(y))
	if x.length_squared() < 1e-6:
		x = y.cross(Vector3(0.3, 0.8, 0.52))
	x = x.normalized()
	return Basis(x, y, x.cross(y))


func setup(model: Model, body: Node3D, height: Callable) -> void:
	m = model
	root = body
	ground = height
	tune = TUNE.get(m.key, TUNE.broussard)
	if m.info.has("arms"):
		channels = CH + MORE
	for c in channels:
		cur[c] = 0.0
		vel[c] = 0.0
	G.resize(m.origin.size())
	P = m.origin.duplicate()
	for i in G.size():
		G[i] = Basis()
	for info in m.info.legs:
		var l := Leg.new()
		for n in info.bones:
			l.ids.append(m.bones[n])
		l.front = info.front
		l.side = float(info.side)
		l.tag = ("f" if l.front else "h") + ("l" if l.side < 0.0 else "r")
		l.a = m.origin[l.ids[0]]
		l.b = m.origin[l.ids[1]]
		l.c = m.origin[l.ids[2]]
		l.d = m.origin[l.ids[3]]
		l.l1 = l.a.distance_to(l.b)
		l.l2 = l.b.distance_to(l.c)
		var ac := (l.c - l.a).normalized()
		var bend := (l.b - l.a) - ac * (l.b - l.a).dot(ac)
		l.pole = bend.normalized()
		var n := l.pole.cross(ac).normalized()
		l.n_up = frame(l.b - l.a, n)
		l.n_lo = frame(l.c - l.b, n)
		l.home = Vector3(l.d.x, 0.0, l.d.z)
		if m.key == "vouivre" and l.front:
			l.home = Vector3(0.95 * l.side, 0.0, -1.15)
			l.pole = Vector3(0.55 * l.side, 0.35, 1.0).normalized()
		l.reach = l.l1 + l.l2
		l.stand = l.home
		l.stride = l.home
		legs.append(l)
	for i in m.origin.size():
		var n: String = m.info.bones[i].n
		var role := STAY
		for e in [["ear", EAR], ["mand_", MAND], ["eye_", EYE], ["antl_", FLICK], ["ant", FEELER], ["sill", CARGO], ["house", FOLLOW], ["roof", FOLLOW]]:
			if role == STAY and n.begins_with(e[0]):
				role = e[1]
		roles.append(role)
		sides.append(-1.0 if n.ends_with("_l") else 1.0)
		if role == FEELER:
			feelers[i] = [0.0, 0.0, 0.0, 0.0]
	for info in m.info.get("arms", []):
		var q := Arm.new()
		for n in info.bones:
			q.ids.append(m.bones[n])
		q.tag = info.tag
		var a0 := m.origin[q.ids[0]]
		var b0 := m.origin[q.ids[1]]
		q.c = m.origin[q.ids[2]]
		q.dir = Model.vec(info.dir).normalized()
		q.hinge = q.dir.cross((Vector3.UP - q.dir * q.dir.y).normalized())
		q.l1 = a0.distance_to(b0)
		q.l2 = b0.distance_to(q.c)
		var ac := (q.c - a0).normalized()
		q.pole = ((b0 - a0) - ac * (b0 - a0).dot(ac)).normalized()
		var n := q.pole.cross(ac).normalized()
		q.n_up = frame(b0 - a0, n)
		q.n_lo = frame(q.c - b0, n)
		arms.append(q)
	S = legs[legs.size() - 1].a.y
	travel = INF
	for l in legs:
		var ankle := l.c if fingers_absent(l) else Vector3(l.home.x, 0.26, l.home.z + 0.10)
		var high := maxf(l.a.y - ankle.y - S * (0.05 + 0.05 * float(tune.crouch)), 0.1)
		var wide := l.a.x - ankle.x
		var flat := sqrt(maxf(pow(l.reach * 0.985, 2.0) - high * high - wide * wide, 0.01))
		l.half = flat + absf(l.c.y - l.d.y) * 0.35
		l.stride.z = lerpf(l.stand.z, l.a.z + (l.home.z - ankle.z), 0.85)
		travel = minf(travel, l.half * 2.0 * 0.86)
	for i in m.info.tail.size():
		tail.append([0.0, 0.0, 0.0, 0.0])
	if m.info.has("fingers"):
		fingers = m.info.fingers
	set_gait(0.0)
	time = randf() * 10.0
	snap()


func fingers_absent(l: Leg) -> bool:
	return not (m.info.has("fingers") and l.front)


## Puts every foot back under the body, without a step (spawn, landing after a cut).
func snap() -> void:
	last_pos = root.global_position
	last_yaw = root.rotation.y
	for l in legs:
		l.plant = foot_home(l)
		l.foot = l.plant
		l.t = -1.0
	ready = false


func foot_home(l: Leg) -> Vector3:
	var p := root.global_transform * l.home
	p.y = ground.call(p.x, p.z)
	return p


# ---------------------------------------------------------------- clips

## clip: [[time, {channel: value}], …]; channels missing from a key return to the held pose.
func play(keys: Array, rate := 1.0) -> void:
	clip = keys
	clip_t = 0.0
	clip_rate = rate


func stop() -> void:
	clip = []


func sample(c: String) -> float:
	var rest_v: float = base.get(c, 0.0)
	if clip.is_empty():
		return rest_v
	var last: Array = clip[clip.size() - 1]
	if clip_t >= last[0]:
		return last[1].get(c, rest_v)
	var pt := 0.0
	var pv := rest_v
	for k in clip:
		var v: float = k[1].get(c, rest_v)
		if clip_t < k[0]:
			return lerpf(pv, v, ease_io((clip_t - pt) / maxf(k[0] - pt, 0.001)))
		pt = k[0]
		pv = v
	return pv


## Impulse on the springs: a hit, a landing.
func kick(channels: Dictionary) -> void:
	for c in channels:
		vel[c] += channels[c]


func hit(from_dir: Vector3, strength: float) -> void:
	var d := root.global_basis.inverse() * from_dir
	var k: float = strength / (0.6 + float(tune.mass))
	kick({"roll": -d.x * 2.4 * k, "pitch": d.z * 1.4 * k, "x": d.x * 1.6 * k, "z": d.z * 1.4 * k, "neck_y": -d.x * 3.0 * k, "head_p": 2.2 * k, "head_y": randf_range(-2.0, 2.0) * k, "tail_y": randf_range(-3.0, 3.0) * k, "y": -0.9 * k})


# ---------------------------------------------------------------- gait

var offsets := PackedFloat32Array()
var duty := 0.65
var period := 1.0
var gait := ""


func set_gait(speed: float) -> void:
	var fr := speed * speed / (9.8 * S)
	var name := "walk"
	if fr > 1.9:
		name = "gallop"
	elif fr > 0.45 or gait == "trot" and fr > 0.32:
		name = "trot"
	if gait == "gallop" and fr > 1.5:
		name = "gallop"
	var stride := S * 2.25 * pow(maxf(fr, 0.004), 0.30)
	period = clampf(stride / maxf(speed, 0.05) / tune.cadence, 0.24, 2.0)
	# a foot leaves the ground when the leg runs out of length, not later: the faster, the shorter
	duty = clampf(0.70 - 0.17 * sqrt(fr), 0.34, 0.70)
	if speed * duty * period > travel:
		duty = maxf(travel / (speed * period), 0.24)
		period = travel / (speed * duty)
	if name == gait and not offsets.is_empty():
		return
	gait = name
	if legs.size() == 2:
		offsets = PackedFloat32Array([0.0, 0.5])
	elif name == "walk":
		offsets = PackedFloat32Array([0.25, 0.75, 0.0, 0.5])
	elif name == "trot":
		offsets = PackedFloat32Array([0.0, 0.5, 0.52, 0.02])
	elif m.key == "sauteur":
		offsets = PackedFloat32Array([0.45, 0.45, 0.0, 0.0])
	else:
		offsets = PackedFloat32Array([0.50, 0.62, 0.0, 0.12])


func step_feet(dt: float, xf: Transform3D) -> void:
	var speed := velocity.length()
	set_gait(speed)
	var moving := speed > 0.25 * sqrt(S)
	phase = fposmod(phase + dt / period, 1.0) if moving else phase
	var swinging := 0
	for l in legs:
		if l.t >= 0.0:
			swinging += 1
	var turning: float = absf(spin)
	for i in legs.size():
		var l := legs[i]
		l.home = l.home.lerp(l.stride if moving else l.stand, 1.0 - exp(-5.0 * dt))
		var home := foot_home(l)
		if airborne or cur.loose > 0.5:
			l.t = -1.0
			l.plant = home
			continue
		var gap := Vector2(home.x - l.plant.x, home.z - l.plant.z).length()
		if l.t < 0.0:
			var want := false
			if moving:
				var ph := fposmod(phase + offsets[i], 1.0)
				if ph >= duty:
					want = not l.done
					l.dur = maxf((1.0 - duty) * period, 0.12)
				else:
					l.done = false
				if gap > l.half * 1.30:
					want = true
					l.dur = maxf((1.0 - duty) * period, 0.12)
			elif gap > S * (0.13 if turning < 0.2 else 0.20) and swinging < (1 if legs.size() < 3 else 2):
				var mate := legs[i ^ 1]
				want = mate.t < 0.0
				l.dur = clampf(0.34 * sqrt(S), 0.2, 0.5)
			if want:
				l.t = 0.0
				l.from = l.plant
				l.done = true
				swinging += 1
		if l.t >= 0.0:
			l.t += dt / l.dur
			var ahead := velocity * ((1.0 - minf(l.t, 1.0)) * l.dur + (duty * period * 0.5 if moving else 0.0))
			var swing_turn := spin * ((1.0 - minf(l.t, 1.0)) * l.dur + (duty * period * 0.5 if moving else 0.1))
			var local := (home - xf.origin).rotated(Vector3.UP, clampf(swing_turn, -0.7, 0.7))
			var goal := xf.origin + local + ahead
			goal.y = ground.call(goal.x, goal.z)
			if l.t >= 1.0:
				l.t = -1.0
				l.plant = goal
				footfall.emit(i, goal, clampf(0.35 + speed * 0.09, 0.3, 1.6))
				if tune.step > 0.0:
					vel.y -= 0.35 * tune.step * clampf(0.4 + speed * 0.1, 0.4, 1.6)
			else:
				l.foot = l.from.lerp(goal, ease_io(l.t))
				var lift := S * (0.10 + 0.05 * minf(speed / sqrt(9.8 * S), 2.0)) * (1.0 if i != limp_leg else 0.55)
				l.foot.y += sin(PI * pow(l.t, 0.85)) * lift


# ---------------------------------------------------------------- update

func update(dt: float) -> void:
	if dt <= 0.0:
		return
	time += dt
	var xf := root.global_transform
	if last_pos == Vector3.INF:
		last_pos = xf.origin
	var v := (xf.origin - last_pos) / dt
	v.y = 0.0
	if v.length() > 60.0:
		snap()
		v = Vector3.ZERO
	velocity = velocity.lerp(v, 1.0 - exp(-14.0 * dt))
	spin = lerpf(spin, wrapf(root.rotation.y - last_yaw, -PI, PI) / dt, 1.0 - exp(-10.0 * dt))
	last_pos = xf.origin
	last_yaw = root.rotation.y
	clip_t += dt * clip_rate
	step_feet(dt, xf)
	body_motion(dt, xf)
	springs(dt)
	solve(dt, xf)
	face(dt)
	apply()
	bump.clear()


func springs(dt: float) -> void:
	var slow: float = 1.0 - 0.28 * minf(tune.mass, 1.2)
	var steps := maxi(1, ceili(dt / 0.02))
	var h := dt / steps
	for c in channels:
		var goal: float = sample(c) + bump.get(c, 0.0)
		var w: float = STIFF.get(c, 15.0) * slow
		var x: float = cur[c]
		var vv: float = vel[c]
		if absf(goal - x) < 1e-5 and absf(vv) < 1e-5:
			continue
		for s in steps:
			vv += ((goal - x) * w * w - vv * 2.0 * 0.78 * w) * h
			x += vv * h
		cur[c] = x
		vel[c] = vv


## Weight shifts of the gait, terrain, breathing and leaning in turns.
func body_motion(dt: float, xf: Transform3D) -> void:
	var speed := velocity.length()
	var amt := clampf(speed / sqrt(9.8 * S), 0.0, 1.6)
	var ph := phase * TAU
	var bounce: float = tune.bounce
	if airborne or cur.loose > 0.5 or flying > 0.5:
		amt = 0.0
	if gait == "gallop":
		bump.pitch = sin(ph + 0.4) * 0.085 * bounce * minf(amt, 1.3)
		bump.y = sin(ph + 1.9) * S * 0.045 * bounce
		bump.chest_p = sin(ph + 2.4) * 0.11 * bounce
		bump.neck_p = -sin(ph + 0.7) * 0.10
	else:
		bump.y = cos(ph * 2.0) * S * 0.016 * amt * bounce
		bump.roll = sin(ph) * 0.030 * amt * tune.sway
		bump.x = sin(ph) * S * 0.018 * amt * tune.sway
		bump.chest_y = cos(ph) * 0.045 * amt * tune.sway
		bump.yaw = -cos(ph) * 0.02 * amt * tune.sway
		bump.neck_p = sin(ph * 2.0 + 0.6) * 0.030 * amt
		bump.tail_y = sin(ph + 0.8) * 0.14 * amt
	bump.y = bump.get("y", 0.0) - S * (0.03 + 0.05 * tune.crouch) * minf(amt, 1.0)
	bump.roll = bump.get("roll", 0.0) - clampf(spin * speed * 0.014 * tune.lean, -0.22, 0.22)
	bump.neck_y = clampf(spin * 0.18, -0.35, 0.35)
	bump.chest_y = bump.get("chest_y", 0.0) + clampf(spin * 0.10, -0.2, 0.2)
	if limp > 0.0 and limp_leg >= 0 and speed > 0.2:
		var lph := fposmod(phase + offsets[limp_leg], 1.0)
		var bad := (1.0 if lph < duty else 0.0) * limp
		bump.y -= bad * S * 0.05
		bump.pitch = bump.get("pitch", 0.0) + bad * (-0.07 if legs[limp_leg].front else 0.05)
		bump.roll += bad * 0.06 * legs[limp_leg].side
		bump.neck_p += bad * 0.12
	# breathing
	breath_t += dt * (1.5 + exertion * 3.4) / (0.75 + 0.5 * tune.mass)
	var br := sin(breath_t)
	bump.y += br * S * 0.004 * (1.0 + exertion)
	bump.neck_p += br * 0.012 * (1.0 + 1.6 * exertion)
	bump.jaw = (0.5 + 0.5 * br) * 0.07 * exertion
	bump.fold = 0.0
	if shiver > 0.0:
		bump.roll += sin(time * 41.0) * 0.022 * shiver
		bump.head_r = sin(time * 37.0) * 0.05 * shiver
		shiver = maxf(0.0, shiver - dt * 1.2)
	m.set_all("breath", br * 0.012 * S * (1.0 + 0.8 * exertion) * (0.0 if dead else 1.0))
	# terrain under the feet
	var hf := 0.0
	var hh := 0.0
	var hl := 0.0
	var hr := 0.0
	var zf := 0.0
	var zh := 0.0
	var nf := 0
	var nh := 0
	for l in legs:
		var w := foot_home(l)
		if l.front:
			hf += w.y; zf += l.home.z; nf += 1
		else:
			hh += w.y; zh += l.home.z; nh += 1
		if l.side < 0.0:
			hl += w.y
		else:
			hr += w.y
	if nf == 0:
		var f := xf * Vector3(0, 0, -0.6 * S)
		hf = ground.call(f.x, f.z); zf = -0.6 * S; nf = 1
	hf /= nf; zf /= nf; hh /= nh; zh /= nh
	var side_n := legs.size() * 0.5
	var pitch := atan2(hf - hh, maxf(zh - zf, 0.1)) * 0.85
	var roll := atan2(hr / side_n - hl / side_n, absf(legs[0].home.x) * 2.0) * 0.55
	var k := 1.0 - exp(-7.0 * dt)
	var mid := (hf + hh) * 0.5
	if not ready:
		k = 1.0
		ready = true
	var level := clampf(flying, 0.0, 1.0)
	slope = slope.lerp(Vector2(pitch, roll) * (1.0 - level), k)
	body_y = lerpf(body_y, (mid - xf.origin.y) * (1.0 - level), k if not airborne else 0.0)
	if airborne:
		body_y = lerpf(body_y, 0.0, k)


var dead := false


func chain(i: int, b: Basis) -> void:
	var p := m.parent[i]
	G[i] = b
	P[i] = P[p] + G[p] * m.rest[i] if p >= 0 else m.origin[i]


func solve(dt: float, xf: Transform3D) -> void:
	var sp: Array = m.info.spine
	var pelvis: int = m.bones[sp[0]]
	var mid_z := (legs[0].home.z + legs[legs.size() - 1].home.z) * 0.5 if legs.size() > 2 else 0.0
	# body frame: pitch about the middle of the feet, so that rearing keeps the hind feet loaded
	var body := Basis(Vector3.UP, cur.yaw) * Basis(Vector3.RIGHT, cur.pitch + slope.x) * Basis(Vector3.BACK, cur.roll + slope.y + bank)
	var pivot_z := mid_z
	if cur.pitch > 0.12 and legs.size() > 2:
		pivot_z = lerpf(mid_z, legs[legs.size() - 1].home.z, clampf((cur.pitch - 0.12) * 4.0, 0.0, 1.0))
	elif cur.pitch < -0.12 and legs.size() > 2:
		pivot_z = lerpf(mid_z, legs[0].home.z, clampf((-cur.pitch - 0.12) * 4.0, 0.0, 1.0))
	var pivot := Vector3(0, S * 0.75, pivot_z)
	var shift := Vector3(cur.x, cur.y + body_y - sunk, cur.z)
	if tumble != 0.0:                # a box rolling over its edges, around the middle of the house
		var half := Model.vec(m.info.house.half)
		body = Basis(Vector3.UP, cur.yaw) * Basis(Vector3.RIGHT, cur.pitch - tumble) * Basis(Vector3.BACK, cur.roll)
		pivot = Model.vec(m.info.house.floor) + Vector3(0, cur.ho_y + half.y, cur.ho_z)
		shift.y += half.z * absf(sin(tumble)) + half.y * absf(cos(tumble)) - half.y
	var bend := Basis(Vector3.UP, cur.chest_y / maxf(sp.size() - 1, 1)) * Basis(Vector3.RIGHT, cur.chest_p / maxf(sp.size() - 1, 1))
	var inv := xf.affine_inverse()
	drop = maxf(drop - S * 0.5 * dt, 0.0)
	for turn in 2:
		G[pelvis] = body
		P[pelvis] = pivot + shift - Vector3(0, drop, 0) + body * (m.origin[pelvis] - pivot)
		for i in range(1, sp.size()):
			var id: int = m.bones[sp[i]]
			chain(id, G[m.parent[id]] * bend)
		if turn == 0:
			var lack := 0.0
			for l in legs:
				lack = maxf(lack, too_far(l, inv))
			if lack <= 0.0:
				break
			drop = minf(drop + lack, S * 0.35)
	neck(dt, xf)
	tails(dt)
	small_parts(dt)
	for q in arms:
		arm(q)
	if not fingers.is_empty():
		wings(dt)
	for i in legs.size():
		limb(legs[i], xf, dt)


## Ears, mandibles, eye stalks, feelers, the borrowed house: they follow their parent, each in its way.
func small_parts(dt: float) -> void:
	var h := minf(dt, 0.033)
	var alive := 0.0 if dead else 1.0
	for i in roles.size():
		if roles[i] == STAY:
			continue
		var s := sides[i]
		var par := m.parent[i]
		match roles[i]:
			EAR:
				chain(i, G[par] * Basis(Vector3.UP, s * (cur.ears * 0.9 + 0.10 * sin(time * 0.9 + s) * maxf(0.0, sin(time * 0.37 + s * 2.0)))) * Basis(Vector3.BACK, s * cur.ears * 0.35))
			MAND:
				var work := 0.0
				if m.key in ["porte_epave", "pinceur"]:     # mouth legs never stop sorting
					work = (0.10 * sin(time * 5.2 + s * 1.3) + 0.06 * sin(time * 2.1 + s)) * alive
				chain(i, G[par] * Basis(Vector3.UP, -s * cur.mand) * Basis(Vector3.RIGHT, work))
			EYE:
				var wander := Vector2(0.05 * sin(time * 0.71 + s * 1.7), 0.09 * sin(time * 0.43 + s * 2.4)) * alive
				chain(i, G[par] * Basis(Vector3.UP, stare.y + wander.y + s * 0.15 * cur.lid) * Basis(Vector3.RIGHT, stare.x * 0.7 + wander.x - 0.95 * maxf(cur.lid, 0.0) + 0.25 * cur.ears))
			FLICK:
				var beat := maxf(0.0, sin(time * 1.7 + s * 0.8)) * alive
				chain(i, G[par] * Basis(Vector3.RIGHT, sin(time * 24.0 + s) * 0.14 * beat - 0.8 * maxf(cur.lid, 0.0)) * Basis(Vector3.BACK, s * 0.10 * sin(time * 1.1)))
			FEELER:
				var t: Array = feelers[i]
				var first := not feelers.has(par)
				var gp: float = (0.16 * sin(time * 0.83 + s * 1.1) + 0.06 * sin(time * 2.3 + s)) * alive
				var gy: float = s * 0.05 + (0.20 * sin(time * 0.57 + s * 2.0) + 0.05 * sin(time * 1.9 - s)) * alive
				if first:
					gp += 0.55 * cur.ears - 0.45 * cur.lid - 0.35 * (1.0 - alive)
				else:
					gp = gp * 0.35 + cur.ears * 0.12
					gy = gy * 0.35
				gp -= vel.y * 0.05
				gy -= spin * 0.12 + vel.yaw * 0.05
				var w := 13.0 if first else 8.5
				t[2] += ((gp - t[0]) * w * w - t[2] * (1.1 if first else 0.55) * w) * h
				t[3] += ((gy - t[1]) * w * w - t[3] * (1.1 if first else 0.55) * w) * h
				t[0] = clampf(t[0] + t[2] * h, -0.8, 0.9)
				t[1] = clampf(t[1] + t[3] * h, -0.8, 0.8)
				chain(i, G[par] * Basis(Vector3.UP, t[1]) * Basis(Vector3.RIGHT, t[0]))
			CARGO:
				var push := root.global_basis.inverse() * (velocity - before) / maxf(dt, 0.001)
				before = velocity
				var ph := phase * TAU
				var walk := minf(velocity.length() * 0.012, 0.05)
				var want := Vector2(clampf(-push.z * 0.012, -0.12, 0.12) + walk * sin(ph * 2.0), clampf(push.x * 0.012, -0.12, 0.12) + walk * sin(ph))
				cargo_v += ((want - cargo) * 55.0 - cargo_v * 4.2) * h
				cargo += cargo_v * h
				chain(i, G[par] * Basis(Vector3.RIGHT, cur.ho_p + cargo.x) * Basis(Vector3.BACK, cur.ho_r + cargo.y))
				P[i] += G[par] * Vector3(0, cur.ho_y, cur.ho_z)
			FOLLOW:
				chain(i, G[par])


## Pincers: the hand goes where the channels say, seen from the chest; the elbow keeps its side.
func arm(q: Arm) -> void:
	var par := m.parent[q.ids[0]]
	var g := G[par]
	var a := P[par] + g * m.rest[q.ids[0]]
	var idle := 0.0 if dead else 1.0
	var s := 1.0 if q.tag == "cr" else -1.0
	var off := Vector3(cur[q.tag + "_x"], cur[q.tag + "_y"], cur[q.tag + "_z"]) + Vector3(0.0, 0.025 * sin(time * 1.3 + s), 0.03 * sin(time * 0.9 + s * 2.0)) * idle
	var c := P[par] + g * (q.c - m.origin[par] + off)
	var ac := c - a
	var dist := clampf(ac.length(), absf(q.l1 - q.l2) + 0.05, (q.l1 + q.l2) * 0.995)
	var dir := ac.normalized()
	c = a + dir * dist
	var pole := g * q.pole
	pole = (pole - dir * pole.dot(dir)).normalized()
	var x := (q.l1 * q.l1 - q.l2 * q.l2 + dist * dist) / (2.0 * dist)
	var elbow := a + dir * x + pole * sqrt(maxf(q.l1 * q.l1 - x * x, 0.0))
	var n := pole.cross(dir).normalized()
	G[q.ids[0]] = frame(elbow - a, n) * q.n_up.inverse()
	P[q.ids[0]] = a
	chain(q.ids[1], frame(c - elbow, n) * q.n_lo.inverse())
	chain(q.ids[2], g * Basis(Vector3.UP, cur[q.tag + "_w"]) * Basis(Vector3.RIGHT, cur[q.tag + "_p"]) * Basis(q.dir, cur[q.tag + "_t"]))
	var open: float = cur[q.tag + "_o"] + 0.03 * sin(time * 1.1 + s) * idle
	chain(q.ids[3], G[q.ids[2]] * Basis(q.hinge, open))


func neck(dt: float, xf: Transform3D) -> void:
	var list: Array = m.info.neck
	var n := list.size()
	var first: int = m.bones[list[0]]
	# gaze: angles of the target seen from the base of the neck
	var want := Vector2.ZERO
	var follow := clampf(1.0 + cur.gaze, 0.0, 1.0)
	if look != Vector3.INF and follow > 0.01:
		var par := m.parent[first]
		var base_p := P[par] + G[par] * m.rest[first]
		var head_rest: Vector3 = m.origin[m.bones["head"]] - m.origin[first]
		var to := G[par].inverse() * (xf.affine_inverse() * look - base_p) - head_rest * 0.6
		want = Vector2(atan2(to.y, Vector2(to.x, to.z).length()), atan2(-to.x, -to.z))
		var away := smoothstep(2.6, 2.0, absf(want.y))
		var full := Vector2(want.x, want.y * away) * follow
		if tune.has("look"):             # a head fused to the chest: the eyes do the rest
			var most: Vector2 = tune.look
			want = Vector2(clampf(full.x, -most.x, most.x), clampf(full.y, -most.y, most.y))
			stare = stare.lerp(Vector2(clampf(full.x - want.x, -0.7, 0.7), clampf(full.y - want.y, -1.1, 1.1)), 1.0 - exp(-9.0 * dt))
		else:
			want = Vector2(clampf(want.x, -0.75, 0.85), clampf(want.y, -1.25, 1.25) * away) * follow
	elif stare != Vector2.ZERO:
		stare = stare.lerp(Vector2.ZERO, 1.0 - exp(-3.0 * dt))
	var w: float = 7.5 - 2.5 * float(tune.mass)
	gaze_v += ((want - gaze) * w * w - gaze_v * 2.0 * 0.85 * w) * minf(dt, 0.033)
	gaze += gaze_v * minf(dt, 0.033)
	var idle := Vector2(sin(time * 0.53) * 0.035 + sin(time * 0.91) * 0.02, sin(time * 0.37) * 0.05) * (0.0 if dead else 1.0)
	for i in n:
		var id: int = m.bones[list[i]]
		var last := i == n - 1
		var share := 1.0 / n
		var p: float = cur.neck_p * share + (gaze.x + idle.x) * share
		var y: float = cur.neck_y * share + (gaze.y + idle.y) * share
		if last:
			p += cur.head_p
			y += cur.head_y
		var b := Basis(Vector3.UP, y) * Basis(Vector3.RIGHT, p)
		if last:
			b = b * Basis(Vector3.BACK, cur.head_r)
			# the head stays level: it cancels part of the body roll and of the terrain slope
			b = Basis(Vector3.BACK, -clampf(cur.roll + slope.y, -0.25, 0.25) * 0.6 * follow) * b
		chain(id, G[m.parent[id]] * b)
	var jaw: int = m.bones[m.info.jaw]
	chain(jaw, G[m.parent[jaw]] * Basis(Vector3.RIGHT, -(cur.jaw * float(m.info.jaw_open) + tune.jaw)))


## Damped chain: each bone lags behind the rotation of the previous one.
func tails(dt: float) -> void:
	var list: Array = m.info.tail
	var n := list.size()
	if n == 0:
		return
	var h := minf(dt, 0.033)
	var turn: float = spin + vel.yaw + vel.chest_y * 0.3
	for i in n:
		var t: Array = tail[i]
		var k := (i + 1.0) / n
		var wave := sin(time * (1.1 + 0.5 * exertion) - i * 0.7) * 0.05 * (0.3 if dead else 1.0)
		var gy: float = cur.tail_y / n + wave - turn * 0.05 * (0.4 + k)
		var gp: float = cur.tail_p / n + cur.tail_c * (k - 0.5) * 1.4 / n + 0.02 * sin(time * 0.8 - i * 0.6) - vel.y * 0.012 * k
		var w := 11.0 - 5.0 * k
		t[2] += ((gp - t[0]) * w * w - t[2] * 1.15 * w) * h
		t[3] += ((gy - t[1]) * w * w - t[3] * 1.15 * w) * h
		t[0] = clampf(t[0] + t[2] * h, -0.9, 0.9)
		t[1] = clampf(t[1] + t[3] * h, -1.1, 1.1)
		var id: int = m.bones[list[i]]
		chain(id, G[m.parent[id]] * Basis(Vector3.UP, t[1]) * Basis(Vector3.RIGHT, t[0]))


## How much the hip must come down for a planted foot to stay on its mark.
func too_far(l: Leg, inv: Transform3D) -> float:
	if l.t >= 0.0 or airborne or cur.loose > 0.1 or flying > 0.1 or l.front and open > 0.1:
		return 0.0
	var a := P[m.parent[l.ids[0]]] + G[m.parent[l.ids[0]]] * m.rest[l.ids[0]]
	var pt := inv * l.plant - Vector3(0, sunk, 0) + Vector3(cur[l.tag + "_x"], cur[l.tag + "_y"], cur[l.tag + "_z"])
	var c := ankle(l, pt, a, 0.0)
	var top := l.reach * 0.993
	var flat := Vector2(a.x - c.x, a.z - c.z).length_squared()
	return a.y - (c.y + sqrt(maxf(top * top - flat, 0.0)))


func roll_over(l: Leg, pt: Vector3, a: Vector3) -> float:
	return clampf((pt.z - (a.z + (l.d.z - l.a.z))) / l.reach * 0.75, -0.30, 0.65)


## Hand of the wing, turned from the spread rest shape to the walking one.
func hand_walk(l: Leg) -> Basis:
	return frame(Vector3(0.05 * l.side, -0.75, -0.65), Vector3(l.side, 0.1, 0.0)) * frame((l.d - l.c).normalized(), Vector3.UP).inverse()


func ankle(l: Leg, pt: Vector3, a: Vector3, more: float) -> Vector3:
	if not fingers_absent(l):
		return pt + Vector3(0, 0.10, 0) - hand_walk(l) * (l.d - l.c)
	var cd := l.c - l.d
	return pt + Vector3(0, l.d.y, 0) + Basis(Vector3.RIGHT, -(roll_over(l, pt, a) + more)) * cd


## Two-bone IK, then the foot and the toes. Bases stay relative to the rest shape.
func limb(l: Leg, xf: Transform3D, _dt: float) -> void:
	var up := l.ids[0]
	var par := m.parent[up]
	var a := P[par] + G[par] * m.rest[up]
	if not fingers.is_empty() and l.front and wide() > 0.98:
		return
	var inv := xf.affine_inverse()
	var body := G[m.bones[m.info.spine[0]]]
	var off := Vector3(cur[l.tag + "_x"], cur[l.tag + "_y"], cur[l.tag + "_z"])
	var world := l.foot if l.t >= 0.0 else l.plant
	var pt := inv * world - Vector3(0, sunk, 0)
	var lean := 0.0
	var loose := clampf(maxf(cur.loose, 1.0 if airborne else 0.0), 0.0, 1.0)
	if loose > 0.0:
		var free := P[m.bones[m.info.spine[0]]] + body * (Vector3(l.home.x, 0.0, l.home.z) - m.origin[m.bones[m.info.spine[0]]])
		pt = pt.lerp(free, loose)
	pt += (body if loose > 0.5 else Basis()) * off
	if cur.loose > 0.05 and not airborne and tumble == 0.0:            # lying down: the limbs weigh, the upper ones fall across the others
		var low := maxf(0.10 * S, a.y - 0.62 * S)
		pt.y = lerpf(pt.y, minf(pt.y, low), clampf(cur.loose, 0.0, 1.0) * (0.85 if dead else 0.40))
	if l.t < 0.0 and loose < 0.5:
		l.foot = world
	# heel: the metatarsus rolls over the toes when the foot trails, and hangs during the swing
	var more := loose * 0.35 + maxf(off.y, 0.0) / S * 0.9
	if l.t >= 0.0:
		more += sin(PI * l.t) * 0.45
	lean = roll_over(l, pt, a) + more
	var fb := Basis(Vector3.RIGHT, -lean)
	var c := ankle(l, pt, a, more)
	var limp_foot := clampf(cur.loose * 1.6, 0.0, 1.0) if not airborne and fingers_absent(l) else 0.0
	if limp_foot > 0.0:                              # a limb that carries nothing: the foot simply prolongs the shank
		var line := pt - a
		var span := (l.c - l.d).length() * 0.80
		c = c.lerp(a + line * maxf(0.35, 1.0 - span / maxf(line.length(), 0.01)), limp_foot)
	# reach
	var ac := c - a
	var dist := ac.length()
	var top := l.l1 + l.l2
	if dist > top * 0.995:
		c = a + ac * (top * 0.995 / dist)
		dist = top * 0.995
	var dir := (c - a) / maxf(dist, 0.001)
	dist = maxf(dist, absf(l.l1 - l.l2) + 0.02)
	var pole := body * l.pole
	pole = (pole - dir * pole.dot(dir)).normalized()
	var x := (l.l1 * l.l1 - l.l2 * l.l2 + dist * dist) / (2.0 * dist)
	var hh := sqrt(maxf(l.l1 * l.l1 - x * x, 0.0))
	var knee := a + dir * x + pole * hh
	var n := pole.cross(dir).normalized()
	var gu := frame(knee - a, n) * l.n_up.inverse()
	var gl := frame(c - knee, n) * l.n_lo.inverse()
	var gf := fb
	var toe := Basis(Vector3.RIGHT, lean * 0.5 if l.t >= 0.0 else 0.0)
	if limp_foot > 0.0:
		var hang := gl * Basis(Vector3.RIGHT, -0.25)
		gf = Basis(fb.get_rotation_quaternion().slerp(hang.get_rotation_quaternion(), limp_foot))
		toe = Basis(toe.get_rotation_quaternion().slerp((hang * Basis(Vector3.RIGHT, -0.35)).get_rotation_quaternion(), limp_foot))
	if loose < 0.5 and l.t < 0.0:
		toe = Basis(Vector3.RIGHT, slope.x) * Basis(Vector3.BACK, slope.y)
	if not fingers.is_empty() and l.front:
		gf = hand_walk(l)
		toe = gf
		if wide() > 0.0:
			var k := ease_io(wide())
			gu = Basis(gu.get_rotation_quaternion().slerp(wing_dirs[l.tag + "u"].get_rotation_quaternion(), k))
			gl = Basis(gl.get_rotation_quaternion().slerp(wing_dirs[l.tag + "l"].get_rotation_quaternion(), k))
			gf = Basis(gf.get_rotation_quaternion().slerp(wing_dirs[l.tag + "h"].get_rotation_quaternion(), k))
			toe = gf
	elif flying > 0.0:
		var trail := Basis(Vector3.RIGHT, 0.0)
		gu = Basis(gu.get_rotation_quaternion().slerp((body * Basis(Vector3.RIGHT, -1.45)).get_rotation_quaternion(), flying))
		gl = Basis(gl.get_rotation_quaternion().slerp((body * Basis(Vector3.RIGHT, -0.85)).get_rotation_quaternion(), flying))
		gf = Basis(gf.get_rotation_quaternion().slerp((body * Basis(Vector3.RIGHT, -1.55)).get_rotation_quaternion(), flying))
		toe = Basis(toe.get_rotation_quaternion().slerp((body * Basis(Vector3.RIGHT, -1.75)).get_rotation_quaternion(), flying))
	G[up] = gu
	P[up] = a
	chain(l.ids[1], gl)
	chain(l.ids[2], gf)
	chain(l.ids[3], toe)
	if not fingers.is_empty() and l.front:
		hand(l, body)


# ---------------------------------------------------------------- wings

const FOLD := {"a": Vector3(0.20, 0.92, 0.80), "b": Vector3(0.15, 0.80, 0.90), "c": Vector3(0.08, 0.66, 1.0)}      # the bundle rises along the forearm and over the back


func wide() -> float:
	return maxf(flying, open)


func wings(dt: float) -> void:
	flap_phase = fposmod(flap_phase + dt * (0.85 + 0.55 * flap_power), 1.0)
	var chest: Basis = G[m.bones["chest"]]
	var ph := flap_phase * TAU
	var amp := 0.18 + 0.62 * flap_power
	var a: float = sin(ph) * amp + 0.10 + cur.flap
	var lag: float = sin(ph - 0.75) * amp * 0.55
	var tip: float = sin(ph - 1.45) * amp * 0.50
	var up_stroke := maxf(0.0, cos(ph)) * flap_power
	for s in [-1.0, 1.0]:
		var tag := "fl" if s < 0.0 else "fr"
		var tuck: float = clampf(cur.fold, 0.0, 1.0)
		var u: Basis = chest * Basis(Vector3.BACK, s * a) * Basis(Vector3.UP, s * (0.10 * up_stroke - 0.75 * tuck)) * Basis(Vector3.RIGHT, 0.10 * cos(ph) * flap_power + cur.wing_p)
		var lo: Basis = u * Basis(Vector3.BACK, s * (lag - 0.10)) * Basis(Vector3.UP, s * (-0.22 * up_stroke + 1.10 * tuck))
		var h: Basis = lo * Basis(Vector3.BACK, s * tip * 0.6) * Basis(Vector3.UP, s * (-0.12 * up_stroke - 1.15 * tuck))
		wing_dirs[tag + "u"] = u.orthonormalized()
		wing_dirs[tag + "l"] = lo.orthonormalized()
		wing_dirs[tag + "h"] = h.orthonormalized()
		wing_dirs[tag + "tip"] = tip
		wing_dirs[tag + "up"] = up_stroke
		if wide() > 0.98:
			var ids := legs[0 if s < 0.0 else 1].ids
			chain(ids[0], wing_dirs[tag + "u"])
			chain(ids[1], wing_dirs[tag + "l"])
			chain(ids[2], wing_dirs[tag + "h"])
			chain(ids[3], wing_dirs[tag + "h"])
			hand(legs[0 if s < 0.0 else 1], chest)


## Long fingers holding the membrane: spread in flight, folded along the body on the ground.
func hand(l: Leg, body: Basis) -> void:
	var q := "l" if l.side < 0.0 else "r"
	var k := ease_io(wide())
	var wrist: Basis = wing_dirs[l.tag + "h"]
	for f in ["a", "b", "c"]:
		for j in 2:
			var id: int = m.bones[fingers[q][f][j]]
			var next: Vector3 = m.origin[m.bones[fingers[q][f][1]]] - m.origin[id] if j == 0 else Vector3.ZERO
			if j == 1:
				next = (m.origin[id] - m.origin[m.parent[id]]).rotated(Vector3.UP, -l.side * 0.45)
			var out: Vector3 = FOLD[f]
			out = Vector3(out.x * l.side * (1.0 - 1.6 * j), out.y - 0.58 * j, out.z)
			var folded := body * frame(out, Vector3(l.side, 0.18, 0.0)) * frame(next, Vector3.UP).inverse()
			var g := folded
			if k > 0.0:
				var bendy: float = wing_dirs[l.tag + "tip"] * (0.35 + 0.35 * j)
				var tuck: float = clampf(cur.fold, 0.0, 1.0)
				var air: Basis = wrist * Basis(Vector3.BACK, l.side * bendy) * Basis(Vector3.UP, l.side * (-tuck * (0.9 if f == "a" else (0.45 if f == "b" else 0.1))))
				g = Basis(folded.orthonormalized().get_rotation_quaternion().slerp(air.orthonormalized().get_rotation_quaternion(), k))
			chain(id, g)


# ---------------------------------------------------------------- face and output

func face(dt: float) -> void:
	blink -= dt
	if blink < -0.16:
		blink = randf_range(1.6, 6.0)
	var shut := 1.0 if blink < 0.0 else 0.0
	lid = move_toward(lid, maxf(shut, clampf(cur.lid, 0.0, 1.0)), dt * 11.0)
	m.set_eyes("lid", lid)


func apply() -> void:
	var sk := m.skel
	for i in m.origin.size():
		var p := m.parent[i]
		var q := G[i].orthonormalized()
		if p >= 0:
			q = G[p].orthonormalized().inverse() * q
		else:
			sk.set_bone_pose_position(i, P[i])
		sk.set_bone_pose_rotation(i, q.get_rotation_quaternion())
	if info_cut >= 0:
		sk.set_bone_pose_scale(info_cut, Vector3.ONE * 0.001)
	for i in cuts:
		sk.set_bone_pose_scale(i, Vector3.ONE * 0.001)


## World position of a point given in rest-pose model space, carried by a bone.
func at(bone: String, rest_point: Vector3) -> Vector3:
	var i: int = m.bones[bone]
	return root.global_transform * (P[i] + G[i] * (rest_point - m.origin[i]))


func facing(bone: String) -> Basis:
	return root.global_basis * G[m.bones[bone]]
