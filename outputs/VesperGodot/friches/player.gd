extends CharacterBody3D
## First-person hunter of Les Friches. Movement is rebuilt for an open, vertical ruined city:
## momentum running with automatic sprint, slide, dash with i-frames (charges), double jump,
## automatic mantle, ivy climbing, wall-run, grappling hook with swing, glider, wading and
## swimming. Carries the six classes of classes.gd (weapons.gd, abilities.gd, viewmodel.gd)
## and implements the "Joueur" API of CONTRAT.md.

signal fainted
signal hit_landed(result: Dictionary)

const Classes := preload("res://friches/classes.gd")
const Viewmodel := preload("res://friches/viewmodel.gd")
const Weapons := preload("res://friches/weapons.gd")
const Abilities := preload("res://friches/abilities.gd")
const Fx := preload("res://friches/fx.gd")
const Reticle := preload("res://friches/reticle.gd")

# Body (metres).
const RADIUS := 0.36
const HEIGHT := 1.8
const LOW_HEIGHT := 1.05
const EYE := 1.62
const LOW_EYE := 0.98
# Speeds (m/s), accelerations (m/s²).
const RUN := 6.2
const SPRINT := 9.0
const WALK_ADS := 3.7
const CROUCH := 3.0
const GROUND_ACCEL := 62.0
const GROUND_DECEL := 46.0
const AIR_ACCEL := 22.0
const GRAVITY_UP := 19.0
const GRAVITY_DOWN := 25.0
const TERMINAL := 44.0
const JUMP_V := 7.0            # ≈ 1.3 m
const AIR_JUMP_V := 6.5        # ≈ +1.1 m
const COYOTE := 0.12
const BUFFER := 0.14
const DASH_SPEED := 21.0
const DASH_TIME := 0.2
const DASH_IFRAMES := 0.26
const DASH_RECHARGE := 1.5
const SLIDE_BOOST := 3.0
const SLIDE_MIN := 10.0
const SLIDE_FRICTION := 4.0
const CLIMB_SPEED := 3.4
const WALLRUN_TIME := 1.4
const GRAPPLE_RANGE := 46.0
const HOOK_SPEED := 160.0
const REEL := 15.0
const PULL := 27.0
const GRAPPLE_COOLDOWN := 0.8
const GLIDE_FALL := 2.3
const GLIDE_SPEED := 11.5
const SWIM_SPEED := 3.8
const STEP := 0.52              # curbs, stairs and rubble climbed without a jump
const VAULT := 1.2              # taller obstacles are vaulted while running, higher ones in the air
const DRINK := 0.95
const KEYS := {
	KEY_SPACE: "jump", KEY_SHIFT: "dash", KEY_C: "slide", KEY_G: "grapple", KEY_V: "melee",
	KEY_X: "parry", KEY_R: "reload", KEY_Q: "ability_a", KEY_E: "ability_e", KEY_F: "ultimate",
	KEY_1: "item1", KEY_2: "item2", KEY_3: "item3", KEY_4: "item4", KEY_CTRL: "sprint",
	KEY_I: "inspect",
}

var game = null
var camera := Camera3D.new()
var head := Node3D.new()
var vm := Viewmodel.new()
var fx := Fx.new()
var weapons := Weapons.new()
var abilities := Abilities.new()
var reticle: Control
var shape := CapsuleShape3D.new()
var collider := CollisionShape3D.new()
var canopy: MeshInstance3D
var rope: MeshInstance3D
var hook_head: MeshInstance3D
var kit: Dictionary = Classes.CLASSES[0]
var gun: Dictionary = kit.gun

# Contract fields.
var hp := 300.0
var max_hp := 300.0
var ammo := 0
var magazine := 1
var tiers := {}                 # class key -> state of its weapon (0, 1, 2)
var cooldowns: Array[float] = [0.0, 0.0]
var cooldown_max: Array[float] = [1.0, 1.0]
var ultimate := 0.0
var class_index := 0
var sensitivity := 1.0
var quick_item := "potion"
# HUD fields.
var red_hp := 300.0
var last_hurt_from := Vector3.ZERO
var reload_progress := -1.0
var dash_charges := 2
var dash_max := 2
var grapple_cooldown := 0.0
var aiming := false
var last_hit := {"time": -10.0, "weak": false, "damage": 0, "broken": ""}
var hurt_flash := 0.0
# Options.
var camera_motion := true      # head bob and roll
var auto_sprint := true        # sprint when running straight ahead; otherwise Ctrl toggles
var base_fov := 70.0
var show_reticle := true
var draws_reticle := true       # the HUD leaves the crosshair to reticle.gd
## Tests and the sandbox can replace world.climbable(p, normal) with their own rule.
var climb_rule := Callable()
var extra_anchors: Array = []
var lift_air := 0.0             # rising air under the glider, m/s (plus/vent.gd)
var lift_calm := false          # inside a column: the glider slows down and turns within it
var hushed := false             # something is being told (plus/echos.gd): the weapon goes down

var forced_busy := false
var busy: bool:
	get:
		return forced_busy or action_left > 0.0 or state == "down" or state == "fainted"
	set(value):
		forced_busy = value
var forced_invulnerable := false
var invulnerable: bool:
	get:
		return forced_invulnerable or iframes > 0.0
	set(value):
		forced_invulnerable = value
var climbing: bool:
	get:
		return state == "climb"
var gliding: bool:
	get:
		return state == "glide"
var swimming: bool:
	get:
		return state == "swim"

# Movement state: ground, air, slide, climb, wallrun, mantle, glide, swim, down, fainted.
var state := "ground"
var yaw := 0.0
var pitch := 0.0
var recoil_pitch := 0.0
var recoil_yaw := 0.0
var look_delta := Vector2.ZERO
var coyote := 0.0
var air_jumps := 1
var jump_cut := false
var sprinting := false
var sprint_time := 0.0
var sprint_toggle := false
var sprint_amount := 0.0
var crouched := false
var low := false
var dive := false
var slide_time := 0.0
var slide_boost_cd := 0.0
var dash_left := 0.0
var dash_dir := Vector3.FORWARD
var dash_carry := 0.0
var dash_clock := 0.0
var iframes := 0.0
var mantle_from := Vector3.ZERO
var mantle_to := Vector3.ZERO
var mantle_t := 0.0
var mantle_time := 0.3
var mantle_speed := 0.0
var mantle_dir := Vector3.FORWARD
var mantle_cd := 0.0
var climb_normal := Vector3.BACK
var climb_sound := 0.0
var climb_hop := 0.0
var wall_normal := Vector3.ZERO
var wall_side := 0.0
var wallrun_left := 0.0
var wall_ban := Vector3.ZERO
var wall_ban_left := 0.0
var hook := {"state": "none"}
var water_immersion := 0.0
var water_depth := 0.0
var water_level := -1.6
var knocked_air := false
var down_left := 0.0
var control_lock := 0.0
var stagger_left := 0.0
var action_left := 0.0
var action_name := ""
var parry_left := 0.0
var guard_left := 0.0
var parry_cd := 0.0
var heal_left := 0.0
var heal_rate := 0.0
var drink_left := 0.0
var was_floor := true
var fall_speed := 0.0
var step_phase := 0.0
var step_index := 0
var land_dip := 0.0
var lift := 0.0                # camera offset that swallows steps and rubble
var slope := Vector3.UP        # smoothed floor normal
var step_hold := 0.0           # just climbed a step: still counts as grounded
var wedged := 0.0
var safe_pos := Vector3.ZERO
var safe_wait := 0.0
var climb_phase := 0.0
var action_total := 1.0
var wall_near := 0.0
var eye_now := EYE
var roll := 0.0
var trauma := 0.0
var shake_noise := FastNoiseLite.new()
var clock := 0.0
var prev_pos := Vector3.ZERO
var cur_pos := Vector3.ZERO
var snap_camera := true
var red_delay := 0.0
var fainted_sent := false
var notice_cd := 0.0
var ult_ready_sent := false

# Input: real keys plus simulated input for tests.
var sim_move := Vector2.ZERO
var sim_held := {}
var queued := {}


func _ready() -> void:
	collision_layer = 2
	collision_mask = 1
	floor_max_angle = deg_to_rad(48.0)
	floor_snap_length = 0.4
	floor_constant_speed = true
	floor_block_on_wall = false
	safe_margin = 0.002
	max_slides = 6
	shape.radius = RADIUS
	shape.height = HEIGHT
	collider.shape = shape
	collider.position = Vector3.UP * HEIGHT * 0.5
	add_child(collider)
	head.top_level = true
	add_child(head)
	head.add_child(camera)
	camera.near = 0.03
	camera.far = 900.0
	camera.fov = base_fov
	camera.add_child(vm)
	vm.voice = func(name: String, db: float) -> void: game.sfx(name, Vector3.INF, db)
	add_child(fx)
	shake_noise.frequency = 1.0
	_build_props()


## Called once after add_child: the player's camera becomes game.cam.
func setup(owner) -> void:
	game = owner
	weapons.setup(self)
	abilities.setup(self)
	fx.game = owner
	if "cam" in game:
		game.cam = camera
	camera.current = true
	reticle = Reticle.new()
	reticle.player = self
	var layer := CanvasLayer.new()
	layer.layer = 4
	add_child(layer)
	layer.add_child(reticle)
	set_class(class_index)
	refill()
	prev_pos = global_position
	cur_pos = global_position


func _build_props() -> void:
	# Glider canopy: a curved leaf-green sail above the head, seen when looking up.
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var cols := 14
	var rows := 5
	for j in rows:
		for i in cols:
			var quad := [Vector2(i, j), Vector2(i + 1, j), Vector2(i + 1, j + 1), Vector2(i, j), Vector2(i + 1, j + 1), Vector2(i, j + 1)]
			for q in quad:
				var u: float = q.x / cols
				var v: float = q.y / rows
				var a := (u - 0.5) * 2.4
				var p := Vector3(sin(a) * 1.5, cos(a) * 0.62 - 0.1 - v * v * 0.08, lerpf(-1.05, 0.55, v))
				st.set_uv(Vector2(u * 3.0, v))
				st.set_normal(Vector3(sin(a), cos(a), 0).normalized() * -1.0)
				st.add_vertex(p)
	var sail := StandardMaterial3D.new()
	sail.albedo_color = Color(0.55, 0.50, 0.34)
	sail.albedo_texture = Viewmodel.tex("cloth_c")
	sail.roughness = 0.8
	sail.cull_mode = BaseMaterial3D.CULL_DISABLED
	sail.backlight_enabled = true
	sail.backlight = Color(0.42, 0.36, 0.20)
	canopy = MeshInstance3D.new()
	canopy.mesh = st.commit()
	canopy.material_override = sail
	canopy.layers = 2
	canopy.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	canopy.position = Vector3(0, 0.62, 0.1)
	canopy.visible = false
	head.add_child(canopy)
	# Grapple cable and hook.
	var cable := CylinderMesh.new()
	cable.top_radius = 0.012
	cable.bottom_radius = 0.012
	cable.height = 1.0
	cable.radial_segments = 6
	var cable_mat := StandardMaterial3D.new()
	cable_mat.albedo_color = Color(0.22, 0.2, 0.17)
	cable_mat.roughness = 0.6
	cable_mat.metallic = 0.5
	rope = MeshInstance3D.new()
	rope.mesh = cable
	rope.material_override = cable_mat
	rope.top_level = true
	rope.visible = false
	rope.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(rope)
	var claw := PrismMesh.new()
	claw.size = Vector3(0.12, 0.2, 0.06)
	hook_head = MeshInstance3D.new()
	hook_head.mesh = claw
	hook_head.material_override = cable_mat
	hook_head.top_level = true
	hook_head.visible = false
	add_child(hook_head)


# --- Contract API -----------------------------------------------------------------

func spawn_at(p: Vector3, spawn_yaw: float) -> void:
	if game and "world" in game:
		p.y = maxf(p.y, game.world.terrain.height(p.x, p.z))
	global_position = p
	velocity = Vector3.ZERO
	yaw = spawn_yaw
	pitch = 0.0
	recoil_pitch = 0.0
	recoil_yaw = 0.0
	state = "ground"
	_release_hook(false)
	knocked_air = false
	down_left = 0.0
	dash_left = 0.0
	action_left = 0.0
	control_lock = 0.0
	stagger_left = 0.0
	iframes = 0.0
	parry_left = 0.0
	guard_left = 0.0
	queued.clear()
	_set_low(false)
	prev_pos = p
	cur_pos = p
	safe_pos = p
	lift = 0.0
	step_hold = 0.0
	wedged = 0.0
	fall_speed = 0.0
	was_floor = true
	snap_camera = true
	eye_now = EYE


func refill() -> void:
	max_hp = _max_hp()
	hp = max_hp
	red_hp = hp
	magazine = weapons.magazine_size()
	ammo = magazine
	cooldowns = [0.0, 0.0]
	dash_charges = dash_max
	weapons.cancel_reload()
	fainted_sent = false
	if state == "fainted" or state == "down":
		state = "ground"


func set_class(index: int) -> void:
	var ratio := hp / maxf(max_hp, 1.0)
	class_index = clampi(index, 0, Classes.CLASSES.size() - 1)
	kit = Classes.CLASSES[class_index]
	gun = kit.gun
	vm.tier = weapon_tier()
	vm.set_model(kit.model, gun, kit.color)
	vm.scoped = gun.get("scope", false)
	weapons.on_class()
	abilities.on_class()
	magazine = weapons.magazine_size()
	ammo = magazine
	cooldown_max = [kit.abilities[0].cooldown * stat("cooldown", 1.0), kit.abilities[1].cooldown * stat("cooldown", 1.0)]
	cooldowns = [0.0, 0.0]
	max_hp = _max_hp()
	hp = clampf(max_hp * ratio, 1.0, max_hp)
	red_hp = hp


## State of the weapon of the current class: 0 de récup, 1 renforcée, 2 trophée (classes.gd UPGRADES).
## Each class remembers its own state; set_class() puts it back.
func set_tier(n: int) -> void:
	tiers[kit.key] = clampi(n, 0, 2)
	vm.set_tier(tiers[kit.key])
	magazine = weapons.magazine_size()
	ammo = magazine


func weapon_tier() -> int:
	return int(tiers.get(kit.key, 0))


## knock: 0 flinch, 1 thrown back, 2 knocked down, 3 roar stagger. source: world position.
func hurt(amount: float, source = null, knock := 0) -> bool:
	if state == "fainted" or invulnerable:
		return false
	var from := _source_point(source)
	last_hurt_from = from
	var damage := maxf(amount, 0.0)
	if parry_left > 0.0:
		_parried(from)
		damage *= 0.12
		knock = 0
	elif guard_left > 0.0:
		damage *= 0.45
		knock = mini(knock, 0)
		game.sfx("parry", global_position, -6.0)
	var absorbed := damage * (1.0 - abilities.taken_scale())
	damage -= absorbed
	if absorbed > 0.0:
		abilities.absorb(absorbed)
	if abilities.unshakable():
		knock = 0
	damage *= clampf(1.0 - float(stat("defense", 0.0)), 0.1, 1.0)
	if damage > 0.0:
		red_delay = 1.2
		hp -= damage
		hurt_flash = minf(1.0, hurt_flash + 0.35 + damage / maxf(max_hp, 1.0))
		game.sfx("hurt", global_position)
	var away := global_position - from
	away.y = 0.0
	away = away.normalized() if away.length_squared() > 0.01 else -_forward()
	match knock:
		0:
			add_trauma(0.22)
			recoil_pitch += randf_range(0.01, 0.035)
			recoil_yaw += randf_range(-0.03, 0.03)
			vm.punch(Vector3(-1.2, randf_range(-1, 1), 0.8))
		1:
			add_trauma(0.5)
			_interrupt()
			velocity = away * 10.0 + Vector3.UP * 4.5
			state = "air"
			control_lock = 0.4
		2:
			add_trauma(0.75)
			_interrupt()
			velocity = away * 8.5 + Vector3.UP * 6.5
			state = "air"
			knocked_air = true
			control_lock = 3.0
		3:
			add_trauma(0.9)
			stagger_left = 1.1
			weapons.cancel_draw()
	if hp <= 0.0:
		_faint()
	return true


func hurt_capsule() -> Array:
	var h := shape.height
	return [global_position + Vector3.UP * RADIUS, global_position + Vector3.UP * (h - RADIUS), RADIUS]


## "carve", "gather", "rest": weapon lowered, player held still.
func play_action(action: String, seconds: float) -> void:
	_interrupt()
	action_name = action
	action_left = maxf(seconds, 0.0)
	action_total = maxf(seconds, 0.01)
	velocity = Vector3(0, minf(velocity.y, 0.0), 0)
	if state in ["slide", "glide", "wallrun", "climb"]:
		state = "ground" if is_on_floor() else "air"


## A blast or a technique throws the hunter up: leaves the ground cleanly.
func launched() -> void:
	_release_hook(false)
	state = "air"
	coyote = 0.0
	step_hold = 0.0
	dive = false
	jump_cut = false
	dash_left = 0.0
	was_floor = false
	fall_speed = 0.0


func add_trauma(x: float) -> void:
	trauma = clampf(trauma + x, 0.0, 1.0)


# --- Helpers ----------------------------------------------------------------------

func stat(key: String, fallback = 1.0):
	var value = fallback
	if game and "stats" in game and game.stats.has(key):
		value = game.stats[key]
	var level := weapon_tier()
	if level > 0:
		var bonus: Dictionary = Classes.UPGRADES[kit.key][level - 1].stat
		if bonus.has(key):
			value = float(value) * float(bonus[key])
	return value


func _max_hp() -> float:
	return float(kit.hp) + float(stat("max_hp", 0.0))


func _input_on() -> bool:
	if game == null:
		return false
	return bool(game.input_enabled) if "input_enabled" in game else true


func _prompt_active() -> bool:
	return game != null and "prompt" in game and str(game.prompt) != ""


func _source_point(source) -> Vector3:
	if source is Vector3:
		return source
	if source is Node3D and is_instance_valid(source):
		return source.global_position
	return global_position - _forward() * 3.0


func _forward() -> Vector3:
	return Vector3(-sin(yaw), 0, -cos(yaw))


func _right() -> Vector3:
	return Vector3(cos(yaw), 0, -sin(yaw))


func eye_point() -> Vector3:
	return global_position + Vector3.UP * eye_target()


func aim_basis() -> Basis:
	return Basis.from_euler(Vector3(pitch + recoil_pitch, yaw + recoil_yaw, 0.0))


func aim_dir() -> Vector3:
	return -aim_basis().z


## Points the view at a world position (tests, sandbox, cinematics).
func look_at_point(p: Vector3) -> void:
	var d := p - eye_point()
	yaw = atan2(-d.x, -d.z)
	pitch = atan2(d.y, Vector2(d.x, d.z).length())


func ray(from: Vector3, to: Vector3) -> Dictionary:
	var q := PhysicsRayQueryParameters3D.create(from, to, 1, [get_rid()])
	return get_world_3d().direct_space_state.intersect_ray(q)


func held(action: String) -> bool:
	if sim_held.get(action, false):
		return true
	if not _input_on():
		return false
	match action:
		"fire":
			return Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED
		"ads":
			return Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT) and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED
	for k in KEYS:
		if KEYS[k] == action and Input.is_physical_key_pressed(k):
			return true
	return false


func press(action: String) -> void:
	queued[action] = BUFFER


func sim_press(action: String) -> void:
	press(action)


func sim_hold(action: String, on: bool) -> void:
	sim_held[action] = on


func take(action: String) -> bool:
	if queued.has(action):
		queued.erase(action)
		return true
	return false


func _unhandled_input(event: InputEvent) -> void:
	if not _input_on():
		return
	if event is InputEventMouseMotion:
		if Input.mouse_mode == Input.MOUSE_MODE_CAPTURED and state != "fainted":
			var k := 0.0022 * sensitivity * (camera.fov / base_fov)
			yaw -= event.relative.x * k
			pitch = clampf(pitch - event.relative.y * k, -1.53, 1.53)
			look_delta += event.relative
	elif event is InputEventKey and event.pressed and not event.echo:
		var action: String = KEYS.get(event.physical_keycode, "")
		if action == "ultimate" and _prompt_active():
			return
		if action == "sprint":
			sprint_toggle = not sprint_toggle
		elif action != "":
			press(action)
	elif event is InputEventMouseButton and event.pressed:
		if Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
			return
		match event.button_index:
			MOUSE_BUTTON_LEFT:
				press("fire")
			MOUSE_BUTTON_WHEEL_UP:
				cycle_quick(-1)
			MOUSE_BUTTON_WHEEL_DOWN:
				cycle_quick(1)
			MOUSE_BUTTON_MIDDLE:
				press("item4")


func cycle_quick(step: int) -> void:
	var i := Classes.QUICK.find(quick_item)
	quick_item = Classes.QUICK[posmod(i + step, Classes.QUICK.size())]
	game.sfx("ui_move")


func _move_input() -> Vector2:
	var v := sim_move
	if _input_on():
		if Input.is_physical_key_pressed(KEY_W):
			v.y += 1.0
		if Input.is_physical_key_pressed(KEY_S):
			v.y -= 1.0
		if Input.is_physical_key_pressed(KEY_D):
			v.x += 1.0
		if Input.is_physical_key_pressed(KEY_A):
			v.x -= 1.0
	return v.limit_length(1.0)


func _controls_locked() -> bool:
	return not _input_on() or action_left > 0.0 or control_lock > 0.0 or state in ["down", "fainted"]


func can_shoot() -> bool:
	return not _controls_locked() and stagger_left <= 0.0 and drink_left <= 0.0 \
		and not state in ["climb", "swim", "mantle"] and parry_left <= 0.0 and vm.lower_now < 0.3


# --- Simulation -------------------------------------------------------------------

func _physics_process(delta: float) -> void:
	if game == null:
		return
	prev_pos = global_position
	clock += delta
	_timers(delta)
	_update_water()
	var raw := Vector2.ZERO if _controls_locked() else _move_input()
	var wish := (_forward() * raw.y + _right() * raw.x).limit_length(1.0)
	if stagger_left > 0.0:
		wish *= 0.3
	if not _controls_locked():
		_actions()
	else:
		for k in queued.keys():
			if k != "jump" and k != "dash":
				queued.erase(k)
	match state:
		"mantle":
			_do_mantle(delta)
		"climb":
			_do_climb(delta, raw)
		"down", "fainted":
			_do_down(delta)
		"swim":
			_do_swim(delta, wish)
		_:
			_do_move(delta, raw, wish)
	_hook_update(delta)
	weapons.tick(delta)
	abilities.tick(delta)
	_footsteps(delta)
	cur_pos = global_position


func _timers(dt: float) -> void:
	for k in queued.keys():
		queued[k] -= dt
		if queued[k] <= 0.0:
			queued.erase(k)
	iframes = maxf(0.0, iframes - dt)
	control_lock = maxf(0.0, control_lock - dt)
	stagger_left = maxf(0.0, stagger_left - dt)
	parry_left = maxf(0.0, parry_left - dt)
	guard_left = maxf(0.0, guard_left - dt)
	parry_cd = maxf(0.0, parry_cd - dt)
	mantle_cd = maxf(0.0, mantle_cd - dt)
	wall_ban_left = maxf(0.0, wall_ban_left - dt)
	slide_boost_cd = maxf(0.0, slide_boost_cd - dt)
	grapple_cooldown = maxf(0.0, grapple_cooldown - dt)
	drink_left = maxf(0.0, drink_left - dt)
	notice_cd = maxf(0.0, notice_cd - dt)
	hurt_flash = maxf(0.0, hurt_flash - dt * 1.6)
	if action_left > 0.0:
		action_left = maxf(0.0, action_left - dt)
		if action_left <= 0.0:
			action_name = ""
	for i in 2:
		cooldowns[i] = maxf(0.0, cooldowns[i] - dt)
		cooldown_max[i] = kit.abilities[i].cooldown * float(stat("cooldown", 1.0))
	# Dash charges refill one at a time.
	if dash_charges < dash_max:
		dash_clock += dt * float(stat("speed", 1.0)) * abilities.dash_recharge_mult()
		if dash_clock >= DASH_RECHARGE:
			dash_clock = 0.0
			dash_charges += 1
	else:
		dash_clock = 0.0
	# Health: regen, potions, recoverable red bar.
	max_hp = _max_hp()
	if state != "fainted":
		var regen := float(stat("regen", 0.0)) + abilities.regen()
		if heal_left > 0.0:
			regen += heal_rate
			heal_left -= dt
		hp = minf(max_hp, hp + regen * dt)
	red_delay = maxf(0.0, red_delay - dt)
	if red_delay <= 0.0:
		red_hp = move_toward(red_hp, hp, dt * 40.0)
	red_hp = clampf(maxf(red_hp, hp), 0.0, max_hp)
	# Ultimate trickles in over time.
	gain_ultimate(dt * 0.55)
	magazine = weapons.magazine_size()


func gain_ultimate(x: float) -> void:
	if state == "fainted" or abilities.ult_active():
		return
	ultimate = minf(100.0, ultimate + x * float(stat("ultimate", 1.0)))
	if ultimate >= 100.0 and not ult_ready_sent:
		ult_ready_sent = true
		game.sfx("ultimate_ready")


func _actions() -> void:
	if take("dash"):
		_start_dash()
	if take("grapple"):
		_grapple_press()
	if take("parry"):
		_parry()
	if take("melee"):
		weapons.melee()
	if take("reload"):
		weapons.start_reload()
	if take("ability_a"):
		use_ability(0)
	if take("ability_e"):
		use_ability(1)
	if take("ultimate") and not _prompt_active():
		use_ultimate()
	for i in 4:
		if take("item%d" % (i + 1)):
			use_item(Classes.QUICK[i] if i < 3 else quick_item)


func use_ability(slot: int) -> bool:
	if cooldowns[slot] > 0.0 or state in ["climb", "swim", "mantle"]:
		return false
	if not abilities.use(slot):
		return false
	cooldowns[slot] = cooldown_max[slot]
	game.sfx("ability_a" if slot == 0 else "ability_e", global_position)
	vm.cast = 1.0
	weapons.fire_hold = 0.45
	return true


func use_ultimate() -> bool:
	if ultimate < 100.0 or state in ["climb", "swim", "mantle"] or abilities.ult_active():
		return false
	if not abilities.use(2):
		return false
	ultimate = 0.0
	ult_ready_sent = false
	game.sfx("ultimate", global_position)
	vm.cast = 1.0
	add_trauma(0.35)
	return true


func use_item(id: String) -> bool:
	match id:
		"potion", "grande_potion":
			if hp >= max_hp - 0.5:
				_notice("PV déjà au maximum")
				return false
			if not game.consume(id):
				_notice("Plus de %s dans la sacoche" % Classes.QUICK_NAMES[id].to_lower())
				return false
			var amount := 90.0 if id == "potion" else 200.0
			heal_rate = amount / 0.9
			heal_left = 0.9
			drink_left = DRINK
			game.sfx("potion", global_position)
			fx.burst("heal", global_position + Vector3.UP * 1.0, Vector3.UP, 18)
			return true
		"bomb":
			if not game.consume(id):
				_notice("Plus de bombes dans la sacoche")
				return false
			weapons.throw_bomb()
			return true
	return false


func _notice(text: String) -> void:
	if notice_cd <= 0.0:
		notice_cd = 1.5
		game.notify(text, "warn")


func _interrupt() -> void:
	_release_hook(false)
	weapons.cancel_draw()
	dash_left = 0.0
	if state in ["climb", "wallrun", "glide", "mantle", "slide"]:
		state = "air"


# --- Ground, air, slide, dash, wall-run, glide ---------------------------------------

func _target_speed() -> float:
	var s := SPRINT if sprinting else RUN
	if crouched:
		s = CROUCH
	if aiming:
		s = minf(s, WALK_ADS)
	if drink_left > 0.0:
		s *= 0.55
	s *= float(kit.get("speed", 1.0)) * float(stat("speed", 1.0)) * abilities.speed_mult()
	s *= lerpf(1.0, 0.55, clampf(water_immersion / 1.1, 0.0, 1.0))
	if stagger_left > 0.0:
		s *= 0.35
	return s


func _do_move(dt: float, raw: Vector2, wish: Vector3) -> void:
	step_hold = maxf(0.0, step_hold - dt)
	var grounded := is_on_floor() or step_hold > 0.0
	if grounded:
		coyote = COYOTE
		air_jumps = 1
		if state in ["air", "glide", "wallrun"]:
			state = "ground"
	else:
		coyote = maxf(0.0, coyote - dt)
		if state == "ground" or (state == "slide" and coyote <= 0.0):
			state = "air"
	var hv := Vector3(velocity.x, 0, velocity.z)
	var speed_now := hv.length()
	aiming = held("ads") and can_shoot()
	_update_sprint(dt, raw, grounded)
	# Slide, crouch, dive.
	var crouch_held := held("slide") and not _controls_locked()
	if take("slide"):
		if (grounded or coyote > 0.0) and state != "slide" and speed_now > 4.5:
			_start_slide(hv, wish)
			hv = Vector3(velocity.x, 0, velocity.z)
		elif not grounded and coyote <= 0.0 and state in ["air", "glide"]:
			dive = true
			if state == "glide":
				state = "air"
	if state == "slide":
		slide_time += dt
		if not crouch_held and slide_time > 0.22 and _fits_standing():
			state = "ground"
		elif hv.length() < 3.2:
			state = "ground"
	crouched = grounded and crouch_held and state != "slide"
	_set_low(state == "slide" or crouched or not _fits_standing())
	# Jumps (buffered).
	if queued.has("jump") and not _controls_locked():
		if state == "wallrun":
			take("jump")
			_wall_jump()
			hv = Vector3(velocity.x, 0, velocity.z)
		elif grounded or coyote > 0.0:
			take("jump")
			_ground_jump(wish)
			hv = Vector3(velocity.x, 0, velocity.z)
			grounded = false
		elif hook.state == "attached":
			take("jump")
			_release_hook(true)
		elif air_jumps > 0 and state == "air":
			take("jump")
			air_jumps -= 1
			velocity.y = AIR_JUMP_V
			var keep := maxf(hv.length(), _target_speed() * 0.85)
			if wish.length_squared() > 0.04:
				hv = hv.lerp(wish.normalized() * keep, 0.7)
			game.sfx("jump", global_position, -2.0)
			fx.burst("dust", global_position, Vector3.DOWN, 8)
			jump_cut = false
	if jump_cut and velocity.y > 0.0 and not held("jump"):
		velocity.y *= 0.5
		jump_cut = false
	# Ledges, ivy and walls.
	if (not grounded or is_on_wall()) and hook.state != "attached":
		if wish.length_squared() > 0.04 and state != "slide" and mantle_cd <= 0.0 and _pushing_wall(wish):
			if _try_mantle(wish.normalized(), not grounded):
				return
			if _try_climb(wish.normalized()):
				return
	if state == "air" and _try_wallrun(hv, raw):
		hv = Vector3(velocity.x, 0, velocity.z)
	if state == "air" and held("jump") and hook.state != "attached" and not knocked_air and water_immersion <= 0.0 \
			and ((velocity.y < -1.0 and _clearance(3.0) > 2.6) or (lift_calm and velocity.y < 3.0)):
		state = "glide"
		game.sfx("glide", global_position)
	# Horizontal motion.
	var target := _target_speed()
	if dash_left > 0.0:
		dash_left -= dt
		var k := dash_left / DASH_TIME
		if wish.length_squared() > 0.04 and wish.dot(dash_dir) > 0.0:
			dash_dir = dash_dir.slerp(wish.normalized(), 1.0 - exp(-dt * 6.0)).normalized()
		hv = dash_dir * DASH_SPEED * lerpf(0.75, 1.0, k)
		if not grounded:
			velocity.y = maxf(velocity.y, 0.0) if dash_left > 0.05 else velocity.y
		if dash_left <= 0.0:
			hv = dash_dir * maxf(dash_carry, SPRINT * 0.95)
	elif hook.state == "attached":
		pass
	elif state == "slide":
		hv = _slide(dt, hv, wish)
	elif state == "wallrun":
		hv = _wallrun(dt, hv, raw)
	elif state == "glide":
		hv = _glide(dt, hv, raw)
	elif grounded:
		hv = _ground_accel(dt, hv, wish, target)
	else:
		hv = _air_accel(dt, hv, wish, target)
	velocity.x = hv.x
	velocity.z = hv.z
	# Vertical motion.
	if hook.state != "attached" and state != "wallrun" and state != "glide":
		if not grounded or velocity.y > 0.0:
			var g := GRAVITY_UP if velocity.y > 0.0 else GRAVITY_DOWN
			if dive:
				g *= 2.4
			if not (dash_left > 0.05 and not grounded):
				velocity.y = maxf(velocity.y - g * dt, -TERMINAL)
		else:
			velocity.y = minf(velocity.y, 0.0)
	fall_speed = -velocity.y
	_move(grounded, dt)


func _move(grounded: bool, dt: float) -> void:
	var before := global_position
	var push := Vector3(velocity.x, 0, velocity.z)
	var walking := grounded and velocity.y <= 0.01
	if walking:
		_step_up(push * dt)
	move_and_slide()
	# A riser met in the middle of the move must not eat the speed.
	if walking and Vector2(velocity.x, velocity.z).length() < push.length() * 0.8 and _step_up(push * dt):
		velocity = push
	var floor_now := is_on_floor()
	if walking and not floor_now and state in ["ground", "slide"]:
		_step_down(push.length(), dt)
	if floor_now and not was_floor and step_hold <= 0.0:
		_landed(fall_speed)
	was_floor = floor_now or step_hold > 0.0
	if is_on_ceiling() and velocity.y > 0.0:
		velocity.y = 0.0
	# The camera ignores what the slope does not explain: curbs, stairs, rubble.
	if grounded and velocity.y <= 0.01:
		if floor_now:
			slope = slope.lerp(get_floor_normal(), 1.0 - exp(-dt * 7.0)).normalized()
		var moved := global_position - before
		var expected := -(slope.x * moved.x + slope.z * moved.z) / maxf(slope.y, 0.4)
		lift = clampf(lift - (moved.y - expected), -0.6, 0.6)
	else:
		slope = slope.lerp(Vector3.UP, 1.0 - exp(-dt * 5.0)).normalized()
	_avoid_beasts()
	_stay_free(before, dt)


## Monsters have no physical body: their circles push the hunter aside.
func _avoid_beasts() -> void:
	if not "beasts" in game:
		return
	for b in game.beasts:
		if not is_instance_valid(b) or b.state == "dead" or not b.has_method("body_circles"):
			continue
		var top: float = b.focus_point().y + 0.8 if b.has_method("focus_point") else b.global_position.y + 2.0
		if global_position.y > top or global_position.y < b.global_position.y - 3.0:
			continue
		for c in b.body_circles():
			var away := Vector2(global_position.x - c.x, global_position.z - c.y)
			var gap: float = c.z + RADIUS - away.length()
			if gap > 0.0 and away.length_squared() > 0.0001:
				var n := away.normalized()
				move_and_collide(Vector3(n.x, 0, n.y) * minf(gap, 0.12))
				var into := Vector2(velocity.x, velocity.z).dot(n)
				if into < 0.0:
					velocity -= Vector3(n.x, 0, n.y) * into


## Climbs anything up to STEP that stands in the way, without losing speed.
func _step_up(motion: Vector3) -> bool:
	var length := motion.length()
	if length < 0.0004 or state == "wallrun":
		return false
	var dir := motion / length
	var here := global_transform
	var hit := KinematicCollision3D.new()
	if not test_move(here, dir * (length + 0.03), hit) or hit.get_normal().y > 0.67:
		return false
	var up := STEP
	if test_move(here, Vector3.UP * STEP, hit):
		up = hit.get_travel().y
	if up < 0.03:
		return false
	here.origin.y += up
	var ahead := dir * 0.17
	if test_move(here, ahead, hit):
		ahead = hit.get_travel()
		if ahead.length() < 0.05:
			return false
	here.origin += ahead
	if not test_move(here, Vector3.DOWN * up, hit) or hit.get_normal().y < 0.55:
		return false
	var rise := up + hit.get_travel().y
	if rise < 0.01 or rise > STEP:
		return false
	# The top must be a floor, not the side of a bank.
	var foot := ray(here.origin + dir * 0.12 + Vector3.UP * 0.3, here.origin + dir * 0.12 + Vector3.DOWN * (STEP + 0.3))
	if foot.is_empty() or foot.normal.y < 0.6:
		return false
	global_position.y += rise + 0.004
	step_hold = clampf(0.16 / maxf(length * 120.0, 0.1), 0.035, 0.25)
	return true


## Runs down stairs and off curbs with the feet on the ground instead of flying off.
func _step_down(speed: float, dt: float) -> void:
	var hit := KinematicCollision3D.new()
	if not test_move(global_transform, Vector3.DOWN * (STEP + 0.05), hit):
		return
	var under := ray(global_position + Vector3.UP * 0.3, global_position + Vector3.DOWN * (STEP + 0.25))
	if under.is_empty() or under.normal.y < 0.6:
		return
	global_position.y -= minf(-hit.get_travel().y, maxf(speed, 3.0) * 1.1 * dt)
	step_hold = maxf(step_hold, 0.02)


## Never stuck: unwedges from narrow gaps, climbs back out of walls and from under the ground.
func _stay_free(before: Vector3, dt: float) -> void:
	var ground: float = game.world.terrain.height(global_position.x, global_position.z) if "world" in game else -INF
	if global_position.y < ground - 0.9:
		global_position.y = ground + 0.05
		velocity.y = 0.0
		return
	if not is_on_floor() and step_hold <= 0.0 and state == "air" and hook.state == "none" and global_position.distance_to(before) < 0.0025:
		wedged += dt
		if wedged > 0.12:
			# Held up by steep walls on both sides: treat it as a foothold.
			coyote = COYOTE
			air_jumps = 1
			velocity.y = 0.0
			fall_speed = 0.0
		if wedged > 0.7:
			wedged = 0.0
			_break_free()
	else:
		wedged = 0.0
	safe_wait += dt
	if safe_wait > 0.25:
		safe_wait = 0.0
		if not _fits(global_position, shape.height):
			_break_free()
		elif is_on_floor() and get_floor_normal().y > 0.8:
			safe_pos = global_position


func _break_free() -> void:
	for d in [0.15, 0.35, 0.6, 0.9]:
		for n in [Vector3.UP, Vector3.BACK, Vector3.FORWARD, Vector3.LEFT, Vector3.RIGHT, Vector3(0.7, 0.7, 0), Vector3(-0.7, 0.7, 0), Vector3(0, 0.7, 0.7), Vector3(0, 0.7, -0.7)]:
			if _fits(global_position + n * d, shape.height):
				global_position += n * d
				return
	if safe_pos != Vector3.ZERO:
		global_position = safe_pos
		velocity = Vector3.ZERO


func _ground_accel(dt: float, hv: Vector3, wish: Vector3, target: float) -> Vector3:
	var speed := hv.length()
	if wish.length_squared() > 0.01:
		if speed > target + 0.1 and hv.dot(wish) > 0.0:
			# Over speed after a slide, dash or grapple: steer and bleed it off slowly.
			var dir := hv.normalized().slerp(wish.normalized(), 1.0 - exp(-dt * 8.0))
			return dir * move_toward(speed, target, (9.0 if not crouched else 20.0) * dt)
		var accel := GROUND_ACCEL if hv.dot(wish) >= 0.0 else GROUND_ACCEL * 1.6
		return hv.move_toward(wish * target, accel * dt)
	return hv.move_toward(Vector3.ZERO, GROUND_DECEL * dt)


func _air_accel(dt: float, hv: Vector3, wish: Vector3, target: float) -> Vector3:
	if wish.length_squared() > 0.01:
		var cap := maxf(target, hv.length())
		var nv := hv + wish * AIR_ACCEL * dt
		return nv.limit_length(cap)
	return hv.move_toward(Vector3.ZERO, 1.0 * dt)


func _update_sprint(dt: float, raw: Vector2, grounded: bool) -> void:
	var want := false
	if auto_sprint:
		want = raw.y > 0.6 and absf(raw.x) < 0.85
	else:
		want = sprint_toggle and raw.y > 0.3
		if raw.length() < 0.1:
			sprint_toggle = false
	want = want and not aiming and not crouched and weapons.fire_hold <= 0.0 and drink_left <= 0.0 \
		and state in ["ground", "air", "slide"] and water_immersion < 0.6
	if not grounded and state == "air":
		want = want and sprinting
	sprint_time = sprint_time + dt if want else 0.0
	sprinting = sprint_time > 0.28 or (want and sprinting)
	sprint_amount = move_toward(sprint_amount, 1.0 if sprinting and grounded else 0.0, dt * 5.0)


func _start_slide(hv: Vector3, wish: Vector3) -> void:
	var dir := hv.normalized()
	if wish.length_squared() > 0.04:
		dir = dir.slerp(wish.normalized(), 0.35).normalized()
	var speed := hv.length()
	if slide_boost_cd <= 0.0:
		speed = maxf(speed + SLIDE_BOOST, SLIDE_MIN)
		slide_boost_cd = 1.0
	var v := dir * minf(speed, 24.0)
	velocity.x = v.x
	velocity.z = v.z
	state = "slide"
	slide_time = 0.0
	_set_low(true)
	game.sfx("slide", global_position)
	fx.burst("dust", global_position, Vector3.UP, 10)


func _slide(dt: float, hv: Vector3, wish: Vector3) -> Vector3:
	var n := get_floor_normal() if is_on_floor() else Vector3.UP
	hv += Vector3(n.x, 0, n.z) * GRAVITY_DOWN * 0.9 * dt
	var s := move_toward(hv.length(), 0.0, SLIDE_FRICTION * dt * (1.0 if abilities.on_ice() <= 0.0 else 0.3))
	var dir := hv.normalized() if hv.length_squared() > 0.001 else _forward()
	if wish.length_squared() > 0.04:
		dir = dir.slerp(wish.normalized(), 1.0 - exp(-dt * 1.8)).normalized()
	return dir * minf(s, 26.0)


func _ground_jump(wish: Vector3) -> void:
	var from_slide := state == "slide"
	velocity.y = JUMP_V * (lerpf(1.0, 0.7, clampf(water_immersion, 0.0, 1.0)))
	if from_slide:
		var hv := Vector3(velocity.x, 0, velocity.z)
		hv += (wish if wish.length_squared() > 0.04 else hv.normalized()) * 0.8
		velocity.x = hv.x
		velocity.z = hv.z
	state = "air"
	coyote = 0.0
	jump_cut = true
	dive = false
	game.sfx("jump", global_position, -4.0)


func _start_dash() -> void:
	if dash_charges <= 0 or state in ["down", "fainted", "mantle"]:
		if state == "down" and down_left < 0.7:
			# Roll out of a knockdown.
			down_left = 0.0
			state = "ground"
			iframes = 0.4
			control_lock = 0.0
		return
	var raw := _move_input()
	var wish := (_forward() * raw.y + _right() * raw.x)
	var dir := wish.normalized() if wish.length_squared() > 0.04 else _forward()
	if state == "climb":
		dir = (climb_normal + Vector3.UP * 0.2).normalized()
		state = "air"
	if state == "swim":
		velocity += dir * 7.0
		dash_charges -= 1
		game.sfx("dash", global_position, -4.0)
		return
	_release_hook(false)
	if state in ["glide", "wallrun"]:
		state = "air"
	if state == "slide":
		state = "ground"
	dash_dir = dir
	dash_left = DASH_TIME * lerpf(1.0, float(stat("speed", 1.0)), 0.6)
	dash_carry = Vector2(velocity.x, velocity.z).length()
	iframes = maxf(iframes, DASH_IFRAMES * abilities.iframe_mult())
	if not abilities.free_dash():
		dash_charges -= 1
	abilities.on_dash()
	game.sfx("dash", global_position)
	fx.burst("dust", global_position + Vector3.UP * 0.2, -dir, 10)


func _pushing_wall(wish: Vector3) -> bool:
	if is_on_wall() and get_wall_normal().dot(wish) < -0.3:
		return true
	var chest := global_position + Vector3.UP * 1.1
	var hit := ray(chest, chest + wish.normalized() * (RADIUS + 0.45))
	return not hit.is_empty() and absf(hit.normal.y) < 0.5


## Shape test: can a standing capsule stand with its feet at p?
func _fits(p: Vector3, height := HEIGHT) -> bool:
	var cap := CapsuleShape3D.new()
	cap.radius = RADIUS - 0.04
	cap.height = height - 0.08
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = cap
	q.transform = Transform3D(Basis(), p + Vector3.UP * (height * 0.5 + 0.03))
	q.collision_mask = 1
	q.exclude = [get_rid()]
	return get_world_3d().direct_space_state.intersect_shape(q, 1).is_empty()


func _fits_standing() -> bool:
	if not low:
		return true
	return _fits(global_position)


func _set_low(on: bool) -> void:
	if on == low:
		return
	low = on
	shape.height = LOW_HEIGHT if on else HEIGHT
	collider.position = Vector3.UP * shape.height * 0.5


func _try_mantle(fwd: Vector3, from_air: bool) -> bool:
	var feet := global_position
	var top_limit := 2.45 if from_air or state == "climb" else VAULT
	var probe := feet + fwd * (RADIUS + 0.42)
	var hit := ray(probe + Vector3.UP * (top_limit + 0.3), probe + Vector3.UP * 0.12)
	if hit.is_empty() or hit.normal.y < 0.72:
		return false
	var h: float = hit.position.y - feet.y
	if h < STEP - 0.04 or h > top_limit:
		return false
	# From the ground, only what is too tall for a step and right in front is vaulted.
	if not from_air:
		var shin := feet + Vector3.UP * (STEP + 0.05)
		if step_hold > 0.0 or ray(shin, shin + fwd * (RADIUS + 0.4)).is_empty():
			return false
	# A real wall must stand between us and the ledge, otherwise it is just a slope.
	var knee := feet + Vector3.UP * clampf(h * 0.5, 0.08, 1.0)
	if ray(knee, knee + fwd * (RADIUS + 0.6)).is_empty():
		return false
	var landing: Vector3 = hit.position + Vector3.UP * 0.04 + fwd * 0.12
	if not _fits(landing, LOW_HEIGHT) or not _fits(Vector3(feet.x, landing.y, feet.z), LOW_HEIGHT):
		return false
	mantle_from = feet
	mantle_to = landing
	mantle_dir = fwd
	mantle_t = 0.0
	mantle_time = 0.17 + 0.16 * h / 2.45
	mantle_speed = clampf(Vector2(velocity.x, velocity.z).length(), 4.5, 9.0)
	state = "mantle"
	velocity = Vector3.ZERO
	dash_left = 0.0
	dive = false
	game.sfx("climb", global_position, -3.0)
	return true


func _do_mantle(dt: float) -> void:
	mantle_t = minf(1.0, mantle_t + dt / mantle_time)
	var rise := smoothstep(0.0, 0.62, mantle_t)
	var reach := smoothstep(0.38, 1.0, mantle_t)
	var p := Vector3(lerpf(mantle_from.x, mantle_to.x, reach), lerpf(mantle_from.y, mantle_to.y, rise), lerpf(mantle_from.z, mantle_to.z, reach))
	global_position = p
	if mantle_t >= 1.0:
		state = "ground"
		velocity = mantle_dir * mantle_speed + Vector3.DOWN
		mantle_cd = 0.15
		air_jumps = 1
		was_floor = true
		_set_low(not _fits(global_position))


func _climbable(p: Vector3, n: Vector3) -> bool:
	if climb_rule.is_valid():
		return climb_rule.call(p, n)
	if game and "world" in game and game.world.has_method("climbable"):
		return game.world.climbable(p, n)
	return false


func _try_climb(fwd: Vector3) -> bool:
	if _forward().dot(fwd) < 0.5:
		return false
	var chest := global_position + Vector3.UP * 1.2
	var hit := ray(chest, chest + fwd * (RADIUS + 0.55))
	if hit.is_empty() or absf(hit.normal.y) > 0.35:
		return false
	var n: Vector3 = hit.normal
	if _forward().dot(-n) < 0.5 or not _climbable(hit.position, n):
		return false
	state = "climb"
	climb_normal = Vector3(n.x, 0, n.z).normalized()
	velocity = Vector3.ZERO
	dash_left = 0.0
	dive = false
	air_jumps = 1
	_release_hook(false)
	game.sfx("climb", global_position)
	return true


func _do_climb(dt: float, raw: Vector2) -> void:
	climb_hop = maxf(0.0, climb_hop - dt)
	var n := climb_normal
	var chest := global_position + Vector3.UP * 1.2
	var hit := ray(chest + n * 0.3, chest - n * (RADIUS + 0.7))
	var head_hit := ray(global_position + Vector3.UP * 1.95 + n * 0.3, global_position + Vector3.UP * 1.95 - n * (RADIUS + 0.7))
	if (raw.y > 0.1 or climb_hop > 0.0) and (head_hit.is_empty() or not _climbable(head_hit.position, head_hit.normal)):
		if _try_mantle(-n, true):
			return
	if hit.is_empty() or absf(hit.normal.y) > 0.45 or not _climbable(hit.position, hit.normal):
		if _try_mantle(-n, true):
			return
		state = "air"
		velocity = n * 1.5 + Vector3.UP * (3.0 if raw.y > 0.1 else 0.0)
		return
	climb_normal = climb_normal.slerp(Vector3(hit.normal.x, 0, hit.normal.z).normalized(), 0.25).normalized()
	var side := (-climb_normal).cross(Vector3.UP).normalized()
	var speed := CLIMB_SPEED * float(stat("speed", 1.0)) * float(kit.get("speed", 1.0))
	var move := (Vector3.UP * raw.y + side * raw.x) * speed
	if climb_hop > 0.0:
		move.y = maxf(move.y, 6.5 * climb_hop / 0.3)
	var gap: float = (hit.position as Vector3).distance_to(chest + n * 0.3) - 0.3 - RADIUS
	move += -climb_normal * clampf((gap - 0.06) * 10.0, -2.0, 4.0)
	velocity = move
	if not _controls_locked():
		if take("jump"):
			var look := aim_dir()
			if look.dot(climb_normal) > 0.25 or raw.y < -0.3:
				state = "air"
				velocity = climb_normal * 6.5 + Vector3.UP * 6.2 + Vector3(look.x, 0, look.z) * 2.5
				game.sfx("jump", global_position, -3.0)
				return
			climb_hop = 0.3
			game.sfx("climb", global_position, -2.0)
		if take("slide"):
			state = "air"
			velocity = climb_normal * 1.2
			return
	if raw.y < -0.1 and is_on_floor():
		state = "ground"
		return
	climb_sound += velocity.length() * dt
	climb_phase += velocity.length() * dt * 4.2
	if climb_sound > 0.75:
		climb_sound = 0.0
		game.sfx("climb", global_position, -9.0)
	move_and_slide()
	was_floor = is_on_floor()


func _try_wallrun(hv: Vector3, raw: Vector2) -> bool:
	if hv.length() < 6.0 or raw.y < 0.3 or velocity.y > 5.0 or _clearance(1.2) < 0.45:
		return false
	var chest := global_position + Vector3.UP * 1.1
	for side in [-1.0, 1.0]:
		var hit := ray(chest, chest + _right() * side * (RADIUS + 0.55))
		if hit.is_empty() or absf(hit.normal.y) > 0.2:
			continue
		var n: Vector3 = Vector3(hit.normal.x, 0, hit.normal.z).normalized()
		if wall_ban_left > 0.0 and wall_ban.dot(n) > 0.9:
			continue
		if n.dot(hv.normalized()) > 0.3:
			continue
		state = "wallrun"
		wall_normal = n
		wall_side = side
		wallrun_left = WALLRUN_TIME
		velocity.y = maxf(velocity.y, 1.4)
		air_jumps = 1
		game.sfx("step_stone", global_position, -4.0)
		return true
	return false


func _wallrun(dt: float, hv: Vector3, raw: Vector2) -> Vector3:
	wallrun_left -= dt
	var chest := global_position + Vector3.UP * 1.1
	var hit := ray(chest + wall_normal * 0.2, chest - wall_normal * (RADIUS + 0.7))
	if hit.is_empty() or wallrun_left <= 0.0 or raw.y < 0.1 or absf(hit.normal.y) > 0.25:
		_end_wallrun()
		return hv
	wall_normal = Vector3(hit.normal.x, 0, hit.normal.z).normalized()
	var tangent := Vector3.UP.cross(wall_normal).normalized()
	if tangent.dot(hv) < 0.0:
		tangent = -tangent
	var speed := clampf(maxf(hv.length(), 8.0), 8.0, 14.0)
	var g := 4.0 if wallrun_left > 0.45 else 14.0
	velocity.y = maxf(velocity.y - g * dt, -3.0)
	step_phase += speed * dt * PI / 1.25
	return tangent * speed - wall_normal * 1.5


func _end_wallrun() -> void:
	state = "air"
	wall_ban = wall_normal
	wall_ban_left = 0.45


func _wall_jump() -> void:
	var tangent := Vector3(velocity.x, 0, velocity.z)
	velocity = tangent * 0.9 + wall_normal * 7.0 + Vector3.UP * 7.2
	state = "air"
	wall_ban = wall_normal
	wall_ban_left = 0.45
	air_jumps = 1
	jump_cut = false
	game.sfx("jump", global_position, -2.0)


func _glide(dt: float, hv: Vector3, raw: Vector2) -> Vector3:
	if not held("jump") or _controls_locked():
		state = "air"
		return hv
	var dive_k := clampf(-(pitch) / 0.9, -0.6, 1.0)
	var fall := GLIDE_FALL * float(stat("glide", 1.0)) + maxf(dive_k, 0.0) * 6.0
	velocity.y = move_toward(velocity.y, lift_air - fall, (34.0 if lift_air > 0.0 else 20.0) * dt)
	var speed := GLIDE_SPEED + maxf(dive_k, 0.0) * 7.0 - maxf(-dive_k, 0.0) * 4.0
	if lift_calm:
		speed *= 0.42
	var goal := (_forward() * speed + _right() * raw.x * 3.0) * float(stat("speed", 1.0))
	return hv.lerp(goal, 1.0 - exp(-dt * 2.2))


func _clearance(limit: float) -> float:
	var hit := ray(global_position + Vector3.UP * 0.1, global_position + Vector3.DOWN * limit)
	var ground: float = game.world.terrain.height(global_position.x, global_position.z) if game and "world" in game else -INF
	var floor_y: float = maxf(ground, hit.position.y if not hit.is_empty() else -INF)
	return global_position.y - floor_y


func _landed(fall: float) -> void:
	if knocked_air:
		knocked_air = false
		state = "down"
		down_left = 1.0
		iframes = maxf(iframes, 1.2)
		control_lock = 0.0
		add_trauma(0.4)
		game.sfx("land", global_position)
		fx.burst("dust", global_position, Vector3.UP, 16)
		return
	if fall > 4.0:
		land_dip = clampf(fall * 0.011, 0.03, 0.22)
		game.sfx("land", global_position, clampf(-12.0 + fall * 0.6, -12.0, 2.0))
		if fall > 10.0:
			fx.burst("dust", global_position, Vector3.UP, 14)
			add_trauma(clampf((fall - 10.0) * 0.02, 0.0, 0.3))
	var hspeed := Vector2(velocity.x, velocity.z).length()
	if (dive or held("slide")) and hspeed > 4.0 and not _controls_locked():
		state = "ground"
		_start_slide(Vector3(velocity.x, 0, velocity.z) * (1.0 + minf(fall, 20.0) * 0.012), Vector3.ZERO)
	elif state != "slide":
		state = "ground"
	dive = false
	abilities.on_land(fall)


# --- Grappling hook --------------------------------------------------------------

func anchors() -> Array:
	var out: Array = extra_anchors.duplicate()
	if game and "world" in game and "anchors" in game.world:
		out.append_array(game.world.anchors)
	return out


func grapple_reach() -> float:
	return GRAPPLE_RANGE + float(stat("grapple", 0.0))


## Best hook target from the current aim: an anchor inside a 12° cone, else a surface.
func grapple_target() -> Dictionary:
	var eye := eye_point()
	var dir := aim_dir()
	var best := {}
	var best_score := -INF
	for a in anchors():
		var d: Vector3 = a - eye
		var dist := d.length()
		if dist < 2.5 or dist > grapple_reach():
			continue
		var c := d.normalized().dot(dir)
		if c < 0.978:
			continue
		var score := c - dist * 0.0006
		if score > best_score and ray(eye, a - d.normalized() * 0.6).is_empty():
			best_score = score
			best = {"point": a, "anchor": true}
	if not best.is_empty():
		return best
	var hit := ray(eye, eye + dir * grapple_reach() * 0.8)
	if not hit.is_empty() and eye.distance_to(hit.position) > 2.5:
		return {"point": hit.position + hit.normal * 0.08, "anchor": false}
	return {}


func _grapple_press() -> void:
	if hook.state != "none":
		_release_hook(false)
		return
	if grapple_cooldown > 0.0 or state in ["down", "fainted", "swim", "mantle"]:
		return
	var t := grapple_target()
	if t.is_empty():
		_notice("Rien à agripper")
		game.sfx("dry_fire", global_position, -8.0)
		return
	hook = {"state": "flying", "point": t.point, "anchor": t.anchor, "pos": vm.hand_global(), "time": 0.0, "rope": 0.0}
	if state == "climb":
		state = "air"
	game.sfx("grapple_fire", global_position)


func _hook_update(dt: float) -> void:
	match hook.state:
		"flying":
			var to: Vector3 = hook.point - hook.pos
			var step := HOOK_SPEED * dt
			if to.length() <= step:
				hook.pos = hook.point
				hook.state = "attached"
				hook.rope = (eye_point() - hook.point).length()
				hook.time = 0.0
				game.sfx("grapple_hit", hook.point)
				fx.sparks(hook.point, (eye_point() - hook.point).normalized())
				if is_on_floor():
					velocity.y = maxf(velocity.y, 4.5)
				if state in ["ground", "slide", "glide", "wallrun"]:
					state = "air"
				air_jumps = 1
			else:
				hook.pos += to.normalized() * step
		"attached":
			_rope_physics(dt)


func _rope_physics(dt: float) -> void:
	hook.time += dt
	var center := global_position + Vector3.UP * 1.0
	var to: Vector3 = hook.point - center
	var dist := to.length()
	if dist < 2.2 or hook.time > 4.0:
		_release_hook(true)
		return
	var dir := to / dist
	hook.rope = maxf(hook.rope - REEL * dt, 1.2)
	velocity.y -= GRAVITY_DOWN * 0.8 * dt
	velocity += dir * PULL * dt
	if dist > hook.rope:
		var radial := velocity.dot(dir)
		if radial < 0.0:
			velocity -= dir * radial
		velocity += dir * minf(dist - hook.rope, 3.0) * 10.0 * dt
	# Near the anchor, cap the approach so the release carries us over the edge.
	if dist < 6.0:
		var radial := velocity.dot(dir)
		if radial > 15.0:
			velocity -= dir * (radial - 15.0)
	var raw := _move_input()
	velocity += (_forward() * raw.y + _right() * raw.x).limit_length(1.0) * 9.0 * dt
	velocity = velocity.limit_length(30.0)
	state = "air"


func _release_hook(boost: bool) -> void:
	if hook.state == "none":
		return
	if hook.state == "attached":
		grapple_cooldown = GRAPPLE_COOLDOWN * (0.5 if float(stat("grapple", 0.0)) > 0.0 else 1.0)
		if boost:
			velocity.y = maxf(velocity.y, 0.0) + 5.0
			jump_cut = false
	hook = {"state": "none"}


# --- Water, knockdown --------------------------------------------------------------

func _update_water() -> void:
	water_immersion = 0.0
	water_depth = 0.0
	if game == null or not "world" in game:
		return
	var t = game.world.terrain
	var at := global_position
	water_level = game.world.water_at(at.x, at.z) if game.world.has_method("water_at") else t.WATER
	if at.y > water_level:
		return
	water_depth = water_level - t.height(at.x, at.z)
	if water_level > t.WATER + 0.05:
		# A basin of a place: its bottom is built, not dug in the relief.
		var ray := PhysicsRayQueryParameters3D.create(Vector3(at.x, water_level, at.z), Vector3(at.x, water_level - 12.0, at.z), 1)
		var bottom := get_world_3d().direct_space_state.intersect_ray(ray)
		water_depth = water_level - bottom.position.y if bottom else 12.0
	water_immersion = maxf(0.0, water_level - at.y)
	if state in ["ground", "air", "slide", "glide"] and water_depth > 1.3 and water_immersion > 1.25:
		state = "swim"
		_release_hook(false)
		dive = false
		game.sfx("step_water", global_position)


func _do_swim(dt: float, wish: Vector3) -> void:
	if water_depth < 1.15 or water_immersion < 0.9:
		state = "ground" if is_on_floor() else "air"
		_do_move(dt, Vector2.ZERO, wish)
		return
	var surface: float = water_level - 1.34
	velocity.y = clampf((surface - global_position.y) * 5.0, -3.0, 3.0)
	var hv := Vector3(velocity.x, 0, velocity.z)
	var speed := SWIM_SPEED * float(stat("speed", 1.0)) * float(stat("swim", 1.0)) * (1.3 if _move_input().y > 0.6 else 1.0)
	hv = hv.move_toward(wish * speed, 10.0 * dt)
	velocity.x = hv.x
	velocity.z = hv.z
	aiming = false
	sprinting = false
	if take("jump") and wish.length_squared() > 0.04:
		if _try_mantle(wish.normalized(), true):
			return
		velocity.y = 3.0
	step_phase += hv.length() * dt * PI / 1.6
	move_and_slide()
	was_floor = is_on_floor()


func _do_down(dt: float) -> void:
	velocity.x = move_toward(velocity.x, 0.0, 20.0 * dt)
	velocity.z = move_toward(velocity.z, 0.0, 20.0 * dt)
	velocity.y = maxf(velocity.y - GRAVITY_DOWN * dt, -TERMINAL) if not is_on_floor() else -1.0
	move_and_slide()
	if state == "down":
		down_left -= dt
		if down_left <= 0.0:
			state = "ground"
			iframes = maxf(iframes, 0.3)


func _faint() -> void:
	hp = 0.0
	state = "fainted"
	_interrupt()
	state = "fainted"
	aiming = false
	weapons.cancel_reload()
	game.sfx("faint", global_position)
	add_trauma(0.6)
	if not fainted_sent:
		fainted_sent = true
		fainted.emit()


func _parry() -> void:
	if parry_cd > 0.0 or not can_shoot() and state != "ground":
		return
	parry_left = 0.3
	guard_left = 0.6
	parry_cd = 1.1
	weapons.cancel_draw()


func _parried(from: Vector3) -> void:
	game.sfx("parry", global_position)
	game.hitstop(0.06)
	add_trauma(0.3)
	parry_left = 0.0
	guard_left = 0.4
	iframes = maxf(iframes, 0.25)
	gain_ultimate(6.0)
	fx.sparks(vm.muzzle_global(), -aim_dir())
	fx.flash(vm.muzzle_global(), Color(1, 0.9, 0.6), 3.0, 4.0, 0.15)
	# Riposte on the closest part of whatever struck us.
	var near: Array = game.beasts_near(from, 4.0)
	if not near.is_empty():
		var e: Dictionary = near[0]
		if e.beast.has_method("parried"):
			e.beast.parried()
		strike(e.beast, e.part, 40.0, e.point, {"kind": "melee", "weapon": "Parade", "weak_mult": 1.3, "stagger": 60.0})


## Central hit: every weapon and technique damage goes through here.
func strike(beast, part: String, amount: float, point: Vector3, info: Dictionary) -> Dictionary:
	return weapons.strike(beast, part, amount, point, info)


# --- Footsteps, camera, visuals ---------------------------------------------------

func eye_target() -> float:
	match state:
		"down":
			return 0.5
		"fainted":
			return 0.32
		"swim":
			return 1.62
	return LOW_EYE if low else EYE


func _footsteps(dt: float) -> void:
	var hspeed := Vector2(velocity.x, velocity.z).length()
	if not (is_on_floor() and state in ["ground"]) or hspeed < 0.6:
		if state != "wallrun" and state != "swim":
			return
	var stride := 2.6 if sprinting else (1.7 if crouched else 2.1)
	if state == "ground":
		step_phase += hspeed * dt * TAU / stride
	var index := int(step_phase / PI)
	if index != step_index:
		step_index = index
		var vol := -10.0 if crouched else (-5.0 if sprinting else -8.0)
		game.sfx(_surface_sound(), global_position, vol)


func _surface_sound() -> String:
	if water_immersion > 0.04 or state == "swim":
		return "step_water"
	if state == "wallrun":
		return "step_stone"
	for i in get_slide_collision_count():
		var c := get_slide_collision(i)
		if c.get_normal().y > 0.6:
			var obj := c.get_collider()
			if obj is StaticBody3D and game and "world" in game:
				var t = game.world.terrain
				var plaza: Vector2 = t.PLAZA
				var on_street: bool = t.street(global_position.x, global_position.z) > 0.5
				var on_plaza := Vector2(global_position.x, global_position.z).distance_to(plaza) < 20.0
				return "step_stone" if on_street or on_plaza else "step_grass"
			return "step_stone"
	return "step_grass"


func _process(delta: float) -> void:
	if game == null:
		return
	var frac := Engine.get_physics_interpolation_fraction()
	var body := prev_pos.lerp(cur_pos, frac)
	if snap_camera:
		body = global_position
	var hspeed := Vector2(velocity.x, velocity.z).length()
	var grounded := is_on_floor() and state in ["ground", "slide"]
	eye_now = lerpf(eye_now, eye_target(), 1.0 - exp(-delta * (6.0 if state in ["down", "fainted"] else 14.0)))
	land_dip = lerpf(land_dip, 0.0, 1.0 - exp(-delta * 9.0))
	lift = lerpf(lift, 0.0, 1.0 - exp(-delta * 13.0))
	var motion := 1.0 if camera_motion else 0.0
	var amp := clampf(hspeed / RUN, 0.0, 1.4) if grounded and state == "ground" else 0.0
	if state == "wallrun":
		amp = 0.8
	var ads_k := weapons.ads
	var bob := Vector3(sin(step_phase) * 0.022, sin(step_phase * 2.0) * 0.032, 0) * amp * motion * (1.0 - ads_k * 0.85)
	head.global_position = body + Vector3.UP * (eye_now - land_dip + lift) + _basis_yaw() * bob
	head.rotation = Vector3(0, yaw, 0)
	snap_camera = false
	# Roll: strafe lean, wall-run lean, slide, glide bank, knockdown.
	var lateral := Vector3(velocity.x, 0, velocity.z).dot(_right())
	var target_roll := -lateral * 0.0032 * motion
	match state:
		"wallrun":
			target_roll = wall_side * 0.12 * (0.5 + 0.5 * motion)
		"slide":
			target_roll = 0.05 * motion
		"glide":
			target_roll = clampf(-look_delta.x * 0.004, -0.25, 0.25) * motion
		"down":
			target_roll = 0.35
		"fainted":
			target_roll = 0.6
	roll = lerpf(roll, target_roll, 1.0 - exp(-delta * 8.0))
	trauma = maxf(0.0, trauma - delta * 1.5)
	var shake := trauma * trauma
	var t := clock * 24.0
	var sh := Vector3(shake_noise.get_noise_2d(t, 0.0), shake_noise.get_noise_2d(0.0, t), shake_noise.get_noise_2d(t, t)) * shake
	recoil_pitch = lerpf(recoil_pitch, 0.0, 1.0 - exp(-delta * (5.0 if weapons.fire_hold > 0.0 else 9.0)))
	recoil_yaw = lerpf(recoil_yaw, 0.0, 1.0 - exp(-delta * 8.0))
	camera.rotation = Vector3(pitch + recoil_pitch + sh.x * 0.06, recoil_yaw + sh.y * 0.06, roll + sh.z * 0.09)
	camera.position = Vector3(sh.y, sh.x, 0) * 0.05
	# Field of view: sprint, dash, glide and speed kicks, then aiming.
	var kick := sprint_amount * 4.5 + (6.0 if dash_left > 0.0 else 0.0) + (5.0 if state == "glide" else 0.0)
	kick += clampf((velocity.length() - 12.0) * 0.5, 0.0, 7.0)
	kick *= 0.5 + 0.5 * motion
	var fov_goal := lerpf(base_fov + kick, float(gun.get("ads_fov", 60.0)), ads_k)
	camera.fov = lerpf(camera.fov, fov_goal, 1.0 - exp(-delta * 12.0))
	_viewmodel(delta, hspeed, grounded)
	_props_visual()
	look_delta = Vector2.ZERO


func _basis_yaw() -> Basis:
	return Basis(Vector3.UP, yaw)


func _viewmodel(delta: float, hspeed: float, grounded: bool) -> void:
	vm.ads = weapons.ads
	vm.reload_cycle = reload_progress
	vm.shot_cycle = weapons.shot_cycle()
	vm.melee = weapons.melee_anim
	vm.guard = move_toward(vm.guard, 1.0 if guard_left > 0.0 else 0.0, delta * 9.0)
	vm.sprint = sprint_amount * (1.0 - weapons.ads)
	vm.walk_phase = step_phase
	vm.bob = clampf(hspeed / RUN, 0.0, 1.3) if grounded and state == "ground" else (0.6 if state == "wallrun" else 0.0)
	vm.bob_enabled = camera_motion
	vm.lateral = Vector3(velocity.x, 0, velocity.z).dot(_right())
	vm.vertical = velocity.y
	vm.land = land_dip
	vm.vault = mantle_t if state == "mantle" else 0.0
	vm.crouch = move_toward(vm.crouch, 1.0 if low else 0.0, delta * 6.0)
	vm.draw = weapons.draw
	vm.cast = maxf(0.0, vm.cast - delta * 2.2)
	vm.look = look_delta
	vm.slide = move_toward(vm.slide, 1.0 if state == "slide" else 0.0, delta * 6.0)
	vm.loaded = ammo > 0 and weapons.shot_cycle() > 0.45
	vm.rounds = float(ammo) / maxf(1.0, float(magazine))
	if take("inspect"):
		vm.inspect()
	vm.hook_target = hook.point if hook.state != "none" else Vector3.INF
	var glow: Array = abilities.aura()
	vm.aura = glow[0]
	vm.aura_style = glow[1]
	# The weapon draws back when its muzzle would touch a wall.
	var ahead := ray(camera.global_position, camera.global_position - camera.global_basis.z * 0.95)
	var close := 0.0 if ahead.is_empty() else 1.0 - clampf((camera.global_position.distance_to(ahead.position) - 0.35) / 0.55, 0.0, 1.0)
	wall_near = lerpf(wall_near, close, 1.0 - exp(-delta * 10.0))
	vm.wall = wall_near
	var hands := ""
	var beat := 0.0
	var lowered := 0.0
	match state:
		"climb":
			hands = "climb"
			beat = climb_phase
			lowered = 1.0
		"glide":
			hands = "glide"
			lowered = 1.0
		"swim":
			hands = "swim"
			beat = step_phase * 0.5 + clock * 0.8
			lowered = 1.0
		"mantle":
			hands = "vault"
			beat = mantle_t
			lowered = 1.0
		"down", "fainted":
			lowered = 1.0
	if action_left > 0.0:
		hands = action_name if action_name in ["carve", "gather"] else "rest"
		beat = clock if action_name == "carve" else fposmod((action_total - action_left) / minf(action_total, 1.1), 1.0)
		lowered = 1.0
	elif drink_left > 0.0:
		hands = "drink"
		beat = 1.0 - drink_left / DRINK
		lowered = 0.35
	elif stagger_left > 0.0:
		lowered = 0.45
	elif String(game.get("menu")) == "talk":
		lowered = 1.0          # one does not speak to people over a gun
	elif hushed and not aiming:
		lowered = 1.0
	vm.hands = hands
	vm.hand_clock = beat
	vm.lower = lowered
	vm.animate(delta)


func _props_visual() -> void:
	canopy.visible = state == "glide"
	if canopy.visible:
		canopy.rotation = Vector3(-pitch * 0.15, 0, roll * 0.8)
	var show_rope: bool = hook.state != "none"
	rope.visible = show_rope
	hook_head.visible = show_rope
	if show_rope:
		var a := vm.hand_global()
		var b: Vector3 = hook.pos
		var d := b - a
		if d.length() > 0.05:
			var up := d.normalized()
			var side := up.cross(Vector3.UP if absf(up.y) < 0.95 else Vector3.RIGHT).normalized()
			rope.global_transform = Transform3D(Basis(side, d, side.cross(up)), (a + b) * 0.5)
			hook_head.global_transform = Transform3D(Basis(side, up, side.cross(up)), b)
