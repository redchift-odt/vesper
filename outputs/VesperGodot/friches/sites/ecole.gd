extends "res://friches/sites/chemins/lieu.gd"
## L'École du talus: an ash has taken a seat in the classroom, the clock says half past four for ever, and the
## bell belongs to everybody: it rings from its rope, and when a grappling hook bites its beam. The swallows that
## have taken the attic go out at the first stroke, like a class.
## Models: outputs/Blender/friches/chemin_ecole.py.

const Flock := preload("res://friches/sites/chemins/nuee.gd")

var swallows
var swing := 0.0                   # angle of the bell, radians
var speed := 0.0
var strokes := 0                   # how many times it still has to strike
var hooked := false
var breeze := 0.0


func plan() -> void:
	super()
	for m in marks_of("cloche"):
		acts.append({"at": m.at, "text": "Sonner la cloche de l'école", "do": func(_game) -> void: ring(), "reach": 2.8})


## A good pull on the rope: the bell leaves at once and dies down on its own.
func ring(push := 5.2) -> void:
	speed += push if swing <= 0.0 else -push
	strokes = 5
	call_out(-1.0)
	birds()
	if offers() and game():
		later(5.0, func() -> void: gift(100, "Trente-deux hirondelles. Le registre en attendait trente-trois : la dernière arrivait en retard.", {"cristal_eau": 2}))


func call_out(loud: float) -> void:
	var g = game()
	if g and moving.has("cloche"):
		g.sfx("cloche_loin", moving.cloche.global_position, loud)


func dress_up() -> void:
	if not offers() or not moving.has("cloche"):
		return
	var bell: Vector3 = rest_pose.cloche.origin
	var ridge: Array = doc.skyline[0]
	var roof := vec(ridge)
	roof.y = shift.y + ridge[7] - 0.4
	var doors := [bell + Vector3(0, 0.4, 0)]
	for k in 5:                        # they come out all along the ridge
		doors.append(roof.lerp(bell, k / 5.0) + Vector3(0, 0.2, 0))
	swallows = Flock.new(host, doors, bell + Vector3(0, -2.0, 0), 32, 24.0, {"reach": 10.5, "size": 2.0})


## « Quand la cloche sonne, la forêt répond, puis elle range ses oiseaux. »
func birds() -> void:
	var g = game()
	if g and moving.has("cloche"):
		g.sfx("bird_flutter", moving.cloche.global_position + Vector3(0, 2, 0), -4.0)
	if swallows:
		if swallows.age < 0.0:
			voice("envol", rest_pose.cloche.origin, -5.0, 11.0)
		swallows.fly()


func move(delta: float, t: float) -> void:
	if not moving.has("cloche"):
		return
	var step := minf(delta, 0.05)
	if swallows:
		swallows.update(delta)
	watch_hook()
	var before := speed
	speed += (-sin(swing) * 19.0 - speed * 0.55) * step
	swing = clampf(swing + speed * step, -1.25, 1.25)
	if strokes > 0 and before * speed < 0.0:           # the clapper falls at the end of each swing
		strokes -= 1
		if absf(swing) > 0.22:
			call_out(lerpf(-14.0, -2.0, clampf(absf(swing) / 0.9, 0.0, 1.0)))
	var bell: Transform3D = rest_pose.cloche
	moving.cloche.transform = bell * Transform3D(Basis(Vector3.RIGHT, swing), Vector3.ZERO)
	breeze = 0.10 * sin(t * 1.9) * (0.45 + 0.55 * sin(t * 0.23)) + 0.02 * sin(t * 3.1)
	var seat: Transform3D = rest_pose.balancoire
	moving.balancoire.transform = seat * Transform3D(Basis(Vector3.RIGHT, breeze) * Basis(Vector3.UP, 0.05 * sin(t * 0.7)), Vector3.ZERO)


## A hook that catches the beam of the bell rings it, once per throw.
func watch_hook() -> void:
	var g = game()
	var hook = g.player.hook if g and "player" in g and g.player and "hook" in g.player else null
	var on: bool = hook != null and hook.state == "attached" and hook.point.distance_to(moving.cloche.global_position) < 1.8
	if on and not hooked:
		ring(4.0)
	hooked = on
