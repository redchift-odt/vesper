extends Node3D
## The hunter and the Berce-Colline: solid shapes that follow its bones, the ivy of its legs, the grapple
## points of its rim, and what carries whoever stands on it.
## before() runs ahead of the hunter's tick and moves the ground with everything that is on it; after() runs
## behind it, reads where the hunter now holds, and gives back to the camera the way really covered. The
## hunter's own code only ever knows a ground that stands still: running, jumping and gliding need no change.

const Marche := preload("res://friches/plus/colosse/marche.gd")
const Player := preload("res://friches/player.gd")
const NEAR := 130.0                 # solid within this distance
const ROWS := 38                    # see columns() in bake.gd
const TURNS := 24
const HIDDEN := 1 << 27              # layer of what only this script looks for
const GRIP := 0.40                  # body of a climber to the skin

var me
var march
var body
var world
var solids: Array[StaticBody3D] = []
var rids: Array[RID] = []
var walls: Array[StaticBody3D] = []
var columns: Array
var points: Array = []              # grapple: [bone, rest position]
var old: Array[Transform3D] = []
var now: Array[Transform3D] = []
var awake := false
var on := -1                        # bone that carries the hunter
var leg := -1                       # leg being climbed
var u := 0.0                        # how far up that leg, metres of the resting body (at the chest)
var last := Vector3.ZERO            # hunter before this tick, in the world
var seen := Vector3.INF             # hunter at the end of the previous tick
var carried := false
var drift := Vector3.ZERO           # speed of what carries
var held_by := -1                   # bone under the hook
var hook_was := "none"
var faced := INF                    # heading of the carrier at the last picture
var rule := Callable()              # climb_rule of the hunter before us
var bowing := 0.0


func build(owner_body, owner_march, owner_world) -> void:
	body = owner_body
	march = owner_march
	world = owner_world
	columns = body.book.get_meta("columns")
	var faces: Dictionary = body.book.get_meta("solids")
	var names: PackedStringArray = body.book.get_meta("bones")
	for i in Marche.BONES:
		var s := StaticBody3D.new()
		s.collision_layer = 0
		s.collision_mask = 0
		s.set_meta("bone", i)
		if faces.has(names[i]):
			shape(s, facing_out(faces[names[i]]))
		add_child(s)
		solids.append(s)
		rids.append(s.get_rid())
	for f in body.solids:
		shape(solids[0], f)
	for q in body.TREES:
		var c := CylinderShape3D.new()
		c.radius = 0.022 * q[3] + 0.06
		c.height = q[3] * 0.6
		var at := CollisionShape3D.new()
		at.shape = c
		at.position = Vector3(q[1], body.height(q[1], q[2]) + c.height * 0.5 - 0.3, q[2])
		solids[0].add_child(at)
	for k in 4:
		var w := StaticBody3D.new()
		w.collision_layer = 0
		w.collision_mask = 0
		w.set_meta("bone", 100 + k)
		var b := BoxShape3D.new()
		b.size = Vector3(2.2, 7.0, 1.0)
		var at := CollisionShape3D.new()
		at.shape = b
		w.add_child(at)
		add_child(w)
		walls.append(w)
	# Crooked roots lean out over the rim: the hook takes at their end, clear of the overhang.
	for q in body.perches:
		points.append([0, q])
	points.append([0, Vector3(0, 38.6, -24.0)])
	points.append([0, Vector3(1.0, 39.5, 26.0)])
	points.append([Marche.HEAD, Vector3(0, 48.6, -48.0)])


## The sculpture turns its triangles the other way round from the engine.
static func facing_out(faces: PackedVector3Array) -> PackedVector3Array:
	var out := faces.duplicate()
	for i in range(0, out.size(), 3):
		var b := out[i + 1]
		out[i + 1] = out[i + 2]
		out[i + 2] = b
	return out


func shape(under: Node, faces: PackedVector3Array) -> void:
	var c := ConcavePolygonShape3D.new()
	c.set_faces(faces)
	var at := CollisionShape3D.new()
	at.shape = c
	under.add_child(at)


func take(hunter) -> void:
	me = hunter
	if me and me.climb_rule != Callable(self, "climbable"):
		rule = me.climb_rule
		me.climb_rule = climbable


## Legs, and the muzzle when it lies on the grass.
func climbable(p: Vector3, n: Vector3) -> bool:
	if awake:
		var hit: Dictionary = me.ray(p + n * 0.2, p - n * 0.2)
		if not hit.is_empty() and hit.collider.has_meta("bone"):
			var b: int = hit.collider.get_meta("bone")
			return b >= 100 or leg >= 0 or (b >= Marche.HEAD and bowing > 0.5)
	if rule.is_valid():
		return rule.call(p, n)
	return world.climbable(p, n)


func rouse(yes: bool) -> void:
	if yes == awake:
		return
	awake = yes
	for s in solids:
		s.collision_layer = 1 if yes else 0
	if not yes:
		for w in walls:
			w.collision_layer = 0
		on = -1
		leg = -1


# ---------------------------------------------------------------- ahead of the hunter

func before(bones: Array[Transform3D], dt: float) -> void:
	old = now
	now = bones.duplicate()
	if old.is_empty():
		old = now
	carried = false
	if me == null:
		return
	var at: Vector3 = me.global_position
	var reach := Vector2(at.x - now[0].origin.x, at.z - now[0].origin.z).length()
	rouse(reach < NEAR + (12.0 if awake else 0.0) or on >= 0)
	if not awake:
		return
	for i in Marche.BONES:
		PhysicsServer3D.body_set_state(rids[i], PhysicsServer3D.BODY_STATE_TRANSFORM, now[i])
	if seen.is_finite() and at.distance_to(seen) > 3.0:
		on = -1                     # moved by something else: a journey, a memory
		leg = -1
	last = at
	if leg >= 0:
		var a := spot(old, leg, u)
		var b := spot(now, leg, u)
		var turn := Basis(Vector3.UP, angle_difference(yaw_of(old[0]), yaw_of(now[0])))
		me.global_position = b + turn * (at - a)
		me.climb_normal = turn * me.climb_normal
		if me.state == "mantle":
			me.mantle_from = b + turn * (me.mantle_from - a)
			me.mantle_to = now[0] * (old[0].affine_inverse() * me.mantle_to)
		drift = (b - a) / dt
		carried = true
	elif on >= 0:
		var t := now[on] * old[on].affine_inverse()
		me.global_position = t * at
		me.safe_pos = t * me.safe_pos
		if me.state == "mantle":
			me.mantle_from = t * me.mantle_from
			me.mantle_to = t * me.mantle_to
		elif me.state == "climb":
			me.climb_normal = (t.basis * me.climb_normal).slide(Vector3.UP).normalized()
		drift = (me.global_position - at) / dt
		carried = true
	if me.hook.state == "none":
		held_by = -1
	elif held_by >= 0:
		var t := now[held_by] * old[held_by].affine_inverse()
		me.hook.point = t * me.hook.point
		if me.hook.state == "attached":
			me.hook.pos = me.hook.point
	raise_walls()
	shove(dt)


static func yaw_of(t: Transform3D) -> float:
	return atan2(t.basis.z.x, t.basis.z.z)


## Point of the axis of a leg at height h of the resting body, in the world.
func spot(b: Array[Transform3D], k: int, h: float) -> Vector3:
	var axis: PackedVector3Array = columns[k].axis
	var i := clampi(int(h), 0, ROWS - 2)
	var p := axis[i].lerp(axis[i + 1], clampf(h - i, 0.0, 1.0))
	if h < 0.0:
		p.y = h
	var low := smoothstep(13.8, 16.2, h)
	var high := smoothstep(21.0, 30.0, h)
	if high >= 1.0:
		return b[0] * p
	var out := (b[Marche.SHIN + k] * p) if low < 1.0 else Vector3.ZERO
	if low > 0.0:
		out = out.lerp(b[Marche.THIGH + k] * p, low)
	if high > 0.0:
		out = out.lerp(b[0] * p, high)
	return out


## Height of the resting body at which the leg k passes at the height y of the world.
func rise(b: Array[Transform3D], k: int, y: float, from := -1.0) -> float:
	var h := from if from >= 0.0 else clampf(y - spot(b, k, 0.0).y, 0.0, 36.9)
	for n in 5:
		var gap := y - spot(b, k, h).y
		if absf(gap) < 0.002:
			break
		h = clampf(h + gap, -3.0, 36.99)
	return h


## Direction around the leg: 0 on the outside, turning towards the front.
func bearing(k: int, d: Vector3) -> float:
	var side := signf(march.rest[Marche.THIGH + k].x)
	var right := now[0].basis.x
	right.y = 0.0
	right = right.normalized() * side
	var ahead := Vector3.UP.cross(right) * side            # the way it walks
	return atan2(d.dot(ahead), d.dot(right))


func towards(k: int, a: float) -> Vector3:
	var side := signf(march.rest[Marche.THIGH + k].x)
	var right := now[0].basis.x
	right.y = 0.0
	right = right.normalized() * side
	return right * cos(a) + Vector3.UP.cross(right) * side * sin(a)


func skin(k: int, h: float, a: float) -> float:
	var r: PackedFloat32Array = columns[k].radius
	var row := clampf(h, 0.0, ROWS - 1.01)
	var i := int(row)
	var t := fposmod(a / TAU * TURNS, TURNS)
	var j := int(t)
	var j2 := (j + 1) % TURNS
	return lerpf(lerpf(r[i * TURNS + j], r[i * TURNS + j2], t - j), lerpf(r[(i + 1) * TURNS + j], r[(i + 1) * TURNS + j2], t - j), row - i)


func crest(k: int, a: float) -> float:
	var t: PackedFloat32Array = columns[k].top
	return t[posmod(roundi(a / TAU * TURNS), TURNS)]


## In front of the hunter, each leg close by shows a smooth wall: always upright, always facing them, laid on
## the skin at the height of their chest. The sculpted leg itself lets them through meanwhile.
func raise_walls() -> void:
	var at: Vector3 = me.global_position
	var chest := at.y + 1.2
	for k in 4:
		var w := walls[k]
		var base: Vector3 = now[Marche.FOOT + k] * march.rest[Marche.FOOT + k]
		var hip: Vector3 = now[Marche.THIGH + k] * march.rest[Marche.THIGH + k]
		var close := minf(Vector2(at.x - base.x, at.z - base.z).length(), Vector2(at.x - hip.x, at.z - hip.z).length()) < 19.0
		var low := on != 0 or leg == k
		var active := close and low
		var h := 0.0
		if active:
			h = rise(now, k, chest)
			active = h < 36.9
		var solid := 1
		if active:
			var p := spot(now, k, h)
			var d := Vector3(at.x - p.x, 0, at.z - p.z)
			var far := d.length()
			var a := bearing(k, d)
			var r := skin(k, h, a)
			active = far < r + 6.0 and far > 0.05
			if active:
				solid = 0
				var n := d / far
				var top := spot(now, k, crest(k, a)).y
				var y := minf(chest, top - 3.5)
				var frame := Transform3D(Basis(Vector3.UP.cross(n), Vector3.UP, n), Vector3(p.x, y, p.z) + n * (r - 0.5))
				PhysicsServer3D.body_set_state(w.get_rid(), PhysicsServer3D.BODY_STATE_TRANSFORM, frame)
		w.collision_layer = 1 if active else 0
		solids[Marche.THIGH + k].collision_layer = solid
		solids[Marche.SHIN + k].collision_layer = solid


## A foot in the air touches nobody; where it is about to land, the air it drives before it pushes the hunter aside.
func shove(dt: float) -> void:
	var at: Vector3 = me.global_position
	for k in 4:
		var b: Vector2 = march.beat(k, march_s)
		var up: bool = b.y > march.duty + 0.02 and b.y < 0.985
		solids[Marche.FOOT + k].collision_layer = HIDDEN if leg >= 0 else (1 if not up or on == Marche.FOOT + k else 0)
		if leg == k or on >= 0 or me.state in ["fainted", "down"]:
			continue
		var p := spot(now, k, clampf(at.y + 0.9 - now[Marche.FOOT + k].origin.y, 0.0, 12.0)) if not up else (march.print_of(k, int(b.x) + 1)[0] as Vector3)
		var d := Vector3(at.x - p.x, 0, at.z - p.z)
		var far := maxf(d.length(), 0.05)
		if up and b.y > 0.90 and far < 6.4 and at.y < p.y + 6.0:
			var left: float = maxf((1.0 - b.y) * march.stride / maxf(march_v, 0.4), 0.05)
			var push := minf((6.6 - far) / left, 11.0)
			var step: Vector3 = d / far * push * dt
			me.move_and_collide(step)
		elif not up and me.state != "climb" and far < skin(k, 1.5, bearing(k, d)) + 0.2 and at.y < p.y + 12.0 and at.y > p.y - 4.0:
			me.move_and_collide(d / far * minf(skin(k, 1.5, bearing(k, d)) + 0.25 - far, 6.0 * dt))


var march_s := 0.0
var march_v := 0.0


# ---------------------------------------------------------------- behind the hunter

func after(dt: float) -> void:
	if me == null or not awake:
		seen = me.global_position if me else Vector3.INF
		return
	var state: String = me.state
	var was_on := on
	var was_leg := leg
	if me.hook.state != "none" and hook_was == "none":
		held_by = grasped(me.hook.point)
	if hook_was == "attached" and me.hook.state == "none" and state == "air":
		swing_in()
	hook_was = me.hook.state
	if state == "climb":
		if leg < 0:
			leg = nearest_leg()
			if leg >= 0:
				u = rise(now, leg, me.global_position.y + 1.2)
				on = -1
				hold(true)
			else:
				var n: Vector3 = me.climb_normal
				var chest: Vector3 = me.global_position + Vector3.UP * 1.2
				on = bone_of(me.ray(chest + n * 0.3, chest - n * 1.2))
				if on >= 100:
					on = Marche.SHIN + on - 100
		if leg >= 0:
			follow(dt)
	else:
		if leg >= 0 and state == "mantle" and over < 0 and not land(me.mantle_dir):
			over = 0
		if leg >= 0 and state != "mantle":
			leg = -1
			hold(false)
			on = under()
			if on < 0 and over >= 0:
				on = over
			over = -1
			if on < 0 and state != "ground":
				me.velocity += drift * Vector3(1, 0.3, 1)
				was_on = -1
		elif leg < 0:
			if state in ["ground", "slide"] or (me.is_on_floor() and state != "mantle"):
				on = under()
			elif on >= 0 and state != "mantle" and not within():
				on = -1
	if on < 0 and leg < 0 and state != "climb" and swallowed():
		on = 0
	keep_still(state)
	if was_on >= 0 and on < 0 and state != "ground":
		me.velocity += drift                       # who leaves it keeps its pace
	elif was_on < 0 and was_leg < 0 and on >= 0:
		var v: Vector3 = (now[on] * (old[on].affine_inverse() * me.global_position) - me.global_position) / dt
		me.velocity -= Vector3(v.x, 0, v.z)
	if carried:
		me.prev_pos = last
	me.cur_pos = me.global_position
	seen = me.global_position


## Moves the climber along the slant of the leg, and gently round to the outside before the belly.
func follow(dt: float) -> void:
	var at: Vector3 = me.global_position
	var p := spot(now, leg, u)
	var h := rise(now, leg, at.y + 1.2, u)
	var q := spot(now, leg, h)
	var d := Vector3(at.x - p.x, 0, at.z - p.z)
	var a := bearing(leg, d)
	var limit := lerpf(PI, deg_to_rad(38.0), smoothstep(13.0, 25.0, h))
	var turn := 0.0
	if absf(a) > limit:
		turn = -signf(a) * minf(absf(a) - limit, dt * 1.1)
		a += turn
	var n := towards(leg, a)
	var far := move_toward(d.length(), skin(leg, h, a) + GRIP, dt * 3.0)
	me.global_position = Vector3(q.x, at.y, q.z) + n * far
	if turn != 0.0:
		me.yaw += turn * signf(march.rest[Marche.THIGH + leg].x)
	me.climb_normal = n
	u = h
	if me.velocity.y > 0.5 and h > crest(leg, a) - 1.1:
		land(-n)


## Over the edge: from the ivy onto the grass, wherever the back really is.
func land(inward: Vector3) -> bool:
	var feet: Vector3 = me.global_position
	for i in 9:
		var p := feet + inward * (0.9 + 0.4 * i)
		var ask := PhysicsRayQueryParameters3D.create(p + Vector3.UP * 7.0, p + Vector3.DOWN * 0.5, 1 | HIDDEN, [me.get_rid()])
		var hit: Dictionary = me.get_world_3d().direct_space_state.intersect_ray(ask)
		var b := bone_of(hit)
		if b < 0 or b >= 100 or hit.normal.y < 0.66:
			continue
		var top: Vector3 = hit.position + Vector3.UP * 0.06
		me.mantle_from = feet
		me.mantle_to = top
		me.mantle_dir = inward
		me.mantle_t = 0.0
		me.mantle_time = clampf(0.16 * feet.distance_to(top) + 0.1, 0.35, 0.9)
		me.mantle_speed = 1.5
		me.velocity = Vector3.ZERO
		me.state = "mantle"
		over = b
		game_sfx("climb")
		return true
	return false


var over := -1                      # bone on which the hunter is hoisting themself

func game_sfx(what: String) -> void:
	me.game.sfx(what, me.global_position, -3.0)


## Let go at the end of a root: the swing goes on over the rim, onto the grass.
func swing_in() -> void:
	var at: Vector3 = me.global_position
	for q in points:
		var p := now[q[0]] * (q[1] as Vector3)
		if q[0] == 0 and at.distance_to(p) < 4.5:
			var inward := now[0].basis.x * -signf(q[1].x)
			inward = Vector3(inward.x, 0, inward.z).normalized()
			var v := (now[0].origin - old[0].origin) / 0.00833
			me.velocity = Vector3(v.x, 0, v.z) + inward * 6.0 + Vector3.UP * clampf(me.velocity.y, 8.0, 10.0)
			return


## Who does not walk stays on the same tuft of grass, however much the hill rocks.
func keep_still(state: String) -> void:
	var idle: bool = on >= 0 and state == "ground" and me.is_on_floor() and me._move_input() == Vector2.ZERO and Vector2(me.velocity.x, me.velocity.z).length() < 0.4
	if not idle:
		tuft = Vector3.INF
		return
	var q := now[on].affine_inverse() * (me.global_position as Vector3)
	if not tuft.is_finite() or tuft.distance_to(q) > 0.25:
		tuft = q
		return
	var p := now[on] * Vector3(tuft.x, q.y, tuft.z)
	me.global_position = Vector3(p.x, me.global_position.y, p.z)


var tuft := Vector3.INF


## Slipped under the skin, by whatever accident: back on the grass above.
func swallowed() -> bool:
	var q := now[0].affine_inverse() * (me.global_position as Vector3)
	if absf(q.x) > 13.0 or q.z < -21.0 or q.z > 25.0 or q.y < 20.0:
		return false
	var y: float = body.height(q.x, q.z)
	if y < 30.0 or q.y > y - 0.9:
		return false
	# Its shapes are solid from the outside only: seen from below, the belly stands between.
	var ask := PhysicsRayQueryParameters3D.create(now[0] * Vector3(q.x, 9.0, q.z), me.global_position + Vector3.UP * 0.2, 1, [me.get_rid()] + rids.slice(1))
	var hit: Dictionary = me.get_world_3d().direct_space_state.intersect_ray(ask)
	if bone_of(hit) != 0 or hit.normal.y > 0.0:
		return false
	me.global_position = now[0] * Vector3(q.x, y + 0.1, q.z)
	me.velocity = Vector3.ZERO
	return true


func nearest_leg() -> int:
	var n: Vector3 = me.climb_normal
	var chest: Vector3 = me.global_position + Vector3.UP * 1.2
	var hit: Dictionary = me.ray(chest + n * 0.3, chest - n * 1.3)
	var b := bone_of(hit)
	return b - 100 if b >= 100 else -1


## While on a leg, the sculpted flank and shoulder leave the way to the smooth wall: they would throw the
## climber off at every bulge. Only land() still sees them.
func hold(yes: bool) -> void:
	for i in [0, Marche.NECK, Marche.FOOT, Marche.FOOT + 1, Marche.FOOT + 2, Marche.FOOT + 3]:
		solids[i].collision_layer = HIDDEN if yes else 1


func bone_of(hit: Dictionary) -> int:
	return int(hit.collider.get_meta("bone")) if not hit.is_empty() and hit.collider.has_meta("bone") else -1


## Bone under the feet.
func under() -> int:
	var at: Vector3 = me.global_position
	var hit: Dictionary = me.ray(at + Vector3.UP * 0.4, at + Vector3.DOWN * 0.8)
	var b := bone_of(hit)
	if hit.is_empty() and on >= 0 and me.is_on_floor():
		return on
	return b if b < 100 else -1


## In the air, but still over its back or its head.
func within() -> bool:
	var at: Vector3 = me.global_position
	if on >= Marche.NECK:
		return at.distance_to(now[on] * march.rest[mini(on, Marche.HEAD)]) < 13.0
	if on != 0:
		return false
	var q := now[0].affine_inverse() * at
	return q.y > 31.5 and q.y < 62.0 and absf(q.x) < 17.5 and q.z > -34.0 and q.z < 33.0


func grasped(p: Vector3) -> int:
	for q in points:
		if p.distance_to(now[q[0]] * (q[1] as Vector3)) < 0.6:
			return q[0]
	var eye: Vector3 = me.eye_point()
	var d := (p - eye).normalized()
	var b := bone_of(me.ray(p - d * 0.8, p + d * 0.8))
	return b if b < 100 else Marche.SHIN + b - 100


func riding() -> bool:
	return on >= 0 or leg >= 0


# ---------------------------------------------------------------- pictures

## The bones between two ticks: exactly where the camera of the hunter is drawn from.
func between(f: float) -> Array[Transform3D]:
	var out: Array[Transform3D] = []
	out.resize(Marche.BONES)
	for i in Marche.BONES:
		var a := old[i]
		var b := now[i]
		out[i] = Transform3D(a.basis.x.lerp(b.basis.x, f), a.basis.y.lerp(b.basis.y, f), a.basis.z.lerp(b.basis.z, f), a.origin.lerp(b.origin, f))
	return out


## The eyes turn with the ground, once per picture.
func turn_eyes(bones: Array[Transform3D]) -> void:
	if me == null or not awake or not riding():
		faced = INF
		return
	var y := yaw_of(bones[on if on >= 0 else 0])
	if is_finite(faced):
		var d := angle_difference(faced, y)
		if absf(d) < 0.05:
			me.yaw += d
	faced = y


func hooks() -> Array:
	var out := []
	if awake:
		for q in points:
			out.append(now[q[0]] * (q[1] as Vector3))
	return out
