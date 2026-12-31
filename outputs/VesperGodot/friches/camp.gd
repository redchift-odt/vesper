extends RefCounted
## The hunters' camp on the southern plateau. Timber, canvas and signs are modelled by
## outputs/Blender/friches/camp_models.py, everyday objects are scans (props.gd). The hunter
## arrives behind the fire, facing the gate and the city beyond it: nothing tall stands in
## between. Fills world.camp_points; update() animates fire, forge and lanterns.

const LAYERS := 8
const HANDS := ["Bracer", "Grip"]     # first-person arms carried by the weapon models

var world
var terrain
var props
var rng := RandomNumberGenerator.new()
var center := Vector3.ZERO
var root: Node3D
var skins := {}
var fire_light: OmniLight3D
var forge_light: OmniLight3D
var lantern_lights: Array[OmniLight3D] = []
var flicker := FastNoiseLite.new()
var clock := 0.0
var rack_queue: Array = []       # [model id, Transform3D] loaded one per frame after build


func setup(owner) -> void:
	world = owner
	terrain = owner.terrain
	props = world.ruins.props
	rng.seed = 808
	flicker.frequency = 2.0
	var c: Vector2 = terrain.CAMP
	center = Vector3(c.x, terrain.height(c.x, c.y), c.y)
	root = Node3D.new()
	root.name = "Camp"
	world.add_child(root)
	var fabrics: Texture2DArray = world.ruins.scan_array("a", "webp", "camp", LAYERS)
	var weaves: Texture2DArray = world.ruins.scan_array("n", "jpg", "camp", LAYERS)
	var weather: Texture2D = world.ruins.masonry.get_shader_parameter("weather")
	for key in ["timber", "cloth"]:
		var m: ShaderMaterial = world.shader(key)
		m.set_shader_parameter("fabrics", fabrics)
		m.set_shader_parameter("weaves", weaves)
		m.set_shader_parameter("weather", weather)
		skins[key] = m
	skins.wood = skins.timber
	skins.wall = world.ruins.masonry


func at(x: float, z: float, y := 0.0) -> Vector3:
	var p := center + Vector3(x, 0, z)
	return Vector3(p.x, terrain.height(p.x, p.z) + y, p.z)


func frame(x: float, z: float, degrees := 0.0, y := 0.0) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, deg_to_rad(degrees)), at(x, z, y))


## A camp model with its collisions; returns the frame so that things can be set on it.
func piece(name: String, f: Transform3D, solid := true) -> Transform3D:
	var mesh: ArrayMesh = world.ruins.model(name)
	var node := MeshInstance3D.new()
	node.name = name
	node.mesh = mesh
	for s in mesh.get_surface_count():
		node.set_surface_override_material(s, skins[mesh.surface_get_name(s)])
	node.transform = f
	root.add_child(node)
	if solid:
		world.ruins.collide(name, f)
	return f


## A scanned object standing at local (x, y, z) of a frame.
func thing(name: String, f: Transform3D, p := Vector3.ZERO, degrees := 0.0, solid := 0.0) -> Transform3D:
	var t := f * Transform3D(Basis(Vector3.UP, deg_to_rad(degrees)), p)
	props.put(root, name, t, solid)
	return t


func build(quality: int) -> void:
	hearth(quality)
	shelter(quality)
	smithy(quality)
	armoury()
	outlook()
	stores()
	lantern_lines(quality)
	world.camp_points = {
		"spawn": at(0.6, 9.8),
		"spawn_yaw": 0.0,
		"board": at(-4.2, -4.5),
		"forge": at(6.5, 0.5),
		"chest": at(-4.8, 4.4),
		"tent": at(-4.9, 6.9),
		"rack": at(-7.9, -2.0),
		"fire": at(2.3, 2.3),
	}


# ---------------------------------------------------------------- the fire

func hearth(quality: int) -> void:
	var f := frame(0.5, 1.4, 12.0)
	thing("foyer", f)
	var tripod := piece("trepied", f, false)
	thing("marmite", tripod, Vector3(0, 0.70, 0), 30.0)
	world.solid(f.origin + Vector3(0, 0.25, 0), f.basis, Vector3(1.6, 0.5, 1.6))
	ember_bed(f * Vector3(0, 0.16, 0), 0.42)
	flame(f * Vector3(0, 0.12, 0), 1.0, 1.25, 2.3)
	flame(f * Vector3(0.14, 0.10, -0.1), 0.7, 0.85, 2.0)
	fire_light = lamp(f.origin + Vector3(0, 0.75, 0), Color(1.0, 0.55, 0.25), 2.6, 9.0, quality >= 2)
	rising(f.origin, quality)
	# Seats: trunks with blankets, a stool, a low table with bowls, rugs on the grass.
	piece("rondin_b", frame(-1.9, 2.6, 62.0))
	piece("rondin_c", frame(-0.6, -1.0, -18.0))
	piece("rondin_a", frame(2.9, -0.5, -64.0))
	piece("tapis_b", frame(-3.3, 0.8, 24.0), false)
	piece("tapis_a", frame(0.9, 4.6, 82.0), false)
	var table := thing("tablette", frame(-2.6, -1.6, 20.0), Vector3.ZERO, 0.0, 0.9)
	thing("bol", table, Vector3(0.18, 0.53, 0.05), 40.0)
	thing("bol", table, Vector3(-0.08, 0.53, -0.09), 160.0)
	thing("lanterne", table, Vector3(-0.32, 0.53, 0.04), 20.0)
	thing("tabouret", frame(2.7, 3.4, -38.0), Vector3.ZERO, 0.0, 0.7)
	thing("seau", frame(1.9, -0.9, 0.0), Vector3.ZERO, 70.0)


func flame(p: Vector3, width: float, height: float, power: float) -> void:
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE
	quad.center_offset = Vector3(0, 0.5, 0)
	var m: ShaderMaterial = world.shader("fire")
	m.set_shader_parameter("weather", world.ruins.masonry.get_shader_parameter("weather"))
	m.set_shader_parameter("power", power)
	m.set_shader_parameter("speed", rng.randf_range(0.85, 1.2))
	var node := MeshInstance3D.new()
	node.mesh = quad
	node.material_override = m
	node.transform = Transform3D(Basis.from_scale(Vector3(width, height, 1.0)), p)
	node.extra_cull_margin = 1.0
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	root.add_child(node)


func ember_bed(p: Vector3, radius: float) -> void:
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.05, 0.03, 0.025)
	m.roughness = 1.0
	m.emission_enabled = true
	m.emission = Color(1.0, 0.30, 0.06)
	m.emission_energy_multiplier = 2.4
	for kind in [1, 4]:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = world.ruins.model("gravat%d" % kind)
		mm.instance_count = 13
		for i in 13:
			var a := rng.randf() * TAU
			var r := radius * sqrt(rng.randf())
			var b := Basis.from_euler(Vector3(rng.randf(), rng.randf() * TAU, rng.randf())).scaled(Vector3.ONE * rng.randf_range(0.18, 0.32))
			mm.set_instance_transform(i, Transform3D(b, p + Vector3(cos(a) * r, 0.04 * (1.0 - r / radius), sin(a) * r)))
		var node := MultiMeshInstance3D.new()
		node.multimesh = mm
		node.material_override = m
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(node)


func lamp(p: Vector3, color: Color, energy: float, reach: float, shadow := false) -> OmniLight3D:
	var light := OmniLight3D.new()
	light.light_color = color
	light.light_energy = energy
	light.omni_range = reach
	light.omni_attenuation = 1.5
	light.shadow_enabled = shadow
	light.position = p
	root.add_child(light)
	return light


## Embers and smoke above the fire.
func rising(p: Vector3, quality: int) -> void:
	var embers := particles("Embers", p + Vector3(0, 0.3, 0), 28 if quality > 0 else 12, 2.6)
	var em: ParticleProcessMaterial = embers.process_material
	em.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	em.emission_sphere_radius = 0.3
	em.direction = Vector3.UP
	em.spread = 25.0
	em.initial_velocity_min = 1.0
	em.initial_velocity_max = 2.2
	em.gravity = Vector3(0, 0.2, 0)
	em.turbulence_enabled = true
	em.turbulence_noise_strength = 1.5
	em.turbulence_noise_scale = 2.0
	em.scale_min = 0.5
	em.scale_max = 1.0
	em.color_ramp = ramp([Color(1.0, 0.8, 0.4, 1.0), Color(1.0, 0.45, 0.1, 1.0), Color(0.6, 0.1, 0.0, 0.0)])
	embers.draw_pass_1 = sprite(0.035, Color(1, 1, 1), true, 3.0)
	var smoke := particles("Smoke", p + Vector3(0, 1.1, 0), 18 if quality > 0 else 8, 7.0)
	var sm: ParticleProcessMaterial = smoke.process_material
	sm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	sm.emission_sphere_radius = 0.2
	sm.direction = Vector3.UP
	sm.spread = 8.0
	sm.initial_velocity_min = 0.5
	sm.initial_velocity_max = 0.8
	sm.gravity = Vector3(0.12, 0.05, -0.05)
	sm.scale_min = 0.7
	sm.scale_max = 1.2
	sm.scale_curve = curve([Vector2(0, 0.35), Vector2(1, 2.4)])
	sm.color_ramp = ramp([Color(0.62, 0.62, 0.62, 0.0), Color(0.66, 0.66, 0.66, 0.13), Color(0.75, 0.75, 0.75, 0.0)])
	smoke.draw_pass_1 = sprite(1.1, Color(1, 1, 1), false, 0.0)


func particles(name: String, p: Vector3, amount: int, life: float) -> GPUParticles3D:
	var g := GPUParticles3D.new()
	g.name = name
	g.amount = amount
	g.lifetime = life
	g.position = p
	g.preprocess = life
	g.visibility_aabb = AABB(Vector3(-3, -1, -3), Vector3(6, 12, 6))
	g.process_material = ParticleProcessMaterial.new()
	g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(g)
	return g


func curve(points: Array) -> CurveTexture:
	var c := Curve.new()
	for p in points:
		c.add_point(p)
	var t := CurveTexture.new()
	t.curve = c
	return t


func ramp(colors: Array) -> GradientTexture1D:
	var g := Gradient.new()
	g.offsets = PackedFloat32Array([0.0, 0.4, 1.0])
	g.colors = PackedColorArray(colors)
	var t := GradientTexture1D.new()
	t.gradient = g
	return t


func sprite(size: float, color: Color, additive: bool, emission: float) -> QuadMesh:
	var grad := Gradient.new()
	grad.offsets = PackedFloat32Array([0.0, 0.5, 1.0])
	grad.colors = PackedColorArray([Color(1, 1, 1, 1), Color(1, 1, 1, 0.45), Color(1, 1, 1, 0)])
	var tex := GradientTexture2D.new()
	tex.gradient = grad
	tex.fill = GradientTexture2D.FILL_RADIAL
	tex.fill_from = Vector2(0.5, 0.5)
	tex.fill_to = Vector2(1.0, 0.5)
	tex.width = 64
	tex.height = 64
	var m := StandardMaterial3D.new()
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD if additive else BaseMaterial3D.BLEND_MODE_MIX
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED if additive else BaseMaterial3D.SHADING_MODE_PER_VERTEX
	m.vertex_color_use_as_albedo = true
	m.albedo_texture = tex
	m.albedo_color = color
	m.disable_receive_shadows = true
	if emission > 0.0:
		m.albedo_color = Color(color.r * emission, color.g * emission, color.b * emission)
	var q := QuadMesh.new()
	q.size = Vector2(size, size)
	q.material = m
	return q


# ---------------------------------------------------------------- shelters

## The big tent and what a hunter keeps in it.
func shelter(quality: int) -> void:
	var t := piece("tente", frame(-9.2, 7.6, 100.0))
	thing("lit_camp", t, Vector3(-1.35, 0.02, -0.9), 90.0, 0.9)
	thing("caisse_a", t, Vector3(1.45, 0.02, -1.7), 82.0, 1.0)
	thing("lanterne", t, Vector3(1.45, 0.37, -1.75), 10.0)
	thing("panier", t, Vector3(1.5, 0.02, -0.7), 30.0)
	thing("valise", t, Vector3(-0.4, 0.02, -2.2), 8.0)
	piece("couchage", t * Transform3D(Basis(Vector3.UP, 1.4), Vector3(1.35, 0.02, 0.3)), false)
	thing("lanterne_bois", t, Vector3(0, 1.98, 0.5), 25.0)
	lantern_lights.append(lamp(t * Vector3(0, 1.75, 0.5), Color(1.0, 0.70, 0.40), 1.1, 5.0))
	# Drying line, on the sunny side of the clearing.
	piece("linge", frame(12.4, -4.6, 62.0))
	# The chest, open, a blanket thrown over the crate next to it.
	var c := thing("coffre", frame(-6.0, 3.3, 128.0), Vector3.ZERO, 0.0, 1.0)
	props.put(root, "coffre_couvercle", c * Transform3D(Basis(Vector3.RIGHT, deg_to_rad(-104.0)), Vector3(0, 0.0, 0)), 0.0)
	var crate := thing("caisse_b", frame(-7.4, 2.2, 32.0), Vector3.ZERO, 90.0, 1.0)
	piece("plaid_a", crate * Transform3D(Basis(Vector3.UP, PI * 0.5), Vector3.ZERO), false)
	thing("tonneau", frame(-8.6, 3.0), Vector3.ZERO, 15.0, 0.8)
	thing("crane", frame(-8.6, 3.0), Vector3(0, 0.88, 0), 150.0)


## The forge under its tarpaulin, the anvil within reach of the hearth, the bench along the side.
func smithy(quality: int) -> void:
	var f := piece("auvent", frame(8.4, 0.8, -90.0))
	var h := piece("forge", f * Transform3D(Basis(), Vector3(0.7, 0, -1.45)))
	ember_bed(h * Vector3(0, 0.86, 0), 0.34)
	flame(h * Vector3(0, 0.84, 0), 0.6, 0.5, 1.7)
	forge_light = lamp(h * Vector3(0, 1.25, 0.25), Color(1.0, 0.45, 0.17), 2.0, 5.5)
	piece("enclume", f * Transform3D(Basis(Vector3.UP, 0.25), Vector3(0.35, 0, 0.35)))
	thing("marteau", f, Vector3(0.46, 0.862, 0.36), 0.0)
	var bench := f * Transform3D(Basis(), Vector3(-1.55, 0, -1.35))
	props.put(root, "etabli", bench.scaled_local(Vector3(1.0, 1.45, 1.15)), 1.0)
	thing("etau", bench, Vector3(-0.6, 0.80, 0.05), 0.0)
	thing("lanterne", bench, Vector3(0.65, 0.80, -0.12), 0.0)
	thing("bol", bench, Vector3(0.22, 0.80, -0.1), 0.0)
	thing("marteau", bench, Vector3(0.10, 0.82, 0.16), 65.0)
	thing("bidon", bench, Vector3(-0.05, 0.02, 0.1), 12.0)
	thing("tonneau_b", f, Vector3(1.95, 0, 0.2), 40.0, 0.8)
	thing("masse", f, Vector3(1.55, 0.02, 0.45), 20.0)
	thing("seau", f, Vector3(-0.45, 0, 0.9), 130.0)
	thing("poele", f, Vector3(2.15, 0, -1.3), 0.0, 0.8)
	thing("etagere", f, Vector3(-2.35, 0, 0.35), 90.0, 0.8)
	thing("lanterne_bois", f, Vector3(-1.5, 1.85, 0.9), 0.0)
	lantern_lights.append(lamp(f * Vector3(-1.5, 1.8, 0.9), Color(1.0, 0.70, 0.40), 0.8, 4.0))
	var sparks := particles("ForgeSparks", h * Vector3(0, 0.95, 0), 16 if quality > 0 else 6, 1.6)
	var sm: ParticleProcessMaterial = sparks.process_material
	sm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	sm.emission_sphere_radius = 0.2
	sm.direction = Vector3.UP
	sm.spread = 30.0
	sm.initial_velocity_min = 0.6
	sm.initial_velocity_max = 1.6
	sm.gravity = Vector3(0, 0.3, 0)
	sm.turbulence_enabled = true
	sm.color_ramp = ramp([Color(1.0, 0.75, 0.3, 1.0), Color(1.0, 0.4, 0.1, 1.0), Color(0.5, 0.1, 0.0, 0.0)])
	sparks.draw_pass_1 = sprite(0.03, Color(1, 1, 1), true, 5.0)


## Hunt board, and the arms of the eleven hunters on a rack no higher than the hip.
func armoury() -> void:
	piece("tableau", frame(-5.0, -6.3, 24.0))
	var r := piece("ratelier", frame(-9.6, -2.6, 74.0))
	var slots: Array = world.ruins.model("ratelier").get_meta("slots")
	for i in slots.size():
		rack_queue.append(["Field%d" % i, r * Transform3D(Basis(), slots[i])])
	thing("caisse_a", frame(-8.6, -5.8, 20.0), Vector3.ZERO, 0.0, 1.0)
	piece("plaid_b", frame(-8.6, -5.8, 20.0), false)


## Weapons keep only their own meshes and stand on the butt, muzzle up, leaning on the rail.
func load_rack_weapon() -> void:
	var job: Array = rack_queue.pop_front()
	var path := "res://models/%s.glb" % job[0]
	if not FileAccess.file_exists(path):
		return
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file(path, state) != OK:
		return
	var scene: Node3D = doc.generate_scene(state)
	if scene == null:
		return
	for m in scene.find_children("*", "MeshInstance3D", true, false):
		if m.name in HANDS:
			m.get_parent().remove_child(m)
			m.free()
	var bounds := AABB()
	var first := true
	for m in scene.find_children("*", "MeshInstance3D", true, false):
		var a: AABB = _relative(scene, m) * m.get_aabb()
		bounds = a if first else bounds.merge(a)
		first = false
	if first:
		scene.queue_free()
		return
	var length := maxf(bounds.size.z, maxf(bounds.size.x, bounds.size.y))
	var s := clampf(1.02 / maxf(length, 0.001), 0.2, 3.0)
	# The barrel (-z) goes up, the side of the weapon faces the hunter, the top leans on the rail.
	var b := Basis(Vector3.RIGHT, deg_to_rad(-11.0)) * Basis(Vector3.UP, PI * 0.5) * Basis(Vector3.RIGHT, PI * 0.5)
	var holder := Node3D.new()
	holder.name = job[0]
	root.add_child(holder)
	holder.transform = job[1]
	holder.add_child(scene)
	scene.transform = Transform3D(b.scaled(Vector3.ONE * s), Vector3.ZERO)
	var c := bounds.get_center()
	scene.position = -(scene.transform.basis * Vector3(c.x, c.y, bounds.end.z))


func _relative(root: Node3D, node: Node3D) -> Transform3D:
	var t := node.transform
	var n := node.get_parent()
	while n != null and n != root:
		if n is Node3D:
			t = (n as Node3D).transform * t
		n = n.get_parent()
	return t


# ---------------------------------------------------------------- around the clearing

## Lookout over the city, and the gate that frames it.
func outlook() -> void:
	piece("porte", frame(0.4, -13.2))
	var v := piece("vigie", frame(8.6, -9.4, -14.0))
	var mesh: ArrayMesh = world.ruins.model("vigie")
	var ladder: Vector3 = mesh.get_meta("ladder")
	var deck: Vector3 = mesh.get_meta("deck")
	world.ruins.climb_walls.append({"center": v * ladder, "normal": v.basis.z, "side": v.basis.x, "half_w": 0.5, "half_h": deck.y * 0.5 + 0.6})
	world.vistas.append({"at": v * deck, "name": "Belvédère du Campement"})
	world.anchors.append(v * (deck + Vector3(0, 2.4, 0)))
	thing("caisse_b", v, Vector3(0.75, deck.y, -0.7), 0.0, 1.0)
	thing("lanterne", v, Vector3(0.75, deck.y + 0.46, -0.4), 0.0)


func stores() -> void:
	piece("buches", frame(4.2, -6.4, -22.0))
	var block := thing("souche", frame(2.6, -5.0), Vector3.ZERO, 40.0, 0.6)
	props.put(root, "hache", block * Transform3D(Basis(Vector3.BACK, 0.55) * Basis(Vector3.RIGHT, PI), Vector3(-0.10, 0.88, 0.0)), 0.0)
	# Supplies under the lookout and behind the forge.
	var u := frame(8.6, -9.4, -14.0)
	thing("tonneau", u, Vector3(-0.6, 0, -0.5), 0.0, 0.8)
	thing("tonneau_b", u, Vector3(0.25, 0, -0.75), 60.0, 0.8)
	thing("caisse_b", u, Vector3(0.8, 0, 0.1), 8.0, 1.0)
	thing("caisse_a", u, Vector3(0.78, 0.46, 0.05), 80.0)
	thing("panier", u, Vector3(-0.5, 0, 0.35), 100.0)
	thing("echelle", frame(11.8, 3.6, 30.0), Vector3.ZERO, 0.0, 0.6)
	thing("caisse_b", frame(6.4, 5.4, 64.0), Vector3.ZERO, 0.0, 1.0)
	thing("bidon", frame(5.4, 5.9, 10.0))
	thing("panier", frame(-5.2, 9.6, 200.0))


## Ropes with wooden lanterns from the tent to the forge and the lookout.
func lantern_lines(quality: int) -> void:
	var stops := [at(-5.85, 7.02, 2.86), at(-2.9, -3.4, 3.15), at(5.95, -2.2, 2.5), at(7.5, -8.4, 4.4)]
	var post: Vector3 = stops[1]
	pole(post - Vector3(0, 3.25, 0), post + Vector3(0, 0.12, 0), 0.05)
	world.solid(post - Vector3(0, 1.6, 0), Basis(), Vector3(0.14, 3.2, 0.14))
	for i in stops.size() - 1:
		var a: Vector3 = stops[i]
		var b: Vector3 = stops[i + 1]
		var points := []
		for k in 13:
			var t := k / 12.0
			points.append(a.lerp(b, t) - Vector3(0, 1.6 * t * (1.0 - t), 0))
		for k in 12:
			pole(points[k], points[k + 1], 0.009)
		for k in ([4, 8] if i != 1 else [3, 6, 9]):
			var p: Vector3 = points[k]
			props.put(root, "lanterne_bois", Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * 0.8), p - Vector3(0, 0.42, 0)), 0.0)
			if quality > 0 or k == 6:
				lantern_lights.append(lamp(p - Vector3(0, 0.5, 0), Color(1.0, 0.72, 0.42), 0.55, 3.6))


## Thin cylinder between two points (ropes, one post), in the camp timber.
func pole(a: Vector3, b: Vector3, radius: float) -> void:
	var c := CylinderMesh.new()
	c.top_radius = radius
	c.bottom_radius = radius * 1.15
	c.height = a.distance_to(b)
	c.radial_segments = 7
	c.rings = 0
	c.cap_top = false
	c.cap_bottom = false
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.30, 0.25, 0.18) if radius > 0.02 else Color(0.36, 0.30, 0.20)
	m.roughness = 0.95
	c.material = m
	var node := MeshInstance3D.new()
	node.mesh = c
	var y := (b - a).normalized()
	var x := y.cross(Vector3(0.12, 0.31, 0.94)).normalized()
	node.transform = Transform3D(Basis(x, y, x.cross(y)), (a + b) * 0.5)
	root.add_child(node)


func update(delta: float) -> void:
	clock += delta
	if fire_light != null:
		var f := flicker.get_noise_1d(clock * 6.0) * 0.5 + flicker.get_noise_1d(clock * 17.0 + 40.0) * 0.25
		fire_light.light_energy = 2.6 + f * 1.4
	if forge_light != null:
		forge_light.light_energy = 2.0 + flicker.get_noise_1d(clock * 3.0 + 90.0) * 0.7
	for i in lantern_lights.size():
		var light := lantern_lights[i]
		if not light.has_meta("rest"):
			light.set_meta("rest", light.light_energy)
		light.light_energy = float(light.get_meta("rest")) * (1.0 + flicker.get_noise_1d(clock * 2.0 + i * 13.0) * 0.18)
	if not rack_queue.is_empty():
		load_rack_weapon()
