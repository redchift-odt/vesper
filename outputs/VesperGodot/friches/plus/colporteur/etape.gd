extends "res://friches/sites/chemins/lieu.gd"
## The cart of Ulysse the pedlar: built once like a place of the paths, then carried from one road to another.
## Everything is set in the axes of the cart; only the owl lives in those of the world, because it looks at people.
## Models: outputs/Blender/friches/chemin_colporteur.py. Known to plus/colporteur.gd alone.

const Fauna := preload("res://friches/fauna.gd")
const CARD := {"name": "Ulysse", "role": "Colporteur", "size": 1.06, "wide": 1.12, "iris": Color(0.98, 0.70, 0.20), "deep": Color(0.36, 0.16, 0.02), "lines": []}
const REEL := 19.0                 # height of the kite over the cart
const LINKS := 10                  # segments of its string

var owl := {}
var kite: Node3D
var string: MultiMesh
var string_node: MultiMeshInstance3D
var beads: Array[Node3D] = []      # paper lanterns along the string
var ram: MultiMesh
var ram_node: MultiMeshInstance3D
var lantern: OmniLight3D
var coals: OmniLight3D
var slate: Label3D
var halos: Array[ShaderMaterial] = []
var kindle: OmniLight3D            # the paper lantern under the kite: at night the two eyes float in the sky
var frame := Transform3D()
var drift := 0.0
var playing := false
var done := false


func origin() -> Vector3:
	return Vector3.ZERO


func weathering() -> Dictionary:
	return {}


func far(_node: Node3D) -> void:
	pass


func waters() -> void:
	pass


func growth() -> void:
	pass


func dress_up() -> void:
	kite = moving.cerf
	kite.extra_cull_margin = 3.0
	kite.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var thread := CylinderMesh.new()
	thread.top_radius = 0.006
	thread.bottom_radius = 0.006
	thread.height = 1.0
	thread.radial_segments = 4
	thread.rings = 0
	string = MultiMesh.new()
	string.transform_format = MultiMesh.TRANSFORM_3D
	string.mesh = thread
	string.instance_count = LINKS
	string_node = MultiMeshInstance3D.new()
	string_node.multimesh = string
	string_node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	string_node.visibility_range_end = 160.0
	string_node.top_level = true
	var flax := StandardMaterial3D.new()
	flax.albedo_color = Color(0.62, 0.56, 0.44)
	string_node.material_override = flax
	host.add_child(string_node)
	for i in 4:
		var n := MeshInstance3D.new()
		n.mesh = look.part("lampion")
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		n.scale = Vector3.ONE * (1.9 if i == 0 else 1.15)
		n.top_level = true
		host.add_child(n)
		beads.append(n)
	await breath()
	lantern = lamp(Vector3(-1.50, 3.45, -0.10), Color(1.0, 0.66, 0.34), 11.0)
	coals = lamp(mark("braises").at + Vector3(0, 0.25, 0), Color(1.0, 0.42, 0.14), 4.0)
	await turn()
	embers(mark("braises").at, 16, 0.0)
	await turn()
	var s: Vector3 = mark("fumee").at
	doc.smoke = [[s.x, s.y, s.z], [s.x + 0.05, s.y + 0.3, s.z], [s.x, s.y + 3.2, s.z - 0.2], [s.x + 0.2, s.y + 6.4, s.z - 0.5]]
	plumes()
	await turn()
	await lay_rug()
	halo(host, mark("lanterne").at, 2.6, 0.013)
	kindle = lamp(Vector3.ZERO, Color(1.0, 0.68, 0.36), 5.0)
	kindle.distance_fade_begin = 260.0
	kindle.top_level = true
	halo(beads[0], Vector3(0, -0.10, 0), 1.0, 0.008)
	await breath()
	await flock()
	slate = Label3D.new()
	var g = game()
	if g:
		slate.font = g.hud.serif
	slate.font_size = 64
	slate.pixel_size = 0.00098
	slate.width = 420.0
	slate.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	slate.modulate = Color(0.88, 0.86, 0.78)
	slate.outline_size = 0
	slate.shaded = true
	slate.double_sided = false
	slate.alpha_cut = Label3D.ALPHA_CUT_OPAQUE_PREPASS
	slate.visibility_range_end = 24.0
	host.add_child(slate)
	var m := mark("ardoise")
	slate.transform = Transform3D(Basis(Vector3.UP, m.yaw) * Basis(Vector3.RIGHT, -0.195), m.at)
	await breath()
	crowd = People.new()
	crowd.setup(self)
	crowd.host = Node3D.new()          # in the axes of the world
	world.add_child(crowd.host)
	owl = crowd.welcome("ulysse", {"who": CARD, "at": Vector3.ZERO, "yaw": 0.0, "job": "vendre", "path": []}, Vector3.ZERO)
	crowd.mesh(owl.hips, "ulysse_dos")
	done = true
	carry(frame)


## The rug lies on the grass, not under it: drawn forty centimetres nearer to the eye than it is.
func lay_rug() -> void:
	var n := put(look.model("tapis_u"), Transform3D(), null, 90.0)
	n.layers = LAYER
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var kin := {}                      # shader of the kit -> the same, drawn nearer
	for i in n.mesh.get_surface_count():
		await turn()
		var m: ShaderMaterial = n.mesh.surface_get_material(i).duplicate()
		if kin.has(m.shader):
			m.shader = kin[m.shader]
			n.set_surface_override_material(i, m)
			continue
		var s := Shader.new()
		kin[m.shader] = s
		var line := "up_view = (VIEW_MATRIX"
		s.code = m.shader.code.replace(line, "vec3 seen = (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;\n\tvec4 near_p = PROJECTION_MATRIX * vec4(seen * (1.0 - min(0.42 / max(length(seen), 0.01), 0.5)), 1.0);\n\tPOSITION = PROJECTION_MATRIX * vec4(seen, 1.0);\n\tPOSITION.z = near_p.z / near_p.w * POSITION.w;\n\t" + line)
		m.shader = s
		n.set_surface_override_material(i, m)
	await turn()


func halo(on: Node3D, p: Vector3, size: float, least: float) -> void:
	var n := MeshInstance3D.new()
	n.mesh = QuadMesh.new()
	var m := ShaderMaterial.new()
	m.shader = preload("res://friches/plus/colporteur/halo.gdshader")
	m.set_shader_parameter("size", size)
	m.set_shader_parameter("least", least)
	n.material_override = m
	n.custom_aabb = AABB(Vector3.ONE * -12.0, Vector3.ONE * 24.0)
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	n.position = p
	on.add_child(n)
	halos.append(m)


func lamp(p: Vector3, tint: Color, reach: float) -> OmniLight3D:
	var l := OmniLight3D.new()
	l.light_color = tint
	l.omni_range = reach
	l.omni_attenuation = 1.3
	l.light_specular = 0.3
	l.distance_fade_enabled = true
	l.distance_fade_begin = 70.0
	l.distance_fade_length = 20.0
	l.position = p
	host.add_child(l)
	return l


## Baudet, lent by the animals of the valley.
func flock() -> void:
	var g = game()
	var made: Dictionary = Fauna.read("ram")
	ram = MultiMesh.new()
	ram.transform_format = MultiMesh.TRANSFORM_3D
	ram.use_colors = true
	ram.use_custom_data = true
	ram.mesh = made.mesh
	ram.instance_count = 1
	ram_node = MultiMeshInstance3D.new()
	ram_node.multimesh = ram
	ram_node.visibility_range_end = 130.0
	if g and "fauna" in g and g.fauna and g.fauna.nodes.has("ram"):
		ram_node.material_override = g.fauna.nodes.ram.material_override
	else:                              # previews
		var info: Dictionary = made.info
		var joints := PackedVector3Array()
		for p in info.pivots:
			joints.append(Fauna.Model.vec(p))
		ram_node.material_override = Fauna.Model.material("beast_fauna", {
			"color_map": Fauna.Model.texture(Fauna.TEX + "ram_color.webp"), "normal_map": Fauna.Model.texture(Fauna.TEX + "ram_normal.jpg", true), "mask_map": Fauna.Model.texture(Fauna.TEX + "ram_mask.webp"),
			"P": joints, "graze": Fauna.Model.vec(info.graze), "bow": info.get("bow", 0.0), "leg_len": maxf(info.leg, 0.05), "size": info.size, "belly": info.belly, "duty": 0.25, "biped": info.biped, "flying": info.fly,
			"cap": 0.0, "shine": 0.0})
	host.add_child(ram_node)
	await breath()
	var m := mark("baudet")
	var f := Transform3D(Basis(Vector3.UP, m.yaw).scaled(Vector3.ONE * 1.32), m.at)
	ram.set_instance_transform(0, f)
	ram.set_instance_color(0, Color.WHITE)
	ram.set_instance_custom_data(0, Color(0, 0, 0, 0))
	var pack := put(look.model("bat"), f, null, 110.0)
	pack.layers = LAYER
	var rope := MeshInstance3D.new()   # its tether to the stake, slack
	var im := ImmediateMesh.new()
	var a: Vector3 = f * Vector3(0, 0.60, -0.50)
	var b: Vector3 = mark("piquet").at + Vector3(0, 0.62, 0)
	im.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
	for i in 13:
		var u := i / 12.0
		var p := a.lerp(b, u) - Vector3(0, 0.34 * 4.0 * u * (1.0 - u), 0)
		im.surface_set_normal(Vector3.UP)
		im.surface_add_vertex(p + Vector3(0, 0.008, 0))
		im.surface_set_normal(Vector3.UP)
		im.surface_add_vertex(p - Vector3(0, 0.008, 0))
	im.surface_end()
	rope.mesh = im
	var hemp := StandardMaterial3D.new()
	hemp.albedo_color = Color(0.45, 0.36, 0.24)
	hemp.cull_mode = BaseMaterial3D.CULL_DISABLED
	rope.material_override = hemp
	rope.visibility_range_end = 30.0
	host.add_child(rope)


# ---------------------------------------------------------------- moving house

## Sets the whole camp down. f: middle of the cart on the ground, +z towards the road.
func carry(f: Transform3D) -> void:
	frame = f
	host.global_transform = f
	PhysicsServer3D.body_set_state(body, PhysicsServer3D.BODY_STATE_TRANSFORM, f)
	if not done:
		return
	var m := mark("ulysse")
	var p: Vector3 = f * m.at
	p.y = atlas.height(p.x, p.z)
	owl.node.global_position = p
	owl.node.rotation.y = f.basis.get_euler().y + m.yaw
	owl.yaw = owl.node.rotation.y
	owl.home = p
	owl.at = p
	drift = rng.randf() * 100.0
	fly(0.0)


## The ground under the cart, as a plane: the wheels touch on both sides.
static func ground_frame(land, at: Vector2, yaw: float) -> Transform3D:
	var b := Basis(Vector3.UP, yaw)
	var h := func(u: float, v: float) -> float:
		var q := b * Vector3(u, 0, v)
		return land.height(at.x + q.x, at.y + q.z)
	var along: float = (h.call(1.4, 0.0) - h.call(-1.4, 0.0)) / 2.8
	var across: float = (h.call(0.0, 1.0) - h.call(0.0, -1.0)) / 2.0
	var x := (b * Vector3(1, along, 0)).normalized()
	var z := (b * Vector3(0, across, 1)).normalized()
	var y := z.cross(x).normalized()
	return Transform3D(Basis(y.cross(z).normalized(), y, z).orthonormalized(), Vector3(at.x, (h.call(0.0, 0.0) + h.call(1.0, 0.9) + h.call(-1.0, 0.9) + h.call(1.0, -0.9) + h.call(-1.0, -0.9)) / 5.0, at.y))


func wind_of() -> float:
	var sky = world.light
	return float(sky.wind) if sky and "wind" in sky else 0.35


## The kite leans on the wind, swings, dives a little, comes back.
func fly(delta: float) -> void:
	drift += delta
	var w := wind_of()
	var hand: Vector3 = host.global_transform * mark("bobine").at
	var a := 0.7 + 0.42 * sin(drift * 0.23) + 0.16 * sin(drift * 0.61 + 1.0)       # bearing downwind
	var out := lerpf(7.0, 13.0, w) + 1.6 * sin(drift * 0.37)
	var up := REEL + 1.4 * sin(drift * 0.29 + 2.0) - 3.0 * w
	var at := hand + Vector3(sin(a) * out, up, cos(a) * out)
	var back := (hand - at).normalized()
	var face := (back + Vector3(-sin(a), 0, -cos(a)) * 0.35).normalized()
	var roll := 0.22 * sin(drift * 0.61 + 0.4) + 0.10 * sin(drift * 1.7)
	var x := Vector3.UP.cross(face).normalized()
	var y := face.cross(x)
	var eye: Camera3D = world.get_viewport().get_camera_3d() if world.is_inside_tree() else null
	var grow := 1.25
	if eye:                            # seen from one hill to the next
		grow += 1.5 * smoothstep(70.0, 420.0, eye.global_position.distance_to(at))
	kite.global_transform = Transform3D(Basis(x, y, face) * Basis(Vector3.BACK, roll) * Basis.from_scale(Vector3.ONE * grow), at)
	var tie := kite.global_transform * Vector3(0, 0.0, 0.42)
	var last := hand
	for i in LINKS:
		var u := (i + 1.0) / LINKS
		var p := hand.lerp(tie, u) - Vector3(0, 1.7 * 4.0 * u * (1.0 - u) * (1.0 - 0.6 * w), 0)
		var way := p - last
		var b := Basis(Quaternion(Vector3.UP, way.normalized())) * Basis.from_scale(Vector3(1, way.length(), 1))
		string.set_instance_transform(i, Transform3D(b, (p + last) * 0.5))
		last = p
	string_node.global_transform = Transform3D()
	string_node.custom_aabb = AABB(hand, Vector3.ZERO).expand(at).grow(2.0)
	for i in beads.size():
		var u := [1.0, 0.78, 0.55, 0.32][i] as float
		var p := hand.lerp(tie, u) - Vector3(0, 1.7 * 4.0 * u * (1.0 - u) * (1.0 - 0.6 * w), 0)
		beads[i].global_position = p - Vector3(0, 0.15, 0)
		if i == 0 and kindle:          # in front of the face, a little lower
			kindle.global_position = p + face * 1.3 - Vector3(0, 0.5, 0)


func move(delta: float, t: float) -> void:
	if not done:
		return
	fly(delta)
	var shiver := 1.0 + 0.08 * sin(t * 9.1) + 0.06 * sin(t * 14.7 + 1.0)
	lantern.light_energy = 2.6 * lit * (1.0 + 0.03 * sin(t * 3.1))
	lantern.visible = lit > 0.01
	kindle.light_energy = 1.7 * lit
	kindle.visible = lit > 0.01
	for h in halos:
		h.set_shader_parameter("power", lit)
	coals.light_energy = shiver * lerpf(0.35, 1.5, lit)


func update(camera: Camera3D, delta: float) -> void:
	super(camera, delta)
	if not done:
		return
	var eye := camera.global_position
	crowd.update(eye, delta, night)
	var d := eye.distance_to(frame.origin)
	if d < 46.0 and not playing:
		playing = true
		voice("ritournelle", frame * Vector3(0, 1.4, 0), -7.0, 5.0, true)
	elif d > 64.0 and playing:
		playing = false
		voices.ritournelle.stop()


func hide_all(on: bool) -> void:
	host.visible = not on
	if crowd:
		crowd.host.visible = not on
	if on and playing:
		playing = false
		voices.ritournelle.stop()
