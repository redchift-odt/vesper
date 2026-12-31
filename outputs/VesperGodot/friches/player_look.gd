extends SceneTree
## Contact sheets of the first-person weapons in a neutral light (no world, no gameplay).
##   godot --path outputs/VesperGodot --position 9000,9000 --resolution 960x540 -s res://friches/player_look.gd -- <dir> <classes> <poses> [tier=0]
## classes: 0..5 joined by commas; poses: names of SETS joined by commas, or "name@t" for one moment of a track.

const Classes := preload("res://friches/classes.gd")
const SETS := {
	"idle": [{}],
	"run": [{"sprint": 1.0, "walk_phase": 1.2, "bob": 1.0}],
	"ads": [{"ads": 1.0, "fov": 58}],
	"fire": [{"fire": 2}],
	"wall": [{"wall": 1.0}],
	"bash": [{"melee": 0.72}],
	"guard": [{"guard": 1.0}],
	"push": [{"cast": 0.6, "cast_style": "push"}],
	"raise": [{"cast": 0.6, "cast_style": "raise"}],
	"throw": [{"cast": 0.75, "cast_style": "throw"}],
	"slam": [{"cast": 0.55, "cast_style": "slam"}],
	"hook": [{"hook_target": Vector3(-4, 9, -20)}],
	"climb": [{"lower": 1.0, "hands": "climb", "hand_clock": 1.2}],
	"glide": [{"lower": 1.0, "hands": "glide"}],
	"swim": [{"lower": 1.0, "hands": "swim", "hand_clock": 2.2}],
	"carve": [{"lower": 1.0, "hands": "carve", "hand_clock": 0.4}],
	"gather": [{"lower": 1.0, "hands": "gather", "hand_clock": 0.4}],
	"drink": [{"lower": 0.4, "hands": "drink", "hand_clock": 0.55}],
	"vault": [{"lower": 1.0, "hands": "vault", "hand_clock": 0.4}],
	"bent": [{"draw": 1.0}],
	"reload": [{"reload_cycle": 0.08}, {"reload_cycle": 0.18}, {"reload_cycle": 0.24}, {"reload_cycle": 0.33}, {"reload_cycle": 0.5}, {"reload_cycle": 0.66}, {"reload_cycle": 0.76}, {"reload_cycle": 0.85}, {"reload_cycle": 0.94}],
	"shot": [{"shot_cycle": 0.08}, {"shot_cycle": 0.3}, {"shot_cycle": 0.42}, {"shot_cycle": 0.5}, {"shot_cycle": 0.65}, {"shot_cycle": 0.85}],
	"inspect": [{"inspect_t": 0.10}, {"inspect_t": 0.22}, {"inspect_t": 0.36}, {"inspect_t": 0.50}, {"inspect_t": 0.62}, {"inspect_t": 0.78}],
}

var out := ""
var cam: Camera3D
var vm
var tier := 0


func _initialize() -> void:
	call_deferred("run")


func studio() -> void:
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	var sky := Sky.new()
	var mat := ProceduralSkyMaterial.new()
	mat.sky_top_color = Color(0.32, 0.46, 0.66)
	mat.sky_horizon_color = Color(0.82, 0.84, 0.80)
	mat.ground_horizon_color = Color(0.50, 0.50, 0.40)
	mat.ground_bottom_color = Color(0.20, 0.22, 0.13)
	mat.sun_angle_max = 8.0
	sky.sky_material = mat
	env.environment.background_mode = Environment.BG_SKY
	env.environment.sky = sky
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.environment.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.environment.ssao_enabled = false
	root.add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-42, -48, 0)
	sun.light_color = Color(1.0, 0.94, 0.85)
	sun.light_energy = 2.4
	sun.shadow_enabled = true
	root.add_child(sun)
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(300, 300)
	ground.mesh = plane
	var gm := StandardMaterial3D.new()
	gm.albedo_color = Color(0.20, 0.24, 0.12)
	gm.roughness = 1.0
	ground.material_override = gm
	root.add_child(ground)
	cam = Camera3D.new()
	cam.fov = 74
	cam.near = 0.03
	cam.position = Vector3(0, 1.62, 0)
	root.add_child(cam)
	cam.current = true
	vm = load("res://friches/viewmodel.gd").new()
	cam.add_child(vm)
	root.msaa_3d = Viewport.MSAA_4X


func reset(kit: Dictionary) -> void:
	vm.set_tier(tier)
	vm.set_model(kit.model, kit.gun, kit.color)
	for k in ["raise", "free_l", "free_r", "lower_now", "sprint_now", "wall_now", "ads", "melee", "guard", "lower", "sprint", "cast", "draw", "vault", "wall", "hand_clock", "bob"]:
		vm.set(k, 0.0)
	vm.scoped = false
	vm.hands = ""
	vm.reload_cycle = -1.0
	vm.shot_cycle = 1.0
	vm.inspect_t = -1.0
	vm.inspect_w = 0.0
	vm.hook_target = Vector3.INF
	cam.fov = 74


func shot(state: Dictionary, frames := 30) -> Image:
	for k in state:
		if k in ["fire", "inspect_t"]:
			continue
		if k == "fov":
			cam.fov = state[k]
		else:
			vm.set(k, state[k])
	for i in frames:
		if state.has("inspect_t"):
			vm.inspect_t = state.inspect_t
		vm.animate(1.0 / 60.0)
	if state.has("fire"):
		vm.fire_kick()
		for i in int(state.fire):
			vm.animate(1.0 / 60.0)
	for i in 3:
		await process_frame
	return root.get_texture().get_image()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	out = args[0]
	DirAccess.make_dir_recursive_absolute(out)
	var tiers := "0"
	for a in args:
		if a.begins_with("tier="):
			tiers = a.trim_prefix("tier=")
	studio()
	await process_frame
	for c in args[1].split(","):
		for t in tiers:
			tier = int(t)
			for poses in args[2].split("/"):
				await sheet(int(c), poses)
	quit()


## One picture with every pose of the list, for one weapon in one state.
func sheet(c: int, poses: String) -> void:
	var kit: Dictionary = Classes.CLASSES[c]
	var frames: Array = []
	for name in poses.split(","):
		var list: Array = []
		if "@" in name:
			var q := name.split("@")
			list = [{{"reload": "reload_cycle", "shot": "shot_cycle", "inspect": "inspect_t"}[q[0]]: float(q[1])}]
		else:
			list = SETS[name]
		for s in list:
			reset(kit)
			frames.append(await shot(s))
	for im: Image in frames:
		im.convert(Image.FORMAT_RGB8)
	if poses.begins_with("idle"):
		print("sheet: weapon and hands cover %.1f %%" % (100.0 * await cover(frames[0])))
	var cols: int = 1 if frames.size() == 1 else (2 if frames.size() <= 4 else 3)
	var size: Vector2i = frames[0].get_size()
	var all := Image.create(size.x * cols, size.y * ceili(frames.size() / float(cols)), false, Image.FORMAT_RGB8)
	for i in frames.size():
		all.blit_rect(frames[i], Rect2i(Vector2i.ZERO, size), Vector2i(size.x * (i % cols), size.y * (i / cols)))
	var path := out.path_join("%d_%s_%d.jpg" % [c, poses.replace(",", "-").replace("@", "").left(40), tier])
	all.save_jpg(path, 0.9)
	print("sheet ", path)


## Share of the picture taken by the weapon, the hands and the sleeves.
func cover(full: Image) -> float:
	vm.visible = false
	for i in 3:
		await process_frame
	var bare := root.get_texture().get_image()
	vm.visible = true
	bare.convert(Image.FORMAT_RGB8)
	var one := full.get_data()
	var two := bare.get_data()
	var n := 0
	for i in range(0, one.size(), 3):
		if absi(one[i] - two[i]) + absi(one[i + 1] - two[i + 1]) + absi(one[i + 2] - two[i + 2]) > 6:
			n += 1
	return n * 3.0 / one.size()
