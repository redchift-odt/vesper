extends "res://friches/sites/chemins/lieu.gd"
## « L'Entre-deux », the houseboat of the hunter: hull, room, and what comes to furnish it. Built like a place of
## the paths but known to plus/logis.gd alone. Models: outputs/Blender/friches/chemin_logis.py.

const AT := Vector2(25.64, 461.99)
const Store := preload("res://friches/arms_store.gd")
const Pages := preload("res://friches/plus/vues/pages.gd")
const RIPPLES := preload("res://friches/plus/logis/reflets.gdshader")
const FLOOR := -1.5
const ROWS := 3                    # pictures on the wall: three rails of four
const TILE := Vector2i(400, 225)

var flame: MeshInstance3D
var glow: OmniLight3D
var heart: MeshInstance3D          # what still burns in the slag of the Braisard
var ripples: ShaderMaterial
var frames := {}                   # "tableaux", "portraits" -> MultiMeshInstance3D
var walls := {}                    # same keys -> MeshInstance3D: every image of the group in one draw
var hung := {}                     # same keys -> what is on the wall now, to change nothing for nothing
var arm := {}                      # the weapon on its rack
var arm_name := ""
var stage := -1
var near := false                  # somebody is close enough to hear the stove
var ready_ := false


func origin() -> Vector3:
	return Vector3(place.at.x, 0.0, place.at.y)


func weathering() -> Dictionary:
	return {}


func far(_node: Node3D) -> void:
	pass


## A point of the boat: x along it (south), y of the world, z towards the middle of the canal.
func aboard(x: float, y: float, z: float) -> Vector3:
	var m := mark("plafond")
	return Transform3D(Basis(Vector3.UP, m.yaw), Vector3(shift.x, 0, shift.z)) * Vector3(x, y, z)


func dress_up() -> void:
	look.skins.glass.set_shader_parameter("dust", 0.0)
	for n in ["foyer_1", "foyer_2", "foyer_3", "mobile"]:
		moving[n].visible = false
	for i in 7:
		moving["trophee_%d" % i].visible = false
	moving.cadre.queue_free()
	moving.erase("cadre")
	var m := mark("poele")
	var tongue := QuadMesh.new()
	tongue.center_offset = Vector3(0, 0.5, 0)
	var skin: ShaderMaterial = world.shader("fire")
	skin.set_shader_parameter("weather", look.weather)
	skin.set_shader_parameter("power", 1.0)
	skin.set_shader_parameter("speed", 0.7)
	flame = put(tongue, Transform3D(Basis.from_scale(Vector3(0.40, 0.34, 1.0)), m.at + Vector3(0, -0.14, 0)), skin, 26.0, false)
	var bed_of_embers := StandardMaterial3D.new()
	bed_of_embers.albedo_color = Color(0.10, 0.02, 0.01)
	bed_of_embers.emission_enabled = true
	bed_of_embers.emission = Color(1.0, 0.28, 0.06)
	bed_of_embers.emission_energy_multiplier = 1.6
	var pane := QuadMesh.new()
	pane.size = Vector2(0.24, 0.24)
	put(pane, frame_of(m) * Transform3D(Basis(), Vector3(0, 0, 0.02)), bed_of_embers, 26.0, false)
	glow = OmniLight3D.new()
	glow.light_color = Color(1.0, 0.52, 0.22)
	glow.omni_range = 4.2
	glow.omni_attenuation = 1.4
	glow.light_specular = 0.25
	glow.distance_fade_enabled = true
	glow.distance_fade_begin = 16.0
	glow.distance_fade_length = 6.0
	host.add_child(glow)
	glow.global_position = frame_of(m) * Vector3(0, 0.05, 0.42)
	await breath()
	doc.smoke = [[mark("fumee").at.x - shift.x, mark("fumee").at.y, mark("fumee").at.z - shift.z]]
	plumes()
	await breath()
	ripple()
	heart = MeshInstance3D.new()
	var ball := SphereMesh.new()
	ball.radius = 0.024
	ball.height = 0.055
	ball.radial_segments = 14
	ball.rings = 7
	var hot := StandardMaterial3D.new()
	hot.albedo_color = Color(0.2, 0.03, 0.0)
	hot.emission_enabled = true
	hot.emission = Color(1.0, 0.33, 0.05)
	hot.emission_energy_multiplier = 3.0
	heart.mesh = ball
	heart.material_override = hot
	heart.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	heart.visibility_range_end = 20.0
	host.add_child(heart)
	heart.global_transform = moving.trophee_6.global_transform * Transform3D(Basis(), Vector3(0, 0.062, 0.018))
	heart.visible = false
	for k in marks_of("nom"):
		var g = game()
		var sign_ := Label3D.new()
		sign_.text = "L’Entre-deux"
		if g:
			sign_.font = g.hud.serif
		sign_.font_size = 96
		sign_.pixel_size = 0.0021
		sign_.modulate = Color(0.20, 0.17, 0.12)
		sign_.outline_size = 0
		sign_.shaded = true
		sign_.double_sided = false
		sign_.alpha_cut = Label3D.ALPHA_CUT_OPAQUE_PREPASS
		sign_.visibility_range_end = 45.0
		host.add_child(sign_)
		sign_.global_transform = frame_of(k)
	await breath()
	ready_ = true


## Reflections of the water between the beams, when the sun is out.
func ripple() -> void:
	ripples = ShaderMaterial.new()
	ripples.shader = RIPPLES
	ripples.set_shader_parameter("power", 0.0)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var y := 0.688
	for q in [[0, 0], [1, 0], [1, 1], [0, 0], [1, 1], [0, 1]]:
		var along := lerpf(-3.12, 2.95, q[0])
		var across := lerpf(1.77, -0.5, q[1])
		st.set_uv2(Vector2(along + 3.2, 1.77 - across))
		st.set_normal(Vector3.DOWN)
		st.add_vertex(aboard(along, y, across))
	put(st.commit(), Transform3D(), ripples, 22.0, false)


func move(_delta: float, t: float) -> void:
	if not ready_:
		return
	var shiver := 1.0 + 0.10 * sin(t * 8.3) + 0.08 * sin(t * 13.1 + 1.0) + 0.05 * sin(t * 21.0)
	glow.light_energy = shiver * lerpf(0.55, 1.0, night)
	flame.basis = Basis.from_scale(Vector3(0.40, 0.34 * lerpf(0.9, 1.1, shiver * 0.5 + 0.1), 1.0))
	moving.mobile.transform = rest_pose.mobile * Transform3D(Basis(Vector3.UP, t * 0.11 + 0.4 * sin(t * 0.13)), Vector3.ZERO)
	if heart.visible:
		(heart.material_override as StandardMaterial3D).emission_energy_multiplier = 2.2 + 1.3 * sin(t * 1.7) * sin(t * 1.7)
	var sky = world.light
	var sun_height := float(sky.height) if sky and "height" in sky else 30.0
	var veil := 1.0 - float(sky.cover) if sky and "cover" in sky else 1.0
	var west := clampf(-float(sky.to_sun.x) * 0.8 + 0.45, 0.12, 1.0) if sky and "to_sun" in sky else 0.6
	ripples.set_shader_parameter("power", 0.55 * smoothstep(-0.5, 7.0, sun_height) * veil * veil * west)


## The stove is heard from the quay already, softly.
func listen(ear: Vector3) -> void:
	var d := ear.distance_to(glow.global_position)
	if d < 13.0 and not near:
		near = true
		voice("poele", glow.global_position, -9.0, 2.2, true)
	elif d > 17.0 and near:
		near = false
		if voices.has("poele"):
			voices.poele.stop()


func inside(p: Vector3) -> bool:
	var q := Transform3D(Basis(Vector3.UP, mark("plafond").yaw), Vector3(shift.x, 0, shift.z)).affine_inverse() * p
	return absf(q.z) < 1.9 and q.x > -3.2 and q.x < 3.9 and q.y > FLOOR - 0.4 and q.y < 0.6


# ---------------------------------------------------------------- what the hunter brings home

## slain: ids of the great beasts beaten; level: 0 to 3, how much of a home it is.
func furnish(slain: Array, level: int) -> void:
	for i in 7:
		moving["trophee_%d" % i].visible = i in slain
	heart.visible = 6 in slain
	stage = level
	for k in 3:
		moving["foyer_%d" % (k + 1)].visible = level > k
	moving.mobile.visible = level > 1


## Hangs the pictures of a group: images = [[path or "", ...] one per place, "" = nothing there yet].
func hang(group: String, paths: Array) -> void:
	if hung.get(group) == paths:
		return
	hung[group] = paths.duplicate()
	var here := frame_of(mark(group))
	var cols := 4
	var rows := ceili(paths.size() / float(cols))
	var tall := 0.2475 if group == "tableaux" else 0.192
	var pitch := Vector2(0.50, 0.355) if group == "tableaux" else Vector2(0.405, 0.262)
	var spots: Array[Transform3D] = []
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var some := false
	for i in paths.size():
		if paths[i] == "":
			continue
		some = true
		var c := Vector3((i % cols - (cols - 1) * 0.5) * pitch.x, ((rows - 1) * 0.5 - i / cols) * pitch.y, 0.0)
		var lean := Basis(Vector3.RIGHT, 0.05) * Basis(Vector3.BACK, 0.012 * sin(i * 2.4))        # hung by hand
		var f := here * Transform3D(lean, c + Vector3(0, 0, 0.012))
		spots.append(f * Transform3D(Basis.from_scale(Vector3.ONE * tall), Vector3.ZERO))
		var w := tall * 16.0 / 9.0
		for q in [[0, 1], [1, 0], [1, 1], [0, 1], [0, 0], [1, 0]]:
			st.set_uv(Vector2((i % cols + q[0]) / float(cols), (i / cols + q[1]) / float(rows)))
			st.set_normal(f.basis.z)
			st.add_vertex(f * Vector3((q[0] - 0.5) * w, (0.5 - q[1]) * tall, 0.004))
	if walls.has(group):
		walls[group].queue_free()
		frames[group].queue_free()
		walls.erase(group)
		frames.erase(group)
	if not some:
		return
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = look.part("cadre")
	mm.instance_count = spots.size()
	for i in spots.size():
		mm.set_instance_transform(i, spots[i])
		mm.set_instance_custom_data(i, Color(0, fposmod(i * 0.37, 1.0), 0, 1))
	var n := MultiMeshInstance3D.new()
	n.multimesh = mm
	n.layers = LAYER
	n.visibility_range_end = 40.0
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	host.add_child(n)
	frames[group] = n
	var skin := StandardMaterial3D.new()
	skin.roughness = 0.72
	skin.metallic_specular = 0.25
	skin.albedo_color = Color(0.86, 0.84, 0.80)
	skin.emission_enabled = true          # its own colours stay readable by lamplight
	skin.emission_energy_multiplier = 0.16
	walls[group] = put(st.commit(), Transform3D(), skin, 40.0, false)
	var sheet := Image.create(TILE.x * cols, TILE.y * rows, false, Image.FORMAT_RGB8)
	var job := WorkerThreadPool.add_task(func() -> void:
		for i in paths.size():
			if paths[i] == "":
				continue
			var im := Image.load_from_file(paths[i])
			if im == null:
				continue
			im.convert(Image.FORMAT_RGB8)
			im.resize(TILE.x, TILE.y, Image.INTERPOLATE_LANCZOS)
			sheet.blit_rect(im, Rect2i(Vector2i.ZERO, TILE), Vector2i(i % cols, i / cols) * TILE)
		sheet.generate_mipmaps())
	while not WorkerThreadPool.is_task_completed(job):
		await world.get_tree().process_frame
	WorkerThreadPool.wait_for_task_completion(job)
	skin.albedo_texture = ImageTexture.create_from_image(sheet)
	skin.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY
	skin.emission = Color.WHITE
	skin.emission_texture = skin.albedo_texture
	skin.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC


## The weapon in use, or rather its twin, lying on two pegs by the door.
func rest_weapon(model: String, tier: int) -> void:
	var name: String = Store.ARMS.get(model, "")
	if name + str(tier) == arm_name or not Store.has_arm(name):
		return
	arm_name = name + str(tier)
	if not arm.is_empty():
		arm.holder.queue_free()
	arm = Store.arm(name)
	if arm.is_empty():
		return
	Store.dress(arm, tier)
	var bounds := AABB()
	var first := true
	for part: Node3D in arm.root.get_children():
		for piece: MeshInstance3D in part.get_children():
			if piece.visible:
				var a: AABB = part.transform * piece.transform * piece.get_aabb()
				bounds = a if first else bounds.merge(a)
				first = false
	var long := maxf(bounds.size.z, bounds.size.y)
	var s := clampf(1.25 / maxf(long, 0.01), 0.7, 1.6)
	var turn := Basis(Vector3.UP, PI * 0.5) if bounds.size.z >= bounds.size.y else Basis(Vector3.UP, PI * 0.5) * Basis(Vector3.RIGHT, PI * 0.5)
	arm.holder = Node3D.new()
	host.add_child(arm.holder)
	arm.holder.global_transform = frame_of(mark("ratelier"))
	arm.holder.add_child(arm.root)
	arm.root.transform = Transform3D(turn.scaled(Vector3.ONE * s), Vector3.ZERO)
	arm.root.position = -(arm.root.transform.basis * bounds.get_center()) + Vector3(0, minf(bounds.size.y, bounds.size.z) * s * 0.22, 0)
