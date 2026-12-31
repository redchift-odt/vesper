extends RefCounted
## Runs the places of the great map: finds sites/<key>.gd, plans them all while loading, then
## builds them in the background around the player and hides those that are far away.

const NEAR := 520.0               # beyond, only the silhouette stays (metres past the radius)

var world
var list: Array = []
var busy := false


func setup(owner) -> void:
	world = owner
	for p in owner.atlas.plan.places:
		var path := "res://friches/sites/%s.gd" % p.key
		if not ResourceLoader.exists(path):
			continue
		var script = load(path)
		if script == null or not script.can_instantiate():
			push_error("Lieu illisible : " + path)
			continue
		var site = script.new()
		site.begin(owner, p)
		site.plan()
		var shape := Node3D.new()
		shape.name = site.host.name + "Loin"
		owner.add_child(shape)
		site.far(shape)
		if shape.get_child_count() == 0:
			shape.free()
		list.append(site)


func find(key: String):
	for s in list:
		if s.key == key:
			return s
	return null


func gap(site, p: Vector3) -> float:
	return Vector2(p.x, p.z).distance_to(site.place.at) - float(site.place.radius)


## Build one place now, in one go (loading screen: where the player wakes up).
func build_now(key: String) -> void:
	var s = find(key)
	if s and not s.built:
		s.quick = true
		await s.build()
		finish(s)


func finish(s) -> void:
	s.built = true
	if world.has_method("site_ready"):
		world.site_ready(s)


func update(camera: Camera3D, delta: float) -> void:
	var p := camera.global_position
	var next = null
	var close := INF
	for s in list:
		var d := gap(s, p)
		s.host.visible = d < NEAR
		if s.built:
			if d < 250.0:
				s.update(camera, delta)
		elif d < close:
			close = d
			next = s
	if next and not busy:
		busy = true
		next.clock = Time.get_ticks_usec()
		await next.build()
		finish(next)
		busy = false
