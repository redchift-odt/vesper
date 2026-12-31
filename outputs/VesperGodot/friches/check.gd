extends SceneTree
## Visual and performance check of the Les Friches world (world.gd alone, no gameplay).
## godot --path outputs/VesperGodot --resolution 1600x900 -s res://friches/check.gd -- <out dir> [views] [q=0|1|2] [final] [perf]
##   views : camp plaza street lake viaduct court aerial (all when none is given)
##   at=x,y,z,tx,ty,tz,name : free view (eye, target, heights above the ground), e.g. a close-up; repeatable
##   final : 1920x1080 JPGs named Friches-*.jpg for the README, kept under ~600 KB
##   perf  : no screenshots, vsync off, prints the average FPS of every view and of a walk

# [eye, target, README name]; y values are heights above the ground (eye level is 1.7 m).
const VIEWS := {
	"camp": [Vector3(9.5, 1.7, 140.5), Vector3(-2, 1.0, 126), "Camp"],
	"plaza": [Vector3(15, 1.7, 59), Vector3(0, 7, 37), "Place"],
	"street": [Vector3(21, 1.7, 12), Vector3(19, 3.5, -40), "Rue"],
	"lake": [Vector3(62, 1.7, 19), Vector3(100, 0.5, -15), "Bassin"],
	"viaduct": [Vector3(28, 1.7, -76), Vector3(0, 9, -100), "Viaduc"],
	"court": [Vector3(-63, 1.7, -27), Vector3(-90, 22, -50), "Tours"],
	"aerial": [Vector3(50, 34, 70), Vector3(-10, 4, 0), "Vue"],
}
const FOV := 75.0

var world
var cam: Camera3D
var out := ""
var quality := 2
var final := false
var perf := false
var want: Array = []
var free_views := {}


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	out = args[0] if args.size() > 0 else ProjectSettings.globalize_path("res://../")
	for a in args.slice(1):
		if a.begins_with("q="):
			quality = int(a.substr(2))
		elif a.begins_with("at="):
			var n: PackedStringArray = a.substr(3).split(",")
			free_views[n[6]] = [Vector3(float(n[0]), float(n[1]), float(n[2])), Vector3(float(n[3]), float(n[4]), float(n[5])), n[6]]
		elif a == "final":
			final = true
		elif a == "perf":
			perf = true
		else:
			want.append(a)
	if perf:
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		Engine.max_fps = 0
	DirAccess.make_dir_recursive_absolute(out)
	call_deferred("run")


func setup() -> void:
	var stage := Node3D.new()
	root.add_child(stage)
	var w = load("res://friches/world.gd").new()
	stage.add_child(w)
	var t0 := Time.get_ticks_usec()
	w.build(quality)
	print("build ms: %.0f (quality %d)" % [(Time.get_ticks_usec() - t0) / 1000.0, quality])
	cam = Camera3D.new()
	cam.fov = FOV
	cam.near = 0.05
	cam.far = 900
	stage.add_child(cam)
	cam.current = true
	world = w


func _process(delta: float) -> bool:
	if world != null and cam != null and world.has_method("update_fx"):
		world.update_fx(cam, delta)
	return false


func place(from: Vector3, to: Vector3) -> void:
	var t: Object = world.terrain
	cam.position = from + Vector3(0, t.height(from.x, from.z), 0)
	cam.look_at(to + Vector3(0, t.height(to.x, to.z), 0))


func shot(key: String, frames := 120) -> void:
	var v: Array = free_views.get(key, VIEWS.get(key))
	place(v[0], v[1])
	for i in frames:
		await process_frame
	var image := root.get_texture().get_image()
	if final:
		var path := out.path_join("Friches-%s.jpg" % v[2])
		for q in [0.86, 0.8, 0.74, 0.68, 0.6]:
			image.save_jpg(path, q)
			if FileAccess.get_file_as_bytes(path).size() < 600 * 1024:
				break
		print("shot ", path, " ", FileAccess.get_file_as_bytes(path).size() / 1024, " KB")
	else:
		image.save_jpg(out.path_join(key + ".jpg"), 0.9)
		print("shot ", key)


func measure(frames: int) -> float:
	var t0 := Time.get_ticks_usec()
	for i in frames:
		await process_frame
	return frames / ((Time.get_ticks_usec() - t0) / 1000000.0)


func run() -> void:
	setup()
	if perf:
		await run_perf()
		quit()
		return
	for k in VIEWS:
		if (want.is_empty() and free_views.is_empty()) or k in want:
			await shot(k, 160 if final else 120)
	for k in free_views:
		await shot(k)
	quit()


func run_perf() -> void:
	var total := 0.0
	var n := 0
	for k in VIEWS:
		if not want.is_empty() and not k in want:
			continue
		var v: Array = VIEWS[k]
		place(v[0], v[1])
		for i in 60:
			await process_frame
		var fps: float = await measure(240)
		total += fps
		n += 1
		print("perf q%d %-8s %6.1f fps  %d prims  %d draws" % [quality, k, fps,
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)])
	# Walk from the camp down the trail, across the plaza and along a street, at hunter height.
	var path := [Vector3(0, 0, 120), Vector3(0, 0, 70), Vector3(10, 0, 40), Vector3(20, 0, 20), Vector3(20, 0, -40), Vector3(-20, 0, -60)]
	var frames := 0
	var t0 := Time.get_ticks_usec()
	for s in path.size() - 1:
		var a: Vector3 = path[s]
		var b: Vector3 = path[s + 1]
		var steps := int(a.distance_to(b) / 0.25)
		for i in steps:
			var p := a.lerp(b, float(i) / steps)
			var ahead := p + (b - a).normalized() * 6.0
			var gy: float = world.terrain.height(p.x, p.z)
			cam.position = p + Vector3(0, gy + 1.7, 0)
			cam.look_at(ahead + Vector3(0, world.terrain.height(ahead.x, ahead.z) + 1.6, 0))
			await process_frame
			frames += 1
	var walk := frames / ((Time.get_ticks_usec() - t0) / 1000000.0)
	print("perf q%d walk     %6.1f fps" % [quality, walk])
	if n > 0:
		print("perf q%d views average %.1f fps" % [quality, total / n])
