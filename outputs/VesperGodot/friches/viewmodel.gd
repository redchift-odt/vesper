extends Node3D
## First-person weapon, hands and sleeves (models/arms, made by outputs/Blender/friches/arms_*.py).
##
## Everything lives under `lens`, a node scaled so that the weapon keeps its own field of
## view (LENS) whatever the camera does, and small enough to fit inside the body capsule:
## it can never cross a wall and it is lit and shadowed by the real scene. Poses are written
## in real metres in front of the eye. The movements are the tracks of arms_moves.gd; the
## hands follow the holds baked with each weapon, and leave them for the free gestures
## (techniques, grapple, potion, climbing, gliding, swimming, carving).

const Pix := preload("res://friches/pix.gd")
const Store := preload("res://friches/arms_store.gd")
const Hand := preload("res://friches/arms_hand.gd")
const Moves := preload("res://friches/arms_moves.gd")
const GUN_SHADER := preload("res://friches/player_gun.gdshader")
const FLASH_SHADER := preload("res://friches/fx_flash.gdshader")
const SIZE := 0.3                # metres of the lens -> world metres
const LENS := 41.0               # vertical field of view of the weapon
const TEX := "res://friches/tex/arms/"
const PALM := Vector3(0.004, -0.030, -0.098)   # what a closed fist holds, in the space of the hand

static var images := {}
static var arrow_skins: Array = []

var lens := Node3D.new()
var arm := {}                    # Store.arm(): parts, pieces, marks, holds
var gun: Node3D
var move: Dictionary = Moves.ARMS.breakwater
var left: Hand
var right: Hand
var spare: Hand                  # the hand that leaves the weapon first: the other one holds it alone
var tier := 0
var vial: Node3D
var bomb: Node3D
var knife: Node3D
var bar: Node3D
var hook_gun: Node3D
var skins: Array = []            # GeometryInstance3D carrying the aura uniforms
var model_id := ""
var mode := ""
var rear := Vector3.ZERO         # sights
var front := Vector3.FORWARD
var muzzle_at := Vector3.FORWARD
var port_at := Transform3D()

var muzzle_light := OmniLight3D.new()
var flash: MeshInstance3D
var flash_mat := ShaderMaterial.new()
var flash_left := 0.0
var flash_color := Color(1, 0.75, 0.4)

# Per-frame pose inputs written by the player.
var ads := 0.0
var scoped := false
var reload_cycle := -1.0
var shot_cycle := 1.0            # 0 right after a shot -> 1 when the action is ready again
var action := "none"             # none, auto, pump, bolt
var melee := 0.0                 # 1 at the start of a bash, decays to 0
var guard := 0.0
var lower := 0.0
var sprint := 0.0
var walk_phase := 0.0
var bob := 0.0
var lateral := 0.0
var vertical := 0.0
var land := 0.0
var vault := 0.0
var crouch := 0.0
var slide := 0.0
var draw := 0.0
var loaded := true               # an arrow sits on the string
var cast := 0.0                  # 1 -> 0 while a technique is thrown
var cast_style := "push"         # push, raise, slam, throw
var look := Vector2.ZERO
var bob_enabled := true
var hands := ""                  # "", climb, glide, swim, carve, gather, rest, drink, vault
var hand_clock := 0.0            # progress or phase of the free-hand animation
var guest = null                 # what an addition (plus/) puts in the hands instead of the weapon, or null:
								 # frame(vm, delta), then hold(side) -> [Transform3D, angles, elbow] or [], space of the lens
var hook_target := Vector3.INF   # world point the left arm reaches for while grappling
var wall := 0.0                  # 1 when the muzzle is against a wall
var rounds := 1.0                # what is left in the magazine, 0..1
var aura := Color(0, 0, 0, 0)
var aura_style := 0.0

# The glider (outputs/Blender/friches/arms_barre.py): where the bar hangs, how far apart its two leathers are,
# and the left hand closed on one of them; the right one is its mirror.
const CHARM_RINGS := 9.0         # how fast the charm swings before it is heard, in lengths of its cord a second
const BAR_AT := Vector3(0.0, 0.172, -0.78)
const BAR_WIDE := 1.50
const BAR_GRIP := 0.235
const BAR_ELBOW := Vector3(0.58, -0.33, 0.36)      # from the bar
const BAR_HOLD := Transform3D(Vector3(0.96557, -0.20364, 0.16187), Vector3(0.00648, 0.64087, 0.76762), Vector3(-0.26005, -0.74015, 0.62012), Vector3(-0.02140, -0.03053, 0.07402))
const BAR_FINGERS := [0.630, 0.530, 0.358, 0.000, 0.730, 0.630, 0.420, 0.000, 0.690, 0.590, 0.395, 0.000, 0.550, 0.450, 0.308, 0.000, -0.231, -0.874, -0.781, 0.950, -0.189]

# Springs: position (x, y, z) and rotation (pitch, yaw, roll).
var kick_p := Vector3.ZERO
var kick_pv := Vector3.ZERO
var kick_r := Vector3.ZERO
var kick_rv := Vector3.ZERO
var kick_weight := 1.0
var sway := Vector2.ZERO
var drift := Vector2.ZERO
var lower_now := 0.0
var free_l := 0.0
var free_r := 0.0
var raise := 0.0
var bob_now := 0.0
var sprint_now := 0.0
var wall_now := 0.0
var clock := 0.0
var frame := 0.016
var shown_aura := Color(0, 0, 0, 0)
var pull := 0.0                  # finger on the trigger
var inspect_t := -1.0            # looking the weapon over, 0..1
var inspect_w := 0.0
## The small sounds of the hands: a function (name, dB) given by the hunter. None in a portrait or a test.
var voice := Callable()
var cues: Dictionary = {}          # Moves.SOUNDS of this arm
var heard := {}                    # act -> moment up to which it has been heard, 0..1
var bent_before := 0.0             # the bow, on the last frame
var charm_hang := Vector3.DOWN
var charm_rang := 0.0
var wound := 0.0                 # shots fired: wheels and spools turn with them
var wound_now := 0.0
var rounds_now := 1.0
# Bow: string, arrow, and the shiver after the shot.
var strings: Array = []
var arrow: Node3D
var twang := 0.0
# Flare cannon: the ember wakes when the bellows blow.
var ember := 0.0
var blown_at := -1.0
# Charm hanging under the weapon: a small pendulum in world space.
var charm: Node3D
var charm_bob := Vector3.INF
var charm_v := Vector3.ZERO
var charm_length := 0.035


func _ready() -> void:
	add_child(lens)
	muzzle_light.omni_range = 1.5
	muzzle_light.light_cull_mask = 2      # the weapon only: fx.muzzle lights the scene
	muzzle_light.omni_attenuation = 1.4
	muzzle_light.light_energy = 0.0
	muzzle_light.light_specular = 0.3
	muzzle_light.shadow_enabled = false
	muzzle_light.light_volumetric_fog_energy = 0.4
	add_child(muzzle_light)
	flash = MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = Vector2(0.42, 0.42)
	flash.mesh = q
	flash_mat.shader = FLASH_SHADER
	flash.material_override = flash_mat
	flash.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	flash.layers = 2
	flash.visible = false
	lens.add_child(flash)
	left = Hand.new(false)
	right = Hand.new(true)
	lens.add_child(left)
	lens.add_child(right)
	build_props()


# ---------------------------------------------------------------- resources

static func tex(name: String) -> ImageTexture:
	if not images.has(name):
		images[name] = Pix.texture(TEX + name + ".jpg")
	return images[name]


static func skin(kind: int, color: Color, metal: float, rough: float, maps := ["wear", "metal_n"], scale := 1.0, lamp := Color.BLACK) -> ShaderMaterial:
	var b := ShaderMaterial.new()
	b.shader = GUN_SHADER
	b.set_shader_parameter("pigment", color)
	b.set_shader_parameter("metal", metal)
	b.set_shader_parameter("rough", rough)
	b.set_shader_parameter("kind", kind)
	b.set_shader_parameter("grain_scale", scale)
	b.set_shader_parameter("grain", tex(maps[0]))
	b.set_shader_parameter("relief", tex(maps[1]))
	b.set_shader_parameter("wear", tex("wear"))
	b.set_shader_parameter("lamp", lamp)
	return b


static func part(mesh: Mesh, material: Material, at := Vector3.ZERO, turn := Vector3.ZERO) -> MeshInstance3D:
	var n := MeshInstance3D.new()
	n.mesh = mesh
	n.material_override = material
	n.position = at
	n.rotation = turn
	return n


static func rod(radius: float, length: float, tip := -1.0, sides := 10) -> CylinderMesh:
	var c := CylinderMesh.new()
	c.bottom_radius = radius
	c.top_radius = radius if tip < 0.0 else tip
	c.height = length
	c.radial_segments = sides
	c.rings = 1
	return c


func build_props() -> void:
	var kit := Store.arm("tools")
	if not kit.is_empty():
		Store.dress(kit, 0)
	vial = tool(kit, "Flask")
	bomb = tool(kit, "Bomb")
	knife = tool(kit, "Knife")
	bar = tool(kit, "Bar")
	hook_gun = tool(kit, "Launcher")
	if not kit.is_empty():
		kit.root.free()
	lens.add_child(bar)
	for n in [vial, bomb, hook_gun]:
		left.side.add_child(n)
	right.side.add_child(knife)
	spare = left
	# Bottle, bomb and knife sit across the closed fist, the neck and the blade on the thumb side.
	vial.transform = pose(PALM + Vector3(0.020, -0.006, 0.0), Vector3(0, 0, -PI * 0.5))
	bomb.transform = pose(PALM + Vector3(0.0, -0.022, -0.012), Vector3(-0.6, 0, -0.5))
	knife.transform = pose(PALM, Vector3(0.0, 0.0, -PI * 0.5))
	hook_gun.transform = pose(Vector3(0.0, 0.044, 0.060), Vector3(0.06, 0.0, 0.0))
	for n in [vial, bomb, knife, bar, hook_gun]:
		n.visible = false
		register(n)


## One small tool taken out of its box (models/arms/tools.scn).
func tool(kit: Dictionary, key: String) -> Node3D:
	if kit.is_empty() or not kit.parts.has(key):
		return Node3D.new()
	var n: Node3D = kit.parts[key]
	n.get_parent().remove_child(n)
	n.owner = null
	n.position = Vector3.ZERO
	return n


func register(root: Node) -> void:
	for piece in root.find_children("*", "GeometryInstance3D", true, false):
		piece.layers = 2
		piece.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if piece is MeshInstance3D and piece.mesh is ArrayMesh:
			skins.append(piece)


# ---------------------------------------------------------------- weapon

func set_model(id: String, weapon: Dictionary, tint: Color) -> void:
	skins.clear()
	if gun and is_instance_valid(gun):
		gun.queue_free()
	model_id = id
	mode = String(weapon.get("mode", ""))
	var name: String = Store.ARMS.get(id, "breakwater")
	if not Store.has_arm(name):
		name = "breakwater"
	move = Moves.ARMS.get(name, Moves.ARMS.breakwater)
	cues = Moves.SOUNDS.get(name, {})
	heard.clear()
	Store.warm(name)
	Store.forget_others(name)
	arm = Store.arm(name)
	gun = arm.root
	lens.add_child(gun)
	register(gun)
	set_tier(tier)
	var cls: String = Store.HANDS[name]
	for hand: Hand in [left, right]:
		hand.wear(cls)
		register(hand)
	var free: Hand = right if move.get("spare", "left") == "right" else left
	if free != spare:
		for n: Node3D in [vial, bomb, hook_gun]:
			n.reparent(free.side, false)
		spare = free
	strings.clear()
	arrow = null
	if name == "thorn":
		string_bow()
	rear = arm.marks.rear.origin
	front = arm.marks.front.origin
	muzzle_at = arm.marks.muzzle.origin
	port_at = arm.marks.port
	charm = arm.parts.get("Charm")
	charm_bob = Vector3.INF
	kick_weight = weapon.get("recoil", 1.0)
	match mode:
		"pellets":
			action = "pump"
		"semi":
			action = "bolt" if weapon.get("interval", 0.2) > 0.6 else "auto"
		"auto":
			action = "auto"
		_:
			action = "none"
	flash_color = weapon.get("tracer", tint)
	flash_mat.set_shader_parameter("form", {"swift": 1, "watch": 2, "flare": 3, "glacier": 4}.get(name, 0))
	muzzle_light.light_color = flash_color.lerp(Color(1, 0.8, 0.55), 0.55)
	kick_p = Vector3.ZERO
	kick_pv = Vector3.ZERO
	kick_r = Vector3.ZERO
	kick_rv = Vector3.ZERO
	raise = 1.0
	inspect_t = -1.0
	inspect_w = 0.0
	shown_aura = Color(1, 1, 1, 0.123)


## State of the weapon: 0 de récup, 1 renforcée, 2 trophée.
func set_tier(n: int) -> void:
	tier = clampi(n, 0, 2)
	if not arm.is_empty():
		Store.dress(arm, tier)


## Looks the weapon over; any action stops it.
func inspect() -> void:
	if inspect_t < 0.0 and calm():
		inspect_t = 0.0


func calm() -> bool:
	return ads < 0.05 and reload_cycle < 0.0 and shot_cycle >= 1.0 and melee <= 0.0 and guard < 0.05 and cast <= 0.0 \
		and lower < 0.05 and hands == "" and hook_target == Vector3.INF and sprint < 0.4 and draw < 0.02 and wall < 0.3


## An arrow, nock at the origin, head towards -Z.
static func arrow_node() -> Node3D:
	if Store.has_arm("arrow"):
		var made := Store.arm("arrow")
		Store.dress(made, 0)
		return made.root
	if arrow_skins.is_empty():
		var vane := StandardMaterial3D.new()
		vane.albedo_color = Color(0.42, 0.50, 0.24)
		vane.roughness = 0.9
		vane.cull_mode = BaseMaterial3D.CULL_DISABLED
		arrow_skins = [
			skin(4, Color(0.30, 0.2, 0.1), 0.0, 0.6, ["wood_c", "wood_n"], 1.5),
			skin(0, Color(0.35, 0.35, 0.33), 0.8, 0.35), vane]
	var shaft: Material = arrow_skins[0]
	var head: Material = arrow_skins[1]
	var feather: Material = arrow_skins[2]
	var root := Node3D.new()
	root.add_child(part(rod(0.0045, 0.52, -1.0, 7), shaft, Vector3(0, 0, -0.26), Vector3(PI * 0.5, 0, 0)))
	root.add_child(part(rod(0.011, 0.05, 0.0, 6), head, Vector3(0, 0, -0.545), Vector3(-PI * 0.5, 0, 0)))
	for i in 3:
		var fin := QuadMesh.new()
		fin.size = Vector2(0.026, 0.10)
		var n := part(fin, feather)
		n.transform = Transform3D(Basis(Vector3(0, 0, 1), i * TAU / 3.0 + PI * 0.5) * Basis(Vector3.RIGHT, PI * 0.5), Vector3.ZERO)
		n.position = Basis(Vector3(0, 0, 1), i * TAU / 3.0 + PI * 0.5) * Vector3(0.016, 0, 0) + Vector3(0, 0, -0.07)
		root.add_child(n)
	return root


func string_bow() -> void:
	var cord := skin(3, Color(0.50, 0.46, 0.36), 0.0, 0.8, ["cloth_c", "cloth_n"], 5.0)
	for s in 2:
		var line := part(rod(0.0012, 1.0, -1.0, 6), cord)
		gun.add_child(line)
		strings.append(line)
		line.layers = 2
		line.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	arrow = arrow_node()
	gun.add_child(arrow)
	register(arrow)


# ---------------------------------------------------------------- points for the effects

## Point of the view model as a world point: same place on screen, at its true distance.
func world_point(p: Vector3, limit := 1.0) -> Vector3:
	var eye := global_position
	return eye + (p - eye) / SIZE * limit


func muzzle_global() -> Vector3:
	if gun == null or not gun.is_inside_tree():
		return global_position - global_basis.z
	return world_point(gun.to_global(muzzle_at))


func port_global() -> Vector3:
	return world_point(gun.to_global(port_at.origin)) if gun else global_position


## Free fist: start of the grapple cable, source of the techniques.
func hand_global() -> Vector3:
	if not is_inside_tree() or spare == null:
		return global_position
	if hook_target != Vector3.INF:
		return world_point(spare.side.to_global(Vector3(0.0, 0.044, -0.03)))
	return world_point(spare.side.to_global(Vector3(0.0, -0.02, -0.12)))


func fire_kick(strength := 1.0) -> void:
	var w := strength * (1.0 - 0.45 * ads)
	var s := -1.0 if randf() < 0.5 else 1.0
	var q: Array = move.kick
	kick_pv += Vector3(s * q[0].x, q[0].y, q[0].z) * w
	kick_rv += Vector3(q[1].x, s * q[1].y * randf_range(0.5, 1.4), s * q[1].z * randf_range(0.6, 1.4)) * w
	pull = 1.0
	wound += 1.0
	twang = 1.0
	ember = 1.0
	if mode != "bow":
		flash_left = 0.045
		flash.visible = gun != null and not (scoped and ads > 0.8)
		flash_mat.set_shader_parameter("seed", randf() * 100.0)
		flash_mat.set_shader_parameter("tint", flash_color)
		flash.scale = Vector3.ONE * randf_range(0.85, 1.2) * (0.42 + 0.26 * kick_weight) * float(move.get("flash", 1.0))
		muzzle_light.light_energy = 0.10 + 0.07 * kick_weight


func punch(v: Vector3) -> void:
	kick_rv += v


# ---------------------------------------------------------------- animation

static func pulse(t: float, a: float, b: float, c: float, d: float) -> float:
	return smoothstep(a, b, t) - smoothstep(c, d, t)


static func pose(p: Vector3, r: Vector3) -> Transform3D:
	return Transform3D(Basis.from_euler(r), p)


func animate(delta: float) -> void:
	if gun == null:
		return
	clock += delta
	frame = delta
	if guest:
		lower = 1.0
	var cam := get_parent() as Camera3D
	if cam:
		var k := tan(deg_to_rad(cam.fov) * 0.5) / tan(deg_to_rad(LENS) * 0.5)
		lens.scale = Vector3(k, k, 1.0) * SIZE
	var zoom := smoothstep(0.0, 1.0, ads)
	lower_now = move_toward(lower_now, lower, delta * 4.5)
	raise = move_toward(raise, 0.0, delta * 2.2)
	bob_now = lerpf(bob_now, bob, 1.0 - exp(-delta * 9.0))
	sprint_now = lerpf(sprint_now, sprint, 1.0 - exp(-delta * 9.0))
	wall_now = lerpf(wall_now, wall, 1.0 - exp(-delta * 12.0))
	pull = move_toward(pull, 0.0, delta * 7.0)
	springs(delta)
	# Slow followers: the weapon lags behind the view and leans with the body.
	var rest := 1.0 - zoom * 0.92
	sway = sway.lerp(Vector2(clampf(look.x * 0.0011, -0.05, 0.05), clampf(look.y * 0.0011, -0.05, 0.05)), 1.0 - exp(-delta * 9.0))
	drift = drift.lerp(Vector2(clampf(-lateral * 0.0017, -0.020, 0.020), clampf(-vertical * 0.0030, -0.034, 0.030)), 1.0 - exp(-delta * 10.0))
	var b := bob_now * rest * (1.0 if bob_enabled else 0.3)
	var breath := sin(clock * 1.7) * 0.0016 * rest
	var idle := (Vector3(sin(clock * 0.83), sin(clock * 1.7 + 0.6) * 0.7, sin(clock * 0.61) * 1.4)) * 0.0042 * rest * (1.0 - bob_now * 0.7)

	# --- weapon pose
	var p: Vector3 = move.hip
	var r: Vector3 = move.turn * (PI / 180.0)
	p = p.lerp(Vector3(-rear.x, -rear.y, -float(move.eye) - rear.z), zoom)
	r = r.lerp(sight_turn(), zoom)
	p += Vector3(sin(walk_phase) * 0.0085, -absf(cos(walk_phase)) * 0.0100 + 0.0045, 0) * b
	r += Vector3(-absf(cos(walk_phase)) * 0.012, sin(walk_phase) * 0.012, sin(walk_phase) * 0.022) * b + idle
	p += Vector3(drift.x + sway.x * 0.20, drift.y + sway.y * 0.20 + breath, 0) * rest
	r += Vector3(sway.y * 0.9 + breath * 1.5, sway.x * 0.9, sway.x * 0.8 + drift.x * 3.2) * rest
	# Jump, fall and landing: the weapon floats, then sinks and comes back.
	p += Vector3(0, -land * 0.26, land * 0.05)
	r += Vector3(-land * 0.55 + drift.y * 2.4 * rest, 0, land * 0.25)
	p += (Vector3(-0.012, 0.010, 0.015) * crouch + Vector3(-0.04, 0.024, 0.02) * slide) * (1.0 - zoom)
	r += Vector3(0, 0, 0.09 * crouch + 0.24 * slide) * (1.0 - zoom)
	# Running: the weapon folds across the chest and swings with the stride.
	var run := smoothstep(0.0, 1.0, sprint_now) * (1.0 - zoom)
	p += (move.sprint[0] as Vector3 + Vector3(0.011 * sin(walk_phase), -0.013 * absf(cos(walk_phase)), 0)) * run
	r += (move.sprint[1] * (PI / 180.0) + Vector3(0.03 * cos(walk_phase * 2.0), 0.05 * sin(walk_phase), 0.06 * sin(walk_phase))) * run
	if move.has("pull"):
		var bend := smoothstep(0.0, 1.0, draw) * (1.0 - zoom)
		p += (move.pull[0] as Vector3) * bend
		r += (move.pull[1] as Vector3) * (PI / 180.0) * bend
	var near := wall_now * (1.0 - zoom)
	p += (move.wall[0] as Vector3) * near
	r += (move.wall[1] as Vector3) * (PI / 180.0) * near

	# --- tracks: shot, reload, draw, inspection
	var acts: Array = []
	if reload_cycle >= 0.0:
		acts.append([move.reload, clampf(reload_cycle, 0.0, 1.0), 1.0])
	elif shot_cycle < 1.0 and move.has("shot"):
		acts.append([move.shot, shot_cycle, 1.0])
	if raise > 0.0:
		acts.append([move.draw, 1.0 - raise, 1.0])
	look_over(delta)
	if inspect_w > 0.001:
		acts.append([move.inspect, maxf(inspect_t, 0.0), smoothstep(0.0, 1.0, inspect_w)])
	if voice.is_valid():
		speak()
	for a in acts:
		if a[0].has("gun"):
			var hush: float = a[2] * (1.0 - (0.45 * zoom if a[0] == move.get("shot") else 0.0))
			p += Moves.curve(a[0].gun, a[1], 1) * hush
			r += Moves.curve(a[0].gun, a[1], 2) * (PI / 180.0) * hush

	# --- blows, guard, techniques
	var strike := sin(clampf((1.0 - melee) * 1.9, 0.0, 1.0) * PI) if melee > 0.0 else 0.0
	var wind := pulse(1.0 - melee, 0.0, 0.10, 0.12, 0.26) if melee > 0.0 else 0.0
	p += Vector3(-0.095, 0.060, -0.150) * strike + Vector3(0.045, 0.0, 0.06) * wind
	r += Vector3(0.12, 1.20, 0.35) * strike + Vector3(0.1, -0.35, -0.15) * wind
	var g := smoothstep(0.0, 1.0, guard)
	p += Vector3(-0.150, 0.075, 0.02) * g
	r += Vector3(0.22, 1.05, 0.62) * g
	var thrown := sin(clampf(1.0 - cast, 0.0, 1.0) * PI) if cast > 0.0 else 0.0
	p += Vector3(0.026, -0.034, 0.024) * thrown
	r += Vector3(-0.08, -0.12, -0.16) * thrown
	var vault_k := sin(clampf(vault, 0.0, 1.0) * PI)
	p += Vector3(0.02, -0.08, 0.03) * vault_k
	r += Vector3(-0.25, 0.15, 0.35) * vault_k
	var down := smoothstep(0.0, 1.0, lower_now)
	p += Vector3(0.05, -0.36, 0.08) * down
	r += Vector3(-0.85, 0.35, 0.25) * down
	p += kick_p
	r += kick_r
	gun.transform = pose(p, r)
	var hidden := (scoped and ads > 0.86) or lower_now > 0.97
	gun.visible = not hidden

	move_parts(acts)
	pose_hands(delta, acts, hidden and scoped and ads > 0.86)
	swing_charm(delta)
	flash_and_aura(delta)


## Turn that puts the front sight exactly on the axis of the eye.
func sight_turn() -> Vector3:
	var d := front - rear
	return Vector3(-atan2(d.y, -d.z), atan2(d.x, -d.z), 0.0)


## Each piece is heard when it moves.
func speak() -> void:
	hear("reload", reload_cycle)
	hear("shot", shot_cycle if reload_cycle < 0.0 and shot_cycle < 1.0 else -1.0)
	hear("inspect", inspect_t)
	if mode == "bow" and draw > 0.08 and bent_before <= 0.08:
		voice.call("bow_creak", 0.0)
	bent_before = draw


## t: where the act is, below 0 when nothing happens.
func hear(act: String, t: float) -> void:
	if t < 0.0:
		heard.erase(act)
		return
	var was: float = heard.get(act, -1.0)
	if t < was:                    # it starts again
		was = -1.0
	heard[act] = t
	for cue: Array in cues.get(act, []):
		if was < cue[0] and t >= cue[0]:
			voice.call(cue[1], cue[2])


func look_over(delta: float) -> void:
	if inspect_t < 0.0:
		inspect_w = move_toward(inspect_w, 0.0, delta * 6.0)
		return
	if not calm():
		inspect_t = -1.0
		return
	inspect_w = move_toward(inspect_w, 1.0, delta * 8.0)
	inspect_t += delta / float(move.inspect.time)
	if inspect_t >= 1.0:
		inspect_t = -1.0
		inspect_w = 0.0


func springs(delta: float) -> void:
	# Damped springs, sub-stepped so that slow frames stay stable.
	var steps := clampi(ceili(delta * 240.0), 1, 24)
	var dt := delta / steps
	var kp: float = move.spring.x
	var kr: float = move.spring.y
	var dp := 2.0 * sqrt(kp) * float(move.damp)
	var dr := 2.0 * sqrt(kr) * float(move.damp) * 0.92
	for i in steps:
		kick_pv += (-kick_p * kp - kick_pv * dp) * dt
		kick_p += kick_pv * dt
		kick_rv += (-kick_r * kr - kick_rv * dr) * dt
		kick_r += kick_rv * dt
	kick_p = kick_p.clamp(Vector3(-0.04, -0.05, -0.05), Vector3(0.04, 0.06, 0.12))
	kick_r = kick_r.clamp(Vector3(-0.35, -0.3, -0.35), Vector3(0.38, 0.3, 0.35))


## What lives by itself: gears that tick, a balance that beats, a spool wound by the shots, a needle that counts.
func clockwork(key: String) -> Vector3:
	var out := Vector3.ZERO
	if move.has("turns") and move.turns.has(key):
		out += (move.turns[key] as Vector3) * wound_now
	if move.has("ticks") and move.ticks.has(key):
		var beat := clock * float(move.pace)
		out += (move.ticks[key] as Vector3) * (floorf(beat) + smoothstep(0.0, 0.28, fposmod(beat, 1.0)))
	if move.has("beats") and move.beats.has(key):
		out += (move.beats[key] as Vector3) * sin(clock * float(move.pace) * PI)
	if move.has("count") and move.count.has(key):
		out += (move.count[key] as Vector3) * (1.0 - rounds_now)
	return out


func move_parts(acts: Array) -> void:
	wound_now = lerpf(wound_now, wound, 1.0 - exp(-frame * 16.0))
	# A fresh magazine shows itself full before the rounds are counted.
	var fresh: bool = reload_cycle >= float(move.reload.get("swap", 2.0))
	rounds_now = lerpf(rounds_now, 1.0 if fresh else rounds, 1.0 - exp(-frame * (60.0 if fresh else 14.0)))
	for key: String in arm.parts:
		if key == "Charm" or key == "Body":
			continue
		var node: Node3D = arm.parts[key]
		var at: Vector3 = arm.rest[key]
		var turn := Vector3.ZERO
		for a in acts:
			var tracks: Dictionary = a[0].get("parts", {})
			if tracks.has(key):
				at += Moves.curve(tracks[key], a[1], 1) * a[2]
				turn += Moves.curve(tracks[key], a[1], 2) * a[2]
		if key == "Trigger":
			turn.x -= 13.0 * smoothstep(0.0, 1.0, pull)
		turn += clockwork(key)
		node.transform = pose(at, turn * (PI / 180.0))
		if move.has("squeeze") and key == move.squeeze.Pleats[0]:
			arm.parts.Pleats.scale.y = clampf(1.0 - turn.x / float(move.squeeze.Pleats[1]), 0.12, 2.4)
	living_matter(acts)
	if arrow:
		bend_bow(acts)
	for key: String in move.get("hidden", []):
		var seen := false
		for a in acts:
			var spans: Dictionary = a[0].get("show", {})
			seen = seen or (spans.has(key) and Moves.inside(spans[key], a[1]))
		if arm.parts.has(key):
			arm.parts[key].visible = seen


## The ember of the flare cannon and the frost of the glacier rifle.
func living_matter(acts: Array) -> void:
	match String(arm.name):
		"flare":
			for a in acts:
				if a[0].has("blow") and a[1] >= float(a[0].blow) and a[1] < float(a[0].blow) + 0.08:
					ember = 1.0
			ember = move_toward(ember, 0.0, frame * 0.85)
			Store.matter("flare", "embers").set_shader_parameter("glow", 1.15 + 2.4 * ember * ember)
		"glacier":
			Store.matter("glacier", "frostlight").set_shader_parameter("level", rounds_now)


## String, limbs and arrow. The right hand draws; after a shot it fetches the next arrow in the quiver.
func bend_bow(acts: Array) -> void:
	twang = move_toward(twang, 0.0, frame * 3.2)
	var flex := smoothstep(0.0, 1.0, draw)
	var nock: Node3D = arm.parts.Nock
	var reach: Vector2 = move.reach
	nock.position.z += flex * lerpf(reach.x, reach.y, smoothstep(0.0, 1.0, ads))
	nock.position.x += sin(clock * 160.0) * 0.0050 * twang * twang
	nock.position.z += cos(clock * 131.0) * 0.0060 * twang * twang
	var bent := flex - 0.05 * sin(clock * 131.0) * twang
	for s in 2:
		var side := -1.0 if s == 0 else 1.0
		var tip := Vector3(0, side * (0.3850 - 0.0337 * bent), 0.0800 + 0.1141 * bent)
		var end := nock.position + Vector3(0, side * 0.0110, 0)
		var d := end - tip
		var up := d.normalized()
		var x := up.cross(Vector3.RIGHT).normalized()
		strings[s].transform = Transform3D(Basis(x, d, x.cross(up)), (end + tip) * 0.5)
	for piece: Node in arm.parts.Body.get_children():
		(piece as GeometryInstance3D).set_instance_shader_parameter("flex", bent)
	var away := 0.0 if spare != right else maxf(free_l, 0.0)
	var on := pose(nock.position, Vector3.ZERO)
	var seen := loaded and away < 0.25
	for a in acts:
		if a[0] == move.get("shot"):
			# From the quiver to the string, in the hand.
			var k := smoothstep(0.42, 0.92, float(a[1]))
			seen = rounds > 0.0 and a[1] > 0.42 and away < 0.25
			var from := Transform3D(Basis(Vector3.RIGHT, PI * 0.5), Vector3(0.056, -0.255, 0.004))
			on = from.interpolate_with(on, k)
			on.origin += Vector3(0.05, 0.0, 0.07) * sin(k * PI)
		elif a[0] == move.reload:
			seen = seen and a[1] < 0.02
		elif a[0] == move.inspect:
			seen = seen and a[1] > 0.97
	arrow.visible = seen
	arrow.transform = on


# ---------------------------------------------------------------- hands

## Place of a hand on the weapon, in lens space: [transform, angles].
func held(name: String) -> Array:
	if name == "away":           # the hand rests out of sight
		return [pose(Vector3(0.16, -0.40, -0.26), Vector3(0.2, 0.3, 0.0)), PackedFloat32Array(Hand.REST)]
	var h: Dictionary = arm.holds.get(name, {})
	if h.is_empty():
		return [pose(Vector3(-0.12, -0.42, -0.20), Vector3(0.4, -0.3, 0.0)), PackedFloat32Array(Hand.REST)]
	var part: Node3D = arm.parts[h.part]
	return [gun.transform * part.transform * (h.at as Transform3D), h.pose]


func grasp(key: String, usual: String, acts: Array) -> Array:
	var from := usual
	var to := usual
	var k := 0.0
	for a in acts:
		if a[0].has(key):
			var s := Moves.step(a[0][key], a[1])
			from = s[0]
			to = s[1]
			k = s[2]
	var one := held(from)
	if from == to or k <= 0.0:
		return one
	var two := held(to)
	if k >= 1.0:
		return two
	var t: Transform3D = (one[0] as Transform3D).interpolate_with(two[0], k)
	# The hand goes round the weapon, not through it.
	t.origin += gun.basis * (Vector3(-0.020 if key == "left" else 0.020, -0.034, 0.0) * sin(k * PI))
	var open := sin(k * PI) * 0.55
	var angles := Hand.blend(one[1], two[1], k)
	return [t, Hand.blend(angles, PackedFloat32Array(Hand.REST), open)]


func pose_hands(delta: float, acts: Array, scope_view: bool) -> void:
	if guest and lower_now > 0.97:
		guest.frame(self, delta)
		for hand: Hand in [left, right]:
			var h: Array = guest.hold(-1.0 if hand == left else 1.0)
			hand.visible = not h.is_empty()
			if hand.visible:
				hand.pose = h[1]
				hand.place(h[0], h[2])
		for n: Node3D in [vial, bomb, hook_gun, knife, bar]:
			n.visible = false
		return
	free_l = move_toward(free_l, 1.0 if left_wanted() else 0.0, delta * 7.0)
	free_r = move_toward(free_r, 1.0 if hands in ["climb", "glide", "swim", "carve", "vault"] else 0.0, delta * 6.0)
	var fl := smoothstep(0.0, 1.0, free_l)
	var fr := smoothstep(0.0, 1.0, free_r)
	put(left, -1.0, grasp("left", move.get("hold_left", "fore"), acts), fl if spare == left else fr, acts, scope_view)
	var grip := grasp("right", move.get("hold_right", "grip"), acts)
	if ads > 0.0 and arm.holds.has("aim"):
		# Eye on the sights: the thumb leaves the line of aim.
		var aimed := held("aim")
		var z := smoothstep(0.0, 1.0, ads)
		grip = [(grip[0] as Transform3D).interpolate_with(aimed[0], z), Hand.blend(grip[1], aimed[1], z)]
	if pull > 0.0 and mode != "bow":
		grip[1] = (grip[1] as PackedFloat32Array).duplicate()
		grip[1][1] += 0.16 * pull
	put(right, 1.0, grip, fr if spare == left else fl, acts, scope_view)
	vial.visible = hands == "drink" and hand_clock < 0.97
	bomb.visible = cast_style == "throw" and cast > 0.62
	hook_gun.visible = hook_target != Vector3.INF
	knife.visible = hands == "carve"
	bar.visible = hands == "glide" and free_r > 0.3
	if bar.visible:
		var at := glider()
		bar.transform = Transform3D(at.basis * Basis.from_scale(Vector3(BAR_WIDE, 1.0, 1.0)), at.origin + Vector3(0, 0.22 * (1.0 - smoothstep(0.3, 1.0, free_r)), 0))


## The bar of the glider, held high and wide: it breathes with the wind and leans with the turn.
func glider() -> Transform3D:
	var roll := 0.016 * sin(clock * 0.83) + 0.009 * sin(clock * 1.9 + 1.0) - sway.x * 0.9
	var at := BAR_AT + Vector3(0.004 * sin(clock * 0.6), 0.0045 * sin(clock * 1.3) + 0.0018 * sin(clock * 5.3) - land * 0.2, 0.006 * sin(clock * 0.7 + 2.0))
	return Transform3D(Basis.from_euler(Vector3(0, 0.012 * sin(clock * 0.5), roll)), at + Vector3(drift.x, drift.y, 0) + Vector3(sway.x, sway.y, 0) * 0.3)


func left_wanted() -> bool:
	return hands != "" or hook_target != Vector3.INF or cast > 0.0


## Puts one hand between its hold on the weapon and its free gesture.
func put(hand: Hand, s: float, hold: Array, free: float, acts: Array, scope_view: bool) -> void:
	hand.visible = not scope_view and (gun.visible or free > 0.01)
	if not hand.visible:
		return
	var at: Transform3D = hold[0]
	var angles: PackedFloat32Array = hold[1]
	var elbow: Vector3 = move.elbows[0 if s < 0.0 else 1]
	# The elbow follows the weapon, so that the sleeve does not slide on the spot.
	elbow += (gun.position - (move.hip as Vector3)) * 0.45
	if s > 0.0:
		elbow += Vector3(0.0, -0.30, 0.0) * smoothstep(0.0, 1.0, ads)
		# The butt passes in front of the face: the forearm stays low, never between the eye and the weapon.
		elbow += Vector3(0.06, -0.26, -0.16) * (sin(clampf((1.0 - melee) * 1.9, 0.0, 1.0) * PI) if melee > 0.0 else 0.0)
	for a in acts:
		if a[0].has("elbows"):
			elbow += Moves.curve(a[0].elbows, a[1], 1 if s < 0.0 else 2) * float(a[2])
	if free > 0.0:
		var f := gesture(s)
		at = at.interpolate_with(f[0], free)
		angles = Hand.blend(angles, f[1], free)
		elbow = elbow.lerp(f[2], free)
	hand.pose = angles
	hand.place(at, elbow)


## Free gesture of a hand: [transform, angles, elbow]. `s` is its side (-1 left, 1 right); written for
## the left hand mirrored: x to its own side; angles x raises the fingers, z > 0 turns the thumb up.
func gesture(s: float) -> Array:
	var p := Vector3(0.15, -0.20, -0.40)
	var r := Vector3(0.4, -0.35, 0.0)
	var angles: Array = Hand.FIST
	var elbow := Vector3(0.30, -0.42, -0.02)
	var tilt := 0.0
	var beat := hand_clock + (PI if s > 0.0 else 0.0)
	var reach_in := Vector3(0.76, 0.76, 1.08)       # the gestures below are drawn for a wide lens
	match hands:
		"climb":
			var up := sin(beat)
			p = Vector3(0.150, -0.110 + 0.095 * up, -0.40 + 0.045 * maxf(cos(beat), 0.0))
			r = Vector3(1.28 - 0.12 * maxf(cos(beat), 0.0), -0.10, 0.14)
			angles = Hand.HOOK
		"glide":
			# A true grip, solved on the bar: fingers over it, thumb closed under it, elbows wide.
			var hold := BAR_HOLD
			if s > 0.0:
				hold = Transform3D(Basis.FLIP_X * hold.basis * Basis.FLIP_X, hold.origin * Vector3(-1, 1, 1))
			hold.origin.x += BAR_GRIP * BAR_WIDE * s
			var bar_at := glider()
			return [bar_at * hold, PackedFloat32Array(BAR_FINGERS), bar_at * Vector3(BAR_ELBOW.x * s, BAR_ELBOW.y, BAR_ELBOW.z)]
		"swim":
			var reach := cos(beat)
			p = Vector3(0.13 + 0.11 * maxf(-sin(beat), 0.0), -0.112 + 0.04 * maxf(sin(beat), 0.0), -0.30 - 0.11 * reach)
			r = Vector3(0.22 + 0.25 * maxf(sin(beat), 0.0), -0.25 - 0.5 * maxf(-sin(beat), 0.0), 0.18)
			angles = Hand.OPEN
		"vault":
			p = Vector3(0.17, -0.05 - 0.22 * smoothstep(0.1, 0.9, hand_clock), -0.32 + 0.06 * hand_clock)
			r = Vector3(0.45 - 0.35 * hand_clock, 0.12, -0.10)
			angles = Hand.OPEN
		"carve":
			if s > 0.0:
				var cut := sin(hand_clock * 9.0)
				p = Vector3(0.10 + 0.025 * cut, -0.095 + 0.016 * absf(cut), -0.33 - 0.055 * cos(hand_clock * 9.0))
				r = Vector3(0.10 + 0.10 * cut, 0.15, 0.30)
			else:
				p = Vector3(0.11, -0.150, -0.32 + 0.008 * sin(hand_clock * 9.0))
				r = Vector3(0.05, -0.35, 0.25)
				angles = Hand.GRAB
		"gather":
			var k := sin(clampf(hand_clock, 0.0, 1.0) * PI)
			p = Vector3(0.10 - 0.06 * k, -0.20 + 0.07 * k, -0.26 - 0.14 * k)
			r = Vector3(-0.10, -0.25, 0.35)
			angles = Hand.GRAB if hand_clock > 0.45 else Hand.OPEN
		"rest":
			p = Vector3(0.13, -0.30, -0.34)
			angles = Hand.REST
		"drink":
			var k := pulse(hand_clock, 0.05, 0.38, 0.74, 1.0)
			p = Vector3(0.200 - 0.050 * k, -0.34 + 0.230 * k, -0.33 + 0.03 * k)
			r = Vector3(0.30, -0.70, 1.15)
			tilt = 0.15 + 1.15 * smoothstep(0.30, 0.55, hand_clock) * k
			angles = Hand.GRAB
		_:
			if hook_target != Vector3.INF:
				# The arm points at the hook.
				var local := (global_transform.affine_inverse() * hook_target).normalized()
				var lift := clampf(local.y, -0.5, 0.75)
				var turn := clampf(local.x, -0.6, 0.6) * -s
				p = Vector3(0.130 - 0.08 * turn, -0.130 + 0.12 * lift, -0.36)
				r = Vector3(0.18 + 0.75 * lift, -0.16 - 0.6 * turn, 0.0)
			elif cast > 0.0:
				var q := 1.0 - cast
				match cast_style:
					"raise":
						p = Vector3(0.150, -0.130 + 0.05 * sin(q * PI), -0.40)
						r = Vector3(1.22, -0.05, 0.10)
						angles = Hand.FIST
					"slam":
						var hit := smoothstep(0.30, 0.48, q)
						p = Vector3(0.13, 0.02 - 0.155 * hit, -0.38 - 0.06 * hit)
						r = Vector3(1.30 - 1.05 * hit, -0.15, 0.0)
					"throw":
						var go := smoothstep(0.18, 0.40, q)
						p = Vector3(0.19 - 0.08 * go, -0.04 - 0.07 * go, -0.26 - 0.20 * go)
						r = Vector3(1.55 - 1.25 * go, -0.45, 0.35)
						angles = Hand.GRAB if go < 0.6 else Hand.OPEN
					_:
						var push := smoothstep(0.10, 0.36, q)
						p = Vector3(0.150, -0.190 + 0.05 * push, -0.30 - 0.16 * push)
						r = Vector3(1.05, -0.12, 0.12)
						angles = Hand.OPEN
	p *= reach_in
	p.x *= -1.0 if s < 0.0 else 1.0
	elbow.x *= -1.0 if s < 0.0 else 1.0
	if s > 0.0:
		r = Vector3(r.x, -r.y, -r.z)
	var goal := pose(p, r)
	goal.basis = Basis(Vector3.RIGHT, tilt) * goal.basis
	goal.origin += Vector3(drift.x, drift.y - land * 0.2, 0.0) + Vector3(sway.x, sway.y, 0) * 0.3
	return [goal, PackedFloat32Array(angles), elbow]


# ---------------------------------------------------------------- charm, flash, aura

## The charm is a real pendulum: it feels the steps, the shots and the turns of the head.
func swing_charm(delta: float) -> void:
	if charm == null or not gun.visible:
		charm_bob = Vector3.INF
		return
	charm.transform = Transform3D(Basis.IDENTITY, arm.rest.Charm)
	# World position at true size: the lens is a model of the world seen from the eye.
	var pin := world_point(charm.global_position)
	if charm_bob == Vector3.INF or charm_bob.distance_to(pin) > 1.0:
		charm_bob = pin + Vector3.DOWN * charm_length
		charm_v = Vector3.ZERO
	var steps := clampi(ceili(delta * 180.0), 1, 12)
	var dt := delta / steps
	for i in steps:
		charm_v += Vector3.DOWN * 9.8 * dt
		charm_v *= exp(-dt * 2.4)
		var to := charm_bob + charm_v * dt
		to = pin + (to - pin).normalized() * charm_length
		charm_v = (to - charm_bob) / dt
		charm_bob = to
	charm_v = charm_v.limit_length(1.6)
	var d := (gun.global_basis.orthonormalized().inverse() * (charm_bob - pin)).normalized()
	charm.basis = Basis(Quaternion(Vector3.DOWN, d))
	# It rings when it is shaken, not at every step.
	var hang := (charm_bob - pin).normalized()
	charm_rang -= delta
	if voice.is_valid() and delta > 0.0:
		var swing := hang.distance_to(charm_hang) / delta
		if swing > CHARM_RINGS and charm_rang <= 0.0:
			charm_rang = 1.6
			voice.call("charm", lerpf(-6.0, 0.0, clampf(swing / CHARM_RINGS - 1.0, 0.0, 1.0)))
	charm_hang = hang


func flash_and_aura(delta: float) -> void:
	if flash_left > 0.0:
		flash_left -= delta
		var spot := gun.transform * muzzle_at
		flash.position = spot + spot.normalized() * 0.015
		flash_mat.set_shader_parameter("age", 1.0 - clampf(flash_left / 0.045, 0.0, 1.0))
		if flash_left <= 0.0:
			flash.visible = false
	muzzle_light.position = to_local(gun.to_global(muzzle_at)) + Vector3(0, 0.06, 0.02)
	muzzle_light.light_energy *= exp(-delta * 30.0)
	muzzle_light.visible = muzzle_light.light_energy > 0.02
	if not aura.is_equal_approx(shown_aura):
		shown_aura = aura
		for s in skins:
			if is_instance_valid(s):
				s.set_instance_shader_parameter("aura", aura)
				s.set_instance_shader_parameter("aura_style", aura_style)
