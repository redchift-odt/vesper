extends Node3D
## The owl herself: her plumage, how she stands, takes off, glides, brakes and lands, where she looks, how she
## breathes. What she wants is decided by plus/chouette.gd. Everything is worked out here from a few joints, then
## handed to plumage.gdshader, which places the feathers.
##
## A perch: {at: top of the hold, up: its normal, axis: direction of the branch or ZERO on the flat, radius: 0 flat,
## bough: for a tree, Vector4 (its foot, how far its branch swings)}.

const Pix := preload("res://friches/pix.gd")
const MODEL := "res://friches/models/beasts/chouette"
const PLUMES := "res://friches/tex/beasts/chouette_plumes.webp"
const RELIEF := "res://friches/tex/beasts/chouette_normal.jpg"
const SIZE := 1.14
const HIPS := 0.076                    # of the hips above the soles, standing
const APART := 0.024                   # half the gap between the feet
const THIGH := 0.058
const SHANK := 0.046
const NECK := Vector3(0.0, 0.196, 0.004)
const EYES := Vector3(0.0, 0.218, -0.045)
# the folded wing, along the flank: where its feathers point (their tips meet over the tail) and its upper side
const CLOSED_D: Array[Vector3] = [Vector3(-0.20, -0.87, 0.44), Vector3(-0.35, -0.89, 0.28), Vector3(-0.23, -0.82, 0.52), Vector3(-0.30, -0.84, 0.44)]
const CLOSED_N: Array[Vector3] = [Vector3(0.83, 0.07, 0.52), Vector3(0.93, -0.27, 0.32), Vector3(0.965, -0.20, 0.11), Vector3(0.945, -0.24, 0.19)]
enum {PERCH, LEAP, COURSE, FREE, HAND}

signal landed
signal left

static var levels: Array = []
static var matter: ShaderMaterial

var mode := PERCH
var perch := {}
var heading := 0.0                     # yaw she faces
var velocity := Vector3.ZERO
var via := Vector3.INF                 # way round what stands between her and her goal
var sought := 0
var goal := Vector3.ZERO               # free flight: where to
var cruise := 7.5                      # metres per second
var clock := 0.0
var since := 0.0                       # since the mode began
var ceiling: Callable                  # (Vector3) -> height of the ground or water under a point
var space: PhysicsDirectSpaceState3D
var body := MeshInstance3D.new()
var shown := -1
var seen := true
var grown := SIZE
# the course to a perch
var path := PackedVector3Array()
var miles := PackedFloat32Array()
var gone := 0.0
var pace := 0.0
var after_leap: Callable
# wings and body
var spread := 0.0
var phase := 0.0
var effort := 0.0                      # share of the beat
var lazy := 0.0                        # left to glide or to beat
var flare := 0.0
var lean := 0.12
var bank := 0.0
var crouch := 0.0
var crouch_v := 0.0
var fan := 0.10
var legs := 0.0                        # 1 stretched towards the perch
var avoid := Vector3.ZERO
var avoid_left := 0.0
var feeler := 0.0
# the head
var watch = null                       # Vector3 or null: what holds her eye
var glance := Vector3.FORWARD          # where she looks otherwise (world direction)
var glance_left := 0.0
var gaze := Vector3.FORWARD            # world direction, now
var tilt := 0.0
var tilt_goal := 0.0
var bobbing := 0.0
var crane := Vector3.ZERO
# moods
var drowse := 0.0                      # 1 asleep
var bliss := 0.0                       # 1 stroked
var alarm := 0.0                       # sleek and tall
var fluff := 0.0
var rouse := -1.0                      # she shakes her feathers, 0..1
var blink := 0.0
var blink_left := 2.0
var blinking := -1.0
var hoots: Array = []                  # seconds left before each note
var throat := 0.0
var dark := 0.0                        # night, for the pupils
var stretch := 0.0


func _init() -> void:
	if levels.is_empty():
		read()
	body.material_override = matter
	body.custom_aabb = AABB(Vector3(-0.62, -0.45, -0.62), Vector3(1.24, 0.95, 1.24))
	body.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	add_child(body)
	detail(1)


static func read() -> void:
	var info: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(MODEL + ".json"))
	var raw := FileAccess.get_file_as_bytes(MODEL + ".bin")
	for l: Dictionary in info.levels:
		var n := int(l.count)
		var at := int(l.at)
		var a := []
		a.resize(Mesh.ARRAY_MAX)
		var cut := func(from: int, k: int) -> PackedFloat32Array: return raw.slice(from, from + n * k * 4).to_float32_array()
		var p: PackedFloat32Array = cut.call(at, 3)
		var q: PackedFloat32Array = cut.call(at + n * 12, 3)
		var t: PackedFloat32Array = cut.call(at + n * 24, 2)
		var c: PackedFloat32Array = cut.call(at + n * 32, 4)
		var points := PackedVector3Array()
		var normals := PackedVector3Array()
		var uv := PackedVector2Array()
		var colors := PackedColorArray()
		points.resize(n)
		normals.resize(n)
		uv.resize(n)
		colors.resize(n)
		for i in n:
			points[i] = Vector3(p[3 * i], p[3 * i + 1], p[3 * i + 2])
			normals[i] = Vector3(q[3 * i], q[3 * i + 1], q[3 * i + 2])
			uv[i] = Vector2(t[2 * i], t[2 * i + 1])
			colors[i] = Color(c[4 * i], c[4 * i + 1], c[4 * i + 2], c[4 * i + 3])
		a[Mesh.ARRAY_VERTEX] = points
		a[Mesh.ARRAY_NORMAL] = normals
		a[Mesh.ARRAY_TEX_UV] = uv
		a[Mesh.ARRAY_COLOR] = colors
		a[Mesh.ARRAY_CUSTOM0] = cut.call(at + n * 48, 4)
		a[Mesh.ARRAY_CUSTOM1] = cut.call(at + n * 64, 4)
		a[Mesh.ARRAY_CUSTOM2] = cut.call(at + n * 80, 4)
		a[Mesh.ARRAY_INDEX] = raw.slice(at + n * 96, at + n * 96 + int(l.tris) * 12).to_int32_array()
		var mesh := ArrayMesh.new()
		var wide := Mesh.ARRAY_CUSTOM_RGBA_FLOAT
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a, [], {},
			(wide << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT) | (wide << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT) | (wide << Mesh.ARRAY_FORMAT_CUSTOM2_SHIFT))
		levels.append(mesh)
	matter = ShaderMaterial.new()
	matter.shader = preload("res://friches/plus/chouette/plumage.gdshader")
	for pair in [["plumes", PLUMES], ["relief", RELIEF]]:
		matter.set_shader_parameter(pair[0], Pix.texture(pair[1]))


## 0: seen from close by.
func detail(level: int) -> void:
	if level != shown:
		shown = level
		body.mesh = levels[level]


# ---------------------------------------------------------------- orders

## She is there, wings closed.
func stand(on: Dictionary, facing := INF) -> void:
	perch = on
	mode = PERCH
	since = 9.0
	spread = 0.0
	flare = 0.0
	legs = 1.0
	velocity = Vector3.ZERO
	heading = facing if is_finite(facing) else heading
	settle_heading()
	lean = 0.12
	crouch = 0.0
	place()


## Off to a perch. False when the way is closed.
func go(on: Dictionary, speed := 7.5) -> bool:
	var from := global_position
	var to: Vector3 = on.at + on.up * HIPS * SIZE
	var way := chart(from, velocity if mode in [COURSE, FREE] else Vector3.ZERO, to)
	if way.is_empty():
		return false
	cruise = speed
	var start := func() -> void:
		perch = on
		path = way
		if mode == LEAP:                       # the leap carried her a little further
			var again := chart(global_position, velocity, to)
			path = again if not again.is_empty() else chart(global_position, velocity, to, false)
		miles = PackedFloat32Array([0.0])
		for i in range(1, path.size()):
			miles.append(miles[i - 1] + path[i].distance_to(path[i - 1]))
		gone = 0.0
		pace = maxf(velocity.length(), 1.6)
		mode = COURSE
		since = 0.0
	if mode in [PERCH, HAND]:
		leap(to, start)
	else:
		start.call()
	return true


## Free flight towards a point that may move.
func roam(to: Vector3, speed := 8.0) -> void:
	goal = to
	cruise = speed
	if mode in [PERCH, HAND]:
		leap(to, func() -> void:
			mode = FREE
			since = 0.0)
	elif mode == COURSE:
		mode = FREE
		since = 0.0


func leap(to: Vector3, then: Callable) -> void:
	if mode == LEAP:
		after_leap = then
		return
	var d := to - global_position
	heading = atan2(-d.x, -d.z)
	mode = LEAP
	since = 0.0
	after_leap = then
	left.emit()


func flying() -> bool:
	return mode in [LEAP, COURSE, FREE]


func eye() -> Vector3:
	return global_transform * EYES


## Low, trembling notes: seconds from now.
func hoot(times := [0.0, 0.62, 0.86, 1.10]) -> void:
	hoots = times.duplicate()


# ---------------------------------------------------------------- the way there

## A curve that drops, runs low and rises to the perch from below, as owls do. Empty when something stands across.
func chart(from: Vector3, speed: Vector3, to: Vector3, wary := true) -> PackedVector3Array:
	var flat := Vector3(to.x - from.x, 0, to.z - from.z)
	var far := flat.length()
	var ahead := flat / maxf(far, 0.01)
	if far < 0.4:
		ahead = Vector3(-sin(heading), 0, -cos(heading))
	var reach := minf(far * 0.4, 7.0)
	for lift: float in [0.0, 2.5, 5.0, 9.0]:
		var out := speed * minf(0.5, reach / maxf(speed.length(), 1.0)) if speed.length() > 1.0 else ahead * reach + Vector3.UP * 0.3
		var a := from + out + Vector3.UP * lift
		var b := to - ahead * reach - Vector3.UP * minf(1.1, far * 0.12) + Vector3.UP * lift * 1.1
		var line := PackedVector3Array()
		var clear := true
		for i in 25:
			var t := i / 24.0
			var u := 1.0 - t
			var p := from * u * u * u + a * 3.0 * u * u * t + b * 3.0 * u * t * t + to * t * t * t
			if ceiling.is_valid() and i > 1 and i < 22:
				p.y = maxf(p.y, ceiling.call(p) + 0.7 * minf(1.0, minf(i, 24 - i) / 5.0))
			line.append(p)
		if not wary or space == null:
			return line
		for i in range(1, 22, 3):
			var ray := PhysicsRayQueryParameters3D.create(line[i], line[mini(i + 3, 23)], 1)
			if not space.intersect_ray(ray).is_empty():
				clear = false
				break
		if clear:
			return line
	return PackedVector3Array()


func along(s: float) -> Vector3:
	var i := clampi(miles.bsearch(s) - 1, 0, path.size() - 2)
	var k := clampf((s - miles[i]) / maxf(miles[i + 1] - miles[i], 1e-4), 0.0, 1.0)
	var a := path[maxi(i - 1, 0)]
	var d := path[mini(i + 2, path.size() - 1)]
	return path[i].cubic_interpolate(path[i + 1], a, d, k)


# ---------------------------------------------------------------- every frame

func tick(delta: float) -> void:
	clock += delta
	since += delta
	match mode:
		PERCH:
			perched(delta)
		LEAP:
			leaping(delta)
		COURSE:
			coursing(delta)
		FREE:
			roaming(delta)
		HAND:
			handheld(delta)
	if flying():
		beat(delta)
	mood(delta)
	turn_head(delta)
	if seen:
		show_joints()


func settle_heading() -> void:
	var axis: Vector3 = perch.get("axis", Vector3.ZERO)
	if axis.length() > 0.5:                        # across the branch, on the side she already faces
		var side := Vector3(axis.z, 0, -axis.x).normalized()
		var now := Vector3(-sin(heading), 0, -cos(heading))
		if side.dot(now) < 0.0:
			side = -side
		heading = atan2(-side.x, -side.z)


func frame(yaw: float, over: float, roll: float) -> Basis:
	return Basis(Vector3.UP, yaw) * Basis(Vector3.FORWARD, roll) * Basis(Vector3.RIGHT, -over)


func place() -> void:
	var up: Vector3 = perch.up
	var on: Vector3 = perch.at
	var shake := 0.0
	if rouse >= 0.0:
		shake = sin(rouse * 62.0) * 0.20 * sin(rouse * PI)
	global_transform = Transform3D(frame(heading, lean + 0.35 * crouch / 0.05, shake * 0.4).rotated(Vector3.UP, shake).scaled(Vector3.ONE * grown), on + up.lerp(Vector3.UP, 0.5).normalized() * (HIPS * grown - crouch) + frame(heading, 0, 0).z * 0.004)


func perched(delta: float) -> void:
	# the weight comes down on the legs, then up again
	crouch_v += (-crouch * 190.0 - crouch_v * 17.0) * delta
	crouch = clampf(crouch + crouch_v * delta, -0.012, 0.055)
	velocity = Vector3.ZERO
	var fold := smoothstep(0.10, 0.62, since)
	spread = move_toward(spread, maxf(1.0 - fold, stretch), delta * 6.0)
	effort = move_toward(effort, 0.0, delta * 5.0)
	phase = move_toward(phase, 0.12, delta)
	flare = move_toward(flare, 0.0, delta * 2.6)
	fan = lerpf(fan, 0.10 + 0.25 * stretch, minf(delta * 5.0, 1.0))
	legs = 1.0
	bank = 0.0
	lean = lerpf(lean, 0.12 - 0.10 * alarm + 0.10 * drowse, minf(delta * 5.0, 1.0))
	place()


func leaping(delta: float) -> void:
	# she sinks, leans, then throws herself off
	var t := since / 0.17
	if t < 1.0:
		crouch = 0.050 * sin(minf(t * 1.25, 1.0) * PI * 0.5) * (1.0 if t < 0.8 else (1.0 - t) * 5.0)
		lean = lerpf(lean, 0.75, minf(delta * 9.0, 1.0))
		spread = move_toward(spread, 0.7, delta * 4.5)
		phase = 0.0
		effort = 1.0
		if perch.has("at"):
			place()
		return
	if velocity == Vector3.ZERO:
		velocity = Vector3(-sin(heading), 0, -cos(heading)) * 2.6 + Vector3.UP * 1.7
	crouch = 0.0
	velocity += Vector3(0, -1.5, 0) * delta
	global_position += velocity * delta
	spread = move_toward(spread, 1.0, delta * 7.0)
	legs = move_toward(legs, 0.0, delta * 3.5)
	effort = 1.0
	point(delta)
	if since > 0.34:
		after_leap.call()


func coursing(delta: float) -> void:
	var total := miles[miles.size() - 1]
	var rest := total - gone
	var want := minf(cruise, sqrt(1.2 + 2.0 * 5.5 * maxf(rest, 0.0)))
	pace = move_toward(pace, want, delta * (6.0 if want > pace else 14.0))
	gone += pace * delta
	var at := along(minf(gone, total))
	velocity = (at - global_position) / maxf(delta, 1e-4) if gone < total else velocity * 0.5
	velocity = velocity.limit_length(cruise * 1.5)
	global_position = at
	var near := smoothstep(2.4, 0.55, rest)
	flare = move_toward(flare, near, delta * 4.0)
	legs = move_toward(legs, smoothstep(1.5, 0.35, rest), delta * 4.5)
	spread = move_toward(spread, 1.0, delta * 5.0)
	if flare > 0.3:                                    # turns to the side she will face
		var axis: Vector3 = perch.get("axis", Vector3.ZERO)
		if axis.length() > 0.5:
			var side := Vector3(axis.z, 0, -axis.x).normalized()
			if side.dot(Vector3(-sin(heading), 0, -cos(heading))) < 0.0:
				side = -side
			heading = lerp_angle(heading, atan2(-side.x, -side.z), minf(delta * 5.0, 1.0))
	point(delta)
	if gone >= total - 0.01:
		mode = PERCH
		since = 0.0
		crouch = 0.0
		crouch_v = 0.62
		legs = 1.0
		settle_heading()
		landed.emit()


func roaming(delta: float) -> void:
	feeler -= delta
	var feel := feeler <= 0.0 and space != null
	if feel:
		seek_way()
	var to := (via if via.is_finite() else goal) - global_position
	var far := to.length()
	var want := to / maxf(far, 0.01) * minf(cruise, (6.0 if via.is_finite() else 1.2) + far * 1.4)
	if feel:
		feeler = 0.09
		var ahead := velocity * 0.75
		if ahead.length() > 0.5:
			var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(global_position, global_position + ahead, 1))
			if not hit.is_empty():
				var along: Vector3 = (want.slide(hit.normal) * Vector3(1, 0.5, 1))      # round it, on the side she was going; over it when it faces her squarely
				if along.length() < 2.0:
					along = Vector3.UP * 4.0 if hit.normal.y < 0.7 else Vector3(-sin(heading), 0, -cos(heading)) * 4.0
				avoid = (along.normalized() * 1.5 + hit.normal + Vector3.UP * 0.35).normalized() * 8.0
				avoid_left = 0.40
				if global_position.distance_to(hit.position) < 1.0:
					velocity = velocity.slide(hit.normal) * 0.8 + hit.normal * 2.0
	avoid_left -= delta
	if avoid_left > 0.0:
		want = want * 0.4 + avoid
	if ceiling.is_valid():
		var low: float = ceiling.call(global_position + velocity * 0.4) + 1.6
		if global_position.y < low:
			want.y = maxf(want.y, (low - global_position.y) * 4.0)
	var push := (want - velocity)
	velocity += push.limit_length((14.0 if cruise > 9.0 else 9.0) * delta)
	if space:                                                  # never into a wall, however late she saw it
		var beak := velocity.normalized() * 0.25
		var wall := space.intersect_ray(PhysicsRayQueryParameters3D.create(global_position, global_position + velocity * delta + beak, 1))
		if not wall.is_empty():
			velocity = velocity.slide(wall.normal) * 0.9 + wall.normal * 1.2
	global_position += velocity * delta
	flare = move_toward(flare, smoothstep(2.6, 1.2, velocity.length()) * 0.8, delta * 2.5)
	legs = move_toward(legs, 0.35 * flare, delta * 2.0)
	spread = move_toward(spread, 1.0, delta * 5.0)
	point(delta)


## On the glove: chouette.gd gives `perch` and places her in front of the eye.
func handheld(delta: float) -> void:
	crouch_v += (-crouch * 190.0 - crouch_v * 17.0) * delta
	crouch = clampf(crouch + crouch_v * delta, -0.012, 0.05)
	spread = move_toward(spread, maxf(1.0 - smoothstep(0.12, 0.75, since), stretch), delta * 5.0)
	effort = move_toward(effort, 0.0, delta * 5.0)
	phase = move_toward(phase, 0.12, delta)
	flare = move_toward(flare, 0.0, delta * 2.2)
	fan = lerpf(fan, 0.10 + 0.3 * stretch, minf(delta * 5.0, 1.0))
	legs = 1.0
	bank = 0.0
	lean = lerpf(lean, 0.10, minf(delta * 5.0, 1.0))


func open(a: Vector3, b: Vector3) -> bool:
	return space.intersect_ray(PhysicsRayQueryParameters3D.create(a, b, 1)).is_empty()


## A bridge or a wall between her and where she goes: one point from which both are in sight, looked for a few at a time.
func seek_way() -> void:
	if global_position.distance_squared_to(goal) < 1.0 or open(global_position, goal):
		via = Vector3.INF
		return
	if via.is_finite():
		if global_position.distance_to(via) > 1.6 and open(global_position, via):
			return
		via = Vector3.INF
	for i in 6:
		sought += 1
		var a := sought * 2.4
		var r := 4.0 + fmod(sought * 1.7, 15.0)
		var tall: float = [global_position.y + 0.3, global_position.y + 3.0, goal.y + 2.5][sought % 3]
		var by := Vector3(goal.x + cos(a) * r, tall, goal.z + sin(a) * r)
		if ceiling.is_valid():
			by.y = maxf(by.y, ceiling.call(by) + 1.8)
		if open(by, goal) and open(global_position, by):
			via = by
			return


## Body along the air, upright when she brakes.
func point(delta: float) -> void:
	var flat := Vector2(velocity.x, velocity.z).length()
	var rolling := 0.0
	if flat > 0.6 and flare < 0.75:
		var turned := wrapf(atan2(-velocity.x, -velocity.z) - heading, -PI, PI)
		var step := clampf(turned, -5.5 * delta, 5.5 * delta)
		heading += step
		rolling = clampf(step / maxf(delta, 1e-4) * flat * 0.055, -0.95, 0.95)
	bank = lerpf(bank, rolling * (1.0 - flare), minf(delta * 5.0, 1.0))
	var climb := atan2(velocity.y, flat + 0.8)
	var want := lerpf(1.40 - climb * 0.75, -0.10, flare)
	lean = lerpf(lean, want, minf(delta * (7.0 if flare < 0.2 else 10.0), 1.0))
	fan = lerpf(fan, lerpf(0.20 + 0.10 * absf(bank), 0.52, flare), minf(delta * 7.0, 1.0))
	global_basis = frame(heading, lean, -bank).scaled(Vector3.ONE * grown)


## Strong beats to climb, to gather speed and to brake; long glides in between.
func beat(delta: float) -> void:
	lazy -= delta
	var need := clampf(velocity.y * 0.30 + (0.75 if velocity.length() < 4.2 else 0.0), 0.0, 1.0)
	if mode == LEAP:
		need = 1.0
	elif flare > 0.25:
		need = 0.85
	elif need < 0.35:
		if lazy < -1.15:
			lazy = 1.3 + 1.1 * absf(sin(clock * 1.7))
		need = 0.0 if lazy > 0.0 else 0.62
	effort = move_toward(effort, need, delta * 3.2)
	if effort > 0.04:
		var rate := lerpf(3.0, 4.2, effort) * (1.0 + 0.45 * flare)
		phase = fmod(phase + delta * rate, 1.0)
	else:
		phase = move_toward(phase, 0.12, delta * 1.5)


# ---------------------------------------------------------------- moods and the head

func mood(delta: float) -> void:
	# lids
	blink_left -= delta
	if blink_left <= 0.0:
		blink_left = randf_range(2.2, 7.0) if randf() > 0.2 else 0.32
		blinking = 0.0
	var shut := maxf(smoothstep(0.0, 1.0, drowse), 0.78 * bliss)
	if blinking >= 0.0:
		blinking += delta / 0.24
		shut = maxf(shut, sin(minf(blinking, 1.0) * PI))
		if blinking >= 1.0:
			blinking = -1.0
	blink = shut if blinking >= 0.0 else move_toward(blink, shut, delta * 3.0)
	# feathers
	if rouse >= 0.0:
		rouse += delta / 1.15
		if rouse >= 1.0:
			rouse = -1.0
	var puff := maxf(maxf(0.55 * drowse, 0.75 * bliss), -0.7 * alarm if alarm > 0.0 else 0.0)
	if alarm > 0.3:
		puff = -0.7 * alarm
	if rouse >= 0.0:
		puff = maxf(puff, sin(rouse * PI) * 1.25)
	if flying():
		puff = -0.55
	fluff = lerpf(fluff, puff, minf(delta * (9.0 if rouse >= 0.0 else 3.0), 1.0))
	throat = move_toward(throat, 0.0, delta * 3.6)
	for i in range(hoots.size() - 1, -1, -1):
		hoots[i] -= delta
		if hoots[i] <= 0.0:
			hoots.remove_at(i)
			throat = 1.25
	stretch = move_toward(stretch, 0.0, delta * 0.9)


func turn_head(delta: float) -> void:
	var look := glance
	if watch != null:
		look = ((watch as Vector3) - eye()).normalized()
	elif flying():
		look = (Vector3(velocity.x, velocity.y * 0.4, velocity.z).normalized() + Vector3(0, -0.05, 0)).normalized()
	else:
		glance_left -= delta
		if glance_left <= 0.0:                         # an owl looks at one thing, then at another
			glance_left = randf_range(1.1, 4.5)
			var a := heading + (randfn(0.0, 0.85) if randf() < 0.85 else (2.6 if randf() < 0.5 else -2.6))
			glance = Vector3(-sin(a), randf_range(-0.35, 0.22), -cos(a)).normalized()
			tilt_goal = randf_range(-0.42, 0.42) if randf() < 0.28 else 0.0
			if randf() < 0.22 and drowse < 0.2:
				bobbing = 1.0
	if drowse > 0.5:
		look = Vector3(-sin(heading), -0.30, -cos(heading)).normalized()
		tilt_goal = 0.12
	var k := 1.0 - exp(-delta * (13.0 if flying() or watch != null else 9.0) * (1.0 - 0.7 * drowse))
	var old := gaze
	gaze = gaze.slerp(look, k).normalized() if gaze.dot(look) > -0.98 else (gaze + frame(heading, 0, 0).x * 0.3).normalized()
	if not gaze.is_finite():
		gaze = old
	tilt = lerpf(tilt, tilt_goal * (0.0 if flying() else 1.0) + 0.25 * bliss * sin(clock * 1.3), minf(delta * 6.0, 1.0))
	bobbing = move_toward(bobbing, 0.0, delta * 0.8)
	var b := sin(bobbing * PI) if bobbing > 0.0 else 0.0
	crane = crane.lerp(Vector3(sin(clock * 6.5) * 0.020 * b, (cos(clock * 13.0) * 0.007 - 0.004) * b + 0.012 * alarm - 0.010 * drowse, -0.010 * b), minf(delta * 10.0, 1.0))


# ---------------------------------------------------------------- joints

func show_joints() -> void:
	var m := matter
	# ---- the right wing, open
	var w := phase / 0.54 * 0.5 if phase < 0.54 else 0.5 + (phase - 0.54) / 0.46 * 0.5      # the down stroke lasts longer
	var c := cos(w * TAU)
	var s := sin(w * TAU)
	var big := effort * lerpf(1.0, 0.62, flare)
	var up := 0.13 + 0.20 * flare + (0.28 + 0.78 * c) * big            # above the back
	var late := (0.42 * s * big) + 0.10 * (1.0 - big)                  # the hand follows
	var tuck := 0.12 * (1.0 - flare) + 0.85 * big * maxf(-s, 0.0) * (1.0 - 0.4 * flare)     # half closed on the way up
	var pitch := 0.32 * s * big + 0.10 * flare
	var sweep := 0.10 - 0.34 * flare - 0.10 * big * c
	var y := Vector3(0, -1, 0)
	var x0 := Vector3(cos(up), 0, sin(up))
	var n0 := Vector3(-sin(up), 0, cos(up))
	var y0 := y * cos(pitch * 0.4) + n0 * sin(pitch * 0.4)
	n0 = n0 * cos(pitch * 0.4) - y * sin(pitch * 0.4)
	var x1 := Vector3(cos(up + late), 0, sin(up + late))
	var n1 := Vector3(-sin(up + late), 0, cos(up + late))
	var y1 := y * cos(pitch) + n1 * sin(pitch)
	n1 = n1 * cos(pitch) - y * sin(pitch)
	var a1 := 0.32 + tuck * 0.55 + sweep
	var a2 := -0.46 - tuck * 0.40 + sweep
	var a3 := 0.10 + tuck * 0.95 + sweep
	var p0 := Vector3(0.046, 0.150, 0.014)
	var p1 := p0 + (x0 * cos(a1) + y0 * sin(a1)) * 0.080
	var p2 := p1 + (x0 * cos(a2) + y0 * sin(a2)) * 0.100
	var p3 := p2 + (x1 * cos(a3) + y1 * sin(a3)) * 0.072
	var ym := (y0 + y1).normalized()
	var xm := (x0 + x1).normalized()
	var nm := (n0 + n1).normalized()
	var open := 1.0 - 0.55 * tuck
	var d0 := x0 * -0.16 + y0 * 0.98
	var d1 := x0 * 0.02 + y0
	var d2 := xm * cos(1.30 + sweep * 0.5) + ym * sin(1.30 + sweep * 0.5)
	var tip := lerpf(1.05, 0.16, open) + sweep * 0.8
	var d3 := x1 * cos(tip) + y1 * sin(tip)
	# ---- closed, along the flank, and between the two
	var e := smoothstep(0.0, 0.8, spread)
	var h := smoothstep(0.12, 1.0, spread)
	var lift := sin(e * PI) * 0.018
	var wp := PackedVector3Array([
		p0.lerp(Vector3(0.049, 0.146, 0.016), 1.0 - e),
		Vector3(0.066, 0.080, 0.040).lerp(p1, e) + Vector3(lift, 0, 0),
		Vector3(0.069, 0.148, -0.018).lerp(p2, e) + Vector3(lift, 0, 0),
		Vector3(0.079, 0.084, -0.004).lerp(p3, h) + Vector3(lift, 0, 0)])
	var wn := PackedVector3Array([
		CLOSED_N[0].lerp(n0, e).normalized(), CLOSED_N[1].lerp(n0, e).normalized(),
		CLOSED_N[2].lerp(nm, e).normalized(), CLOSED_N[3].lerp(n1, h).normalized()])
	var wd := PackedVector3Array([
		CLOSED_D[0].lerp(d0, e).normalized(), CLOSED_D[1].lerp(d1, e).normalized(),
		CLOSED_D[2].lerp(d2, e).normalized(), CLOSED_D[3].lerp(d3, h).normalized()])
	m.set_shader_parameter("wp", wp)
	m.set_shader_parameter("closed", 1.0 - e)
	m.set_shader_parameter("wn", wn)
	m.set_shader_parameter("wd", wd)
	m.set_shader_parameter("load", (0.30 * (1.0 - big) + big * (0.20 + 0.75 * s)) * e + 0.35 * flare * e)
	# ---- tail
	var drop := lerpf(0.28, -0.16 - 0.10 * bank, minf(lean, 1.0)) if flying() else 0.28
	drop = lerpf(drop, -0.75, flare)
	m.set_shader_parameter("tail_dir", Vector3(0, -cos(drop), sin(drop)))
	m.set_shader_parameter("tail_up", Vector3(0, sin(drop), cos(drop)))
	m.set_shader_parameter("fan", fan)
	stand_on_legs(m)
	var bough: Vector4 = perch.get("bough", Vector4.ZERO)
	bough.w *= smoothstep(0.5, 0.05, global_position.distance_to(perch.at + perch.up * HIPS * grown)) if not perch.is_empty() and mode != HAND else 0.0
	m.set_shader_parameter("bough", bough)
	m.set_shader_parameter("hold_at", perch.get("at", Vector3.ZERO))
	# ---- head
	var local := (global_basis.orthonormalized().inverse() * gaze).normalized()
	var prone := smoothstep(0.55, 1.05, lean)
	var yaw_a := clampf(atan2(-local.x, -local.z), -2.7, 2.7)
	var pitch_a := clampf(asin(clampf(local.y, -1, 1)), -1.1, 1.1)
	var pitch_b := atan2(local.y, -local.z)
	var yaw_b := asin(clampf(-local.x, -1, 1))
	m.set_shader_parameter("turn", Vector4(yaw_a * (1.0 - prone), lerpf(pitch_a, pitch_b, prone), yaw_b * prone, tilt))
	m.set_shader_parameter("crane", crane)
	m.set_shader_parameter("fluff", fluff)
	var slow := lerpf(2.6, 1.3, drowse)
	m.set_shader_parameter("breath", (0.5 + 0.5 * sin(clock * slow)) * (0.7 + 0.8 * drowse))
	m.set_shader_parameter("throat", minf(throat, 1.0))
	m.set_shader_parameter("blink", blink)
	m.set_shader_parameter("pupil", lerpf(0.50, 0.86, dark) + 0.10 * alarm + 0.06 * sin(clock * 0.7))


func stand_on_legs(m: ShaderMaterial) -> void:
	var here := transform if mode == HAND else global_transform      # on the glove everything is told in its space
	var into := here.affine_inverse()
	var hips := PackedVector3Array([Vector3(0.024, -0.030, -0.004), Vector3(-0.024, -0.030, -0.004)])
	var ankles := PackedVector3Array()
	var feet := PackedVector3Array()
	var ahead := PackedVector3Array()
	var ups := PackedVector3Array()
	var hold := PackedFloat32Array()
	var round_: float = perch.get("radius", 0.0)
	var on: Vector3 = perch.get("at", global_position)
	var k := legs * smoothstep(0.16, 0.03, here.origin.distance_to(on + perch.get("up", Vector3.UP) * HIPS * grown)) if mode == HAND else legs if mode == PERCH else legs * smoothstep(0.45, 0.12, here.origin.distance_to(on + perch.get("up", Vector3.UP) * HIPS * grown))
	var facing := Basis(Vector3.UP, here.basis.get_euler().y if mode == HAND else heading)
	for i in 2:
		var side := 1.0 if i == 0 else -1.0
		# folded under the tail in flight; hanging forward, claws open, before she touches
		var tucked := Vector3(side * 0.020, -0.116, -0.026)
		var reach := Vector3(side * 0.030, -0.118, -0.052)
		var foot := tucked.lerp(reach, minf(legs * 1.6, 1.0))
		var dir := Vector3(0, -1, 0).slerp(Vector3(side * 0.12, 0.25, -0.96).normalized(), minf(legs * 1.4, 1.0))
		var up := Vector3(0, 0, 1).slerp(Vector3(0, 0.96, 0.25).normalized(), minf(legs * 1.4, 1.0))
		var curl := lerpf(55.0, 8.0, minf(legs * 1.4, 1.0))
		if k > 0.0 and not perch.is_empty():
			var across: Vector3 = facing.x
			var axis: Vector3 = perch.axis
			if axis.length() > 0.5:
				across = axis if axis.dot(facing.x) > 0.0 else -axis
			var normal: Vector3 = (perch.up - across * perch.up.dot(across)).normalized()
			var spot: Vector3 = into * (on + across * side * APART * grown)
			var fwd: Vector3 = (into.basis * normal.cross(across)).normalized()
			fwd = fwd.rotated((into.basis * normal).normalized(), -side * 0.14 if axis.length() < 0.5 else 0.0)
			foot = foot.lerp(spot, k)
			dir = dir.lerp(fwd, k).normalized()
			up = up.lerp((into.basis * normal).normalized(), k)
			curl = lerpf(curl, grown / round_ if round_ > 0.001 else 0.0, k)
		up = (up - dir * up.dot(dir)).normalized()
		foot = hips[i] + (foot - hips[i]).limit_length(THIGH + SHANK + 0.004)      # a leg never stretches
		# knee and heel: the heel goes back
		var h := hips[i]
		var d := foot + up * 0.006 - h
		var l := clampf(d.length(), 0.012, THIGH + SHANK - 0.001)
		var n := d.normalized()
		var a := acos(clampf((THIGH * THIGH + l * l - SHANK * SHANK) / (2.0 * THIGH * l), -1.0, 1.0))
		var back := (-dir + n * dir.dot(n)).normalized()
		ankles.append(h + n * cos(a) * THIGH + back * sin(a) * THIGH)
		feet.append(foot)
		ahead.append(dir)
		ups.append(up)
		hold.append(curl)
	m.set_shader_parameter("hip", hips)
	m.set_shader_parameter("ankle", ankles)
	m.set_shader_parameter("foot", feet)
	m.set_shader_parameter("foot_dir", ahead)
	m.set_shader_parameter("foot_up", ups)
	m.set_shader_parameter("grip", hold)
