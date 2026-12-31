extends SceneTree
## Checks for the creatures of Les Friches (always add --position 9000,9000 when rendering).
##   … -s res://friches/beast_check.gd -- look <dir> <species id> [view ...]      studio portraits, rest pose
##   … -- poses <dir> <species id> [attack or state ...]      six moments of each attack, topple, death, sleep
##   … -- eyes <dir> <species id> [attack or state ...]       the same seen by the hunter, in the real valley (idle: 6 m)
##   … -- final <dir> <species id> [approach attack wounded night]      large pictures in the valley
##   … -- walk <dir> <species id> [speed ...]      gaits: four moments per speed, and how far planted feet slip
## Without a window (add --headless --fixed-fps 60), each prints BEAST PASS or BEAST FAIL:
##   … -- moves <species id>          every attack against a prey that stands still, then one that dodges
##   … -- fight <species id> [dps]    a whole hunt with a scripted hunter: moods, parts, flights, carving, duration
##   … -- rules <species id>          contract, conditions, parry, extra keys of take_hit
##   … -- far <species id>            the wide map: distant creatures think less often, keep to their country
##   … -- duel <species id> <species id> [rounds]      a quarrel over territory: course, blows, who runs, what stops it
##   … -- rodeurs      the real game: two masters of neighbouring territories end up meeting (--fixed-fps 60)
## With a window:   … -- querelle <dir> <species id> <species id> [seconds]      the same, seen from 9 and from 40 m
## Views: side q head front back eye mane top

const Model := preload("res://friches/beast_model.gd")
const Looks := preload("res://friches/beast_looks.gd")
const Species := preload("res://friches/species.gd")
const Rig := preload("res://friches/beast_rig.gd")
const Moves := preload("res://friches/beast_moves.gd")
const Beast := preload("res://friches/beast.gd")
const Fx := preload("res://friches/beast_fx.gd")
const STEP := 1.0 / 60.0
const OPEN := Vector3(2, 0, 74)          # the widest clear ground of the valley, 24 m around

var args := PackedStringArray()


func _initialize() -> void:
	args = OS.get_cmdline_user_args()
	match args[0] if args.size() > 0 else "test":
		"look": look.call_deferred()
		"walk": walk.call_deferred()
		"moves": moves.call_deferred()
		"fight": fight.call_deferred()
		"rules": rules.call_deferred()
		"reach": reach.call_deferred()
		"far": far.call_deferred()
		"poses": poses.call_deferred()
		"eyes": eyes.call_deferred()
		"final": final.call_deferred()
		"duel": quarrel.call_deferred()
		"querelle": quarrel_seen.call_deferred()
		"rodeurs": roamers_meet.call_deferred()


func studio() -> Camera3D:
	var we := WorldEnvironment.new()
	var env := Environment.new()
	var sky := Sky.new()
	var sm := ProceduralSkyMaterial.new()
	sm.sky_top_color = Color(0.55, 0.63, 0.72)
	sm.sky_horizon_color = Color(0.86, 0.87, 0.83)
	sm.ground_bottom_color = Color(0.30, 0.31, 0.26)
	sm.ground_horizon_color = Color(0.62, 0.62, 0.56)
	sm.sun_angle_max = 2.0
	sky.sky_material = sm
	env.sky = sky
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.9
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.ssao_enabled = true
	env.ssao_radius = 1.2
	env.glow_enabled = true
	env.glow_intensity = 0.4
	we.environment = env
	root.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-38, -145, 0)
	sun.light_color = Color(1.0, 0.94, 0.85)
	sun.light_energy = 2.6
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 40.0
	root.add_child(sun)
	var floor := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(120, 120)
	floor.mesh = plane
	var fm := StandardMaterial3D.new()
	fm.albedo_color = Color(0.40, 0.39, 0.34)
	fm.roughness = 0.95
	floor.material_override = fm
	root.add_child(floor)
	var cam := Camera3D.new()
	cam.near = 0.05
	root.add_child(cam)
	cam.current = true
	root.msaa_3d = Viewport.MSAA_4X
	return cam


## The real valley follows the eye (ground, grass, light): the game tells it so every frame.
func _process(delta: float) -> bool:
	if filmed:
		stage.world.update_fx(stage.cam, delta)
	return false


func snap(path: String, wait := 6) -> void:
	for i in wait:
		await process_frame
	await RenderingServer.frame_post_draw
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	root.get_texture().get_image().save_jpg(path, 0.9)
	print("image ", path)


func views(m: Model) -> Dictionary:
	var h: float = m.info.height
	var l: float = m.info.length
	var eye := Model.vec(m.info.eyes[0].at)
	var head := m.origin[m.bones["head"]].lerp(Model.vec(m.info.mouth), 0.45)
	return {
		"side": [Vector3(-l * 1.25, h * 0.55, 0), Vector3(0, h * 0.48, 0), 45.0],
		"q": [Vector3(-l * 0.72, 1.75, -l * 0.95), Vector3(0, h * 0.46, -l * 0.08), 50.0],
		"front": [Vector3(0.5, 1.7, head.z - 6.0), Vector3(0, h * 0.5, 0), 60.0],
		"head": [head + Vector3(-1.9, 0.15, -2.1), head, 45.0],
		"mane": [m.origin[m.bones[m.info.neck[0]]].lerp(head, 0.35) + Vector3(-1.35, -0.1, -0.55), m.origin[m.bones[m.info.neck[0]]].lerp(head, 0.35), 60.0],
		"eye": [eye + Vector3(-0.75, 0.10, -0.75), eye, 45.0],
		"snapped": [head + Vector3(-1.0, 0.25, -1.9), head + Vector3(0, -0.1, 0), 50.0],
		"back": [Vector3(l * 0.75, h * 1.05, l * 0.85), Vector3(0, h * 0.45, 0), 50.0],
		"top": [Vector3(-l * 0.45, h * 1.75, -l * 0.35), Vector3(0, h * 0.75, 0), 50.0],
	}


func look() -> void:
	var out := args[1]
	var sid := int(args[2])
	var cam := studio()
	var t0 := Time.get_ticks_msec()
	var m := Model.new()
	m.build(Species.by_id(sid).key)
	Looks.dress(m, 2)
	root.add_child(m)
	var tris := 0
	for k in m.meshes:
		for s in m.meshes[k].mesh.get_surface_count():
			tris += m.meshes[k].mesh.surface_get_array_index_len(s) / 3
	print("%s : %d ms, %d triangles" % [m.key, Time.get_ticks_msec() - t0, tris])
	var all := views(m)
	var want: Array = Array(args.slice(3)) if args.size() > 3 else all.keys()
	for v in want:
		if v == "snapped":                 # tusks, mandibles, horns broken short
			for n in Model.SNAP:
				m.snap_horn(n)
		cam.position = all[v][0]
		cam.look_at(all[v][1])
		cam.fov = all[v][2]
		await snap(out.path_join("%s_%s.jpg" % [m.key, v]))
	quit()


## Walks a creature in the studio at several speeds; measures the slip of planted feet.
func walk() -> void:
	var out := args[1]
	var cam := studio()
	var body := Node3D.new()
	root.add_child(body)
	var m := Model.new()
	m.build(Species.by_id(int(args[2])).key)
	Looks.dress(m, 1)
	body.add_child(m)
	var rig := Rig.new()
	rig.setup(m, body, func(_x, _z): return 0.0)
	var speeds: Array = Array(args.slice(3)).map(func(x): return float(x)) if args.size() > 3 else [0.0, 2.0, 6.0, 12.0]
	var h: float = m.info.height
	var l: float = m.info.length
	for sp in speeds:
		var gap := 0.0
		var frames := 0
		var planted := 0
		var seen := 0
		var held := {}
		var slips := PackedFloat32Array()
		for i in 220:
			body.position += -body.global_basis.z * sp / 60.0
			if sp > 0.0 and i > 130:
				body.rotation.y += 0.004
			rig.update(1.0 / 60.0)
			if i > 60:
				for k in rig.legs.size():
					var leg = rig.legs[k]
					seen += 1
					if leg.t < 0.0:
						planted += 1
						var toe: Vector3 = m.skel.global_transform * m.skel.get_bone_global_pose(leg.ids[3]).origin
						var err := Vector2(toe.x - leg.plant.x, toe.z - leg.plant.z).length()
						gap = maxf(gap, err)
						if held.has(k):
							slips.append(toe.distance_to(held[k]) * 60.0)
							frames += 1
						held[k] = toe
					else:
						held.erase(k)
			if i in [150, 160, 170, 180]:
				var at := body.position + Vector3(0, h * 0.45, 0)
				cam.position = at + body.global_basis * Vector3(-l * 1.05, h * 0.10, -l * 0.35)
				cam.look_at(at)
				cam.fov = 45.0
				await snap(out.path_join("walk_%s_%d_%d.jpg" % [m.key, roundi(sp * 10.0), i]), 2)
		slips.sort()
		var stat := "NON MESURE"
		if frames > 0:
			stat = "median %.2f, p95 %.2f, max %.2f m/s" % [slips[frames / 2], slips[int(frames * 0.95)], slips[frames - 1]]
		# a slip of 0 means nothing without contact: print how long the feet really hold the ground
		print("%s %.1f m/s : %s, appui %d %% (voulu %d %%), %d paires mesurees, glissement %s, ecart pied-ancre max %.3f m, periode %.2f s" % [m.key, sp, rig.gait,
			100 * planted / maxi(seen, 1), roundi(rig.duty * 100.0) if sp > 0.0 else 100, frames, stat, gap, rig.period])
	quit()


# ---------------------------------------------------------------- without a window

## Scripted hunter with the body, the speed and the dash of player.gd (hurt, hurt_capsule).
class Bot extends Node3D:
	var hp := 300.0
	var max_hp := 300.0
	var game
	var vel := Vector3.ZERO
	var safe := 0.0          # invulnerable (dash, getting up)
	var stun := 0.0
	var dash := 0.0
	var dash_dir := Vector3.ZERO
	var dash_cool := 0.0
	var hop := 0.0
	var high := 0.0
	var hits := []           # [damage, knock]
	var faints := 0
	var state := "walk"

	func hurt(amount: float, _source = null, knock := 0) -> bool:
		if safe > 0.0:
			return false
		hits.append([amount, knock])
		hp -= amount
		stun = [0.0, 0.5, 1.3, 0.7][knock]
		safe = [0.12, 0.6, 1.9, 0.9][knock]
		if hp <= 0.0:
			faints += 1
			hp = max_hp
			safe = 4.0
		return true

	func hurt_capsule() -> Array:
		return [global_position + Vector3.UP * 0.35, global_position + Vector3.UP * 1.45, 0.35]

	func roll(dir: Vector3) -> bool:
		if dash_cool > 0.0 or stun > 0.0:
			return false
		dash = 0.2
		dash_dir = dir
		dash_cool = 1.0
		safe = maxf(safe, 0.18)
		return true

	func jump() -> void:
		if high <= 0.0 and stun <= 0.0:
			hop = 7.2

	func move(want: Vector3, dt: float) -> void:
		stun -= dt
		safe -= dt
		dash_cool -= dt
		var v := want if stun <= 0.0 else Vector3.ZERO
		if dash > 0.0:
			dash -= dt
			v = dash_dir * 21.0
		vel = vel.move_toward(v, (60.0 if dash <= 0.0 else 900.0) * dt)
		var next := global_position + vel * dt
		if game.world.walkable(next):
			global_position = next
		elif game.world.walkable(global_position + Vector3(vel.x, 0, 0) * dt):
			global_position += Vector3(vel.x, 0, 0) * dt
		elif game.world.walkable(global_position + Vector3(0, 0, vel.z) * dt):
			global_position += Vector3(0, 0, vel.z) * dt
		hop -= 19.0 * dt
		high = maxf(0.0, high + hop * dt)
		if high <= 0.0:
			hop = 0.0
		global_position.y = game.world.terrain.height(global_position.x, global_position.z) + high


var filmed := false
var stage
var bot
var fails := PackedStringArray()


func expect(ok: bool, text: String) -> void:
	if not ok:
		fails.append(text)
		print("  FAUX  ", text)


func verdict(name: String) -> void:
	print("%s %s%s" % ["BEAST PASS" if fails.is_empty() else "BEAST FAIL", name, "" if fails.is_empty() else " : " + ", ".join(fails)])
	quit(0 if fails.is_empty() else 1)


func arena(id: int, at := OPEN) -> Node3D:
	if stage == null:
		seed(int(args[3]) if args.size() > 3 and args[0] == "moves" else 11)
		root.set_meta("quality", 0)
		set_meta("quality", 0)
		stage = preload("res://friches/stage.gd").new()
		root.add_child(stage)
		bot = Bot.new()
		bot.game = stage
		stage.add_child(bot)
		stage.player = bot
	var b := Beast.new()
	b.set_meta("manual", true)
	stage.add_child(b)
	stage.add_beast(b)
	b.setup(stage, id, at)
	b.fx.set_meta("manual", true)
	return b


## One attack at a time, from a distance it accepts.
func moves() -> void:
	var id := int(args[1])
	var b = arena(id)
	var plaza := OPEN
	print("%-20s %6s %6s | %s" % ["attaque", "annonce", "duree", "immobile : touche, degats, 1er coup | esquive : touche | fenetre de riposte"])
	for m in Moves.of(b.key):
		if Array(args).any(func(w): return w.begins_with("only=")) and not "only=" + m.id in args:
			continue
		var got := [0, 0]
		var dealt := 0.0
		var first := 99.0
		var last_hit := 0.0
		var length := 0.0
		const TRIES := 12
		for mode in 2:
			for k in TRIES:
				reset(b, plaza)
				if m.get("rage", false):
					b.enraged = true
					b.rage_left = 999.0
				if m.get("air", false):
					b.aloft = true
					b.alt = 8.5
					b.rig.flying = 1.0
				var far: float = minf(m.far, 26.0 if b.species.get("flying", false) or m.far > 20.0 else m.far)
				var d: float = lerpf(maxf(m.near + 0.3, 1.4 if b.small else 3.4), far * 0.86, (k + 0.5) / TRIES)
				var a: float = 0.0
				if m.get("behind", false):
					a = PI
				elif m.arc < 3.0:
					a = lerpf(-m.arc, m.arc, fmod(k * 0.37, 1.0)) * 0.7
				else:
					a = k * 1.7
				var side := Vector3(-sin(a), 0, -cos(a)).rotated(Vector3.UP, b.rotation.y)
				bot.global_position = b.grounded(b.position + side * d)
				bot.hits.clear()
				bot.hp = 1e9
				bot.max_hp = 1e9
				bot.stun = 0.0
				bot.dash_cool = 0.0
				b.prey_last = Vector3.INF
				b.prey_vel = Vector3.ZERO
				b.begin(m)
				var t := 0.0
				var end := 0.0
				while t < 16.0:
					t += STEP
					bot.safe = maxf(bot.safe, 0.0)
					bot.move(dodge(b, mode) if mode == 1 else Vector3.ZERO, STEP)
					if mode == 0:
						bot.stun = 0.0
					var n: int = bot.hits.size()
					b.tick(STEP)
					b.fx.tick(STEP)
					if bot.hits.size() > n:
						if n == 0:
							first = minf(first, t)
						if mode == 0:
							last_hit = maxf(last_hit, t)
					if b.attack.get("id", "") != m.id and end == 0.0:
						end = t
						b.state = "hold"        # no other attack while its projectiles are still flying
					if end > 0.0 and t > end + 0.5 and b.fx.shots.is_empty() and b.fx.strikes.is_empty() and b.fx.waves.is_empty() and b.fx.clouds.is_empty():
						break
				length = maxf(length, end)
				if not bot.hits.is_empty():
					got[mode] += 1
				if "why" in args:
					print("    %s mode %d : distance %.1f, angle %.2f, touche %d, fin a %.1f m de la proie, etat %s, %.1f s" % [m.id, mode, d, a, bot.hits.size(), b.gap(), b.state, t])
				if mode == 0:
					for h in bot.hits:
						dealt += h[0]
		var warn: float = m.warn / b.tempo()
		print("%-20s %5.2f s %5.2f s | %2d/%d, %3d pv en moyenne, premier coup a %.2f s | %2d/%d | %.2f s" % [m.name, warn, length, got[0], TRIES, roundi(dealt / maxi(got[0], 1)), first, got[1], TRIES, maxf(0.0, m.dur - end_of_danger(m)) / b.tempo()])
		expect(got[0] >= TRIES / 3, "%s ne touche presque jamais une proie immobile" % m.name)
		expect(got[1] <= TRIES / 3, "%s ne s'esquive pas (%d/%d)" % [m.name, got[1], TRIES])
		expect(first >= (0.38 if b.small else 0.5), "%s frappe sans annonce (%.2f s)" % [m.name, first])
	verdict("attaques " + b.key)


func end_of_danger(m: Dictionary) -> float:
	var t: float = m.warn
	for h in m.get("hit", []):
		t = maxf(t, h[1])
	for q in m.get("push", []):
		t = maxf(t, minf(q[1], m.dur))
	return t


func reset(b, at: Vector3) -> void:
	b.fx.clear()
	b.state = "combat"
	b.attack = {}
	b.jump = {}
	b.aloft = false
	b.alt = 0.0
	b.fall = 0.0
	b.hidden = 0.0
	b.held = null
	b.phase = 0
	b.enraged = false
	b.tired = 0.0
	b.anger = 0.0
	b.stagger = 0.0
	b.speed = 0.0
	b.rig.sunk = 0.0
	b.rig.flying = 0.0
	b.rig.airborne = false
	b.rig.stop()
	b.rig.base = b.pose("combat")
	b.position = b.grounded(at)
	b.rotation.y = 0.4
	b.rig.snap()
	for i in 20:
		b.rig.update(STEP)
	b.place_boxes()


## What a decent hunter does: stands ready, reads the announce, dashes when the blow leaves,
## and walks out of the marked ground. Returns the wanted velocity.
func dodge(b, _mode := 1) -> Vector3:
	var me: Vector3 = bot.global_position
	var to: Vector3 = me - b.position
	to.y = 0.0
	var out: Vector3 = to.normalized() if to.length() > 0.1 else Vector3.RIGHT
	var side: Vector3 = out.cross(Vector3.UP) * (1.0 if fmod(b.age, 14.0) < 7.0 else -1.0)
	var want := Vector3.ZERO
	# marked ground
	for s in b.fx.strikes:
		var from: Vector3 = me - s.at
		from.y = 0.0
		if b.last_attack in ["arc", "slam"]:       # a line of blows is left sideways
			from = side * maxf(absf(from.dot(side)), 0.2) * (1.0 if from.dot(side) >= 0.0 else -1.0)
		if from.length() < s.r + 1.0:
			want += (from.normalized() if from.length() > 0.15 else side) * 8.5
			if s.t > s.delay - 0.22 and s.t < s.delay and from.length() < s.r + 0.4:
				bot.roll(from.normalized() if from.length() > 0.15 else side)
	for w in b.fx.waves:
		var from: Vector3 = me - w.at
		from.y = 0.0
		var left: float = from.length() - w.r
		if left > 0.0 and left < 13.0 * 0.24:
			bot.jump()
	for c in b.fx.clouds:
		var from: Vector3 = me - c.at
		from.y = 0.0
		if from.length() < c.r + 1.6:
			want += (from.normalized() if from.length() > 0.15 else side) * 8.5
	for s in b.fx.shots:
		if s.get("wait", 0.0) > 0.0:
			continue
		if s.homing > 0.0 and s.p.distance_to(me) < 12.0:      # what follows turns badly: keeps running across
			want += (me - s.p).cross(Vector3.UP).normalized() * 8.5 * signf((me - s.p).cross(Vector3.UP).dot(side) + 0.001)
		var rel: Vector3 = me + Vector3.UP - s.p
		var v: Vector3 = s.v
		var t: float = rel.dot(v) / maxf(v.length_squared(), 0.1)
		if t > 0.0 and t < 0.34 and (s.p + v * t).distance_to(me + Vector3.UP) < 2.2:
			bot.roll(side)
			want += side * 8.5
	var m: Dictionary = b.attack
	if not m.is_empty():
		var t: float = b.clock * b.tempo()
		for h in m.get("hit", []):
			if t > h[0] - 0.34 and t < h[1] and to.length() < 13.0:
				if to.length() < 7.5 and not m.get("push", []).any(func(q): return q[2] > 9.0 or q[3] == "leap"):
					bot.roll((out + side * 0.25).normalized())      # out of a sweep
				else:
					bot.roll(side)                                    # across a charge
				want += side * 6.0 + out * 4.0
		if t < m.warn and to.length() < 8.0 and not m.has("script"):
			want += out * 6.0 + side * 2.0
		if m.id == "tumble":                 # gets clear of its path, and rolls when it is close
			if t > 1.0 and b.phase < 2:
				want += side * 9.0
				if to.length() < 6.5 and b.phase == 1:
					bot.roll(side)
		if m.id == "bunker" and b.phase == 1 and to.length() < 5.0:
			want += out * 7.0
		if m.id == "hammer" and b.phase < 2 and t > 0.8:      # leaves the spot it aims at
			want += side * 9.0
			if t > 1.08:
				bot.roll(side)
		if m.id == "breath" and t > 1.2 and b.phase < 2:       # the head turned to one side: runs ahead of the flame
			var off: float = lerpf(0.80, -0.80, clampf((t - 1.45) / 1.5, 0.0, 1.0)) * b.strafe - b.angle_to(me)
			var along: Vector3 = out.rotated(Vector3.UP, -PI * 0.5 * signf(b.strafe))
			if absf(off) < 0.35:
				bot.roll(along)
			return along * 9.0
		if m.id == "plunge" and b.phase in [1, 2, 3]:
			want += side * 9.0
			if b.phase == 2 and to.length() < 7.0:
				bot.roll(side)
		if m.id in ["charge", "gore", "dive", "clamp", "pounce", "zigzag", "nip", "trail"]:
			want += side * 8.5
			if to.length() < 9.0 and t > m.warn - 0.1 and (m.id != "dive" or b.alt < 5.0):
				bot.roll(side)
		if m.id == "gust" and t < 1.6:
			if t > 0.7:
				bot.roll(side)
			return side * 9.0
		if m.id == "burrow" and b.phase >= 2:
			want += side * 6.0
	return want.limit_length(9.0)


## A whole hunt.
func fight() -> void:
	var id := int(args[1])
	var dps := float(args[2]) if args.size() > 2 else 220.0
	var spec: Dictionary = Species.by_id(id)
	var b = arena(id, HOMES.get(id, Vector3(0, 0, 0)))
	seed(int(args[3]) if args.size() > 3 else 5)          # after the world, which draws its own lots
	var z: Dictionary = b.zone_of(spec.zone)
	if not z.is_empty():
		b.position = b.nearest_free(Vector3(z.center.x, 0, z.center.y))
	b.rig.snap()
	bot.global_position = b.nearest_free(b.position + Vector3(18, 0, 6))
	var clock := 0.0
	var fighting := 0.0
	var moods := {}
	var used := {}
	var touched := {}
	var breaks := []
	var rages := 0
	var log_t := {}
	var died := [false]
	var now_s := [0.0]
	var last := ""
	var worst := INF
	var wet := 0
	var steps := 0
	var pain := 0.0
	var weak_share := 0.0
	var shots := 0
	var trigger := 0.0
	var clip := 0.0
	b.died.connect(func(): died[0] = true)
	b.part_broken.connect(func(l): breaks.append("%s %d s" % [l, now_s[0]]))
	b.enraged_changed.connect(func(on): log_t["rage"] = log_t.get("rage", 0) + (1 if on else 0))
	b.struck.connect(func(a): touched[a] = touched.get(a, 0) + 1)
	var t0 := Time.get_ticks_msec()
	while clock < 1700.0 and not died[0]:
		clock += STEP
		now_s[0] = clock
		steps += 1
		var to: Vector3 = b.position - bot.global_position
		to.y = 0.0
		var d := to.length()
		var want := dodge(b)
		if want.length() < 0.5:
			if d > 42.0:
				var r: PackedVector3Array = stage.world.route(bot.global_position, b.position) if steps % 30 == 0 or bot.get_meta("route", PackedVector3Array()).is_empty() else bot.get_meta("route")
				while r.size() > 1 and Vector2(r[0].x - bot.global_position.x, r[0].z - bot.global_position.z).length() < 3.0:
					r.remove_at(0)
				bot.set_meta("route", r)
				if r.size() > 0:
					want = (r[0] - bot.global_position)
					want.y = 0.0
					want = want.normalized() * 9.0
			elif d > (6.0 if fmod(clock, 40.0) < 18.0 else 20.0):      # by turns at close quarters and at range
				want = to.normalized() * 7.0
			elif d < (3.6 if fmod(clock, 40.0) < 18.0 else 9.0):
				want = -to.normalized() * 6.0
			elif fmod(clock, 40.0) < 9.0:                  # runs round it
				want = to.normalized().cross(Vector3.UP) * 9.0 + to.normalized() * (d - 4.5) * 2.0
			else:
				want = to.normalized().cross(Vector3.UP) * (3.5 if fmod(clock, 9.0) < 4.5 else -3.5)
		bot.move(want, STEP)
		bot.hp = minf(bot.max_hp, bot.hp + 4.0 * STEP)
		if bot.hp < 90.0:
			bot.hp = minf(bot.max_hp, bot.hp + 150.0)       # drinks
			bot.stun = 0.9
			log_t["potions"] = log_t.get("potions", 0) + 1
		# shoots: a quarter of the time is lost aiming badly, moving, reloading
		trigger -= STEP
		if trigger <= 0.0 and bot.stun <= 0.0 and bot.dash <= 0.0 and d < 60.0:
			trigger = 0.25
			var aim := target(b)
			if not aim.is_empty() and randf() < 0.75:
				var part: Dictionary = spec.parts[aim.part]
				var a: Dictionary = b.take_hit(aim.part, dps * 0.25, aim.center, {"kind": "blast" if aim.part in ["shell", "plates"] and randf() < 0.35 else "shot", "weak_mult": 1.5, "gun": true, "stagger": 5.5, "dir": to.normalized()})
				pain += a.damage
				shots += 1
				weak_share += 1.0 if part.get("weak", false) else 0.0
		var before: String = b.attack.get("id", "")
		var was: float = b.clock
		b.tick(STEP)
		b.fx.tick(STEP)
		var now: String = b.attack.get("id", "")
		if now != "" and (now != before or b.clock < was):
			used[now] = used.get(now, 0) + 1
		if b.state != last and "why" in args and not (b.state in ["combat", "attack"] and last in ["combat", "attack"]):
			print("    %4d s %-7s -> %-7s %5.0f pv, distance %3.0f m, monstre %s, joueur %s, zone %s, vol %s" % [clock, last, b.state, b.hp, d, Vector2i(int(b.position.x), int(b.position.z)), Vector2i(int(bot.global_position.x), int(bot.global_position.z)), b.zone_at(b.position), b.aloft])
		if b.state != last:
			moods[b.state] = moods.get(b.state, 0) + 1
			last = b.state
		if b.state in ["combat", "attack", "flinch", "topple"]:
			fighting += STEP
		worst = minf(worst, Vector2(b.position.x, b.position.z).distance_to(stage.world.terrain.CAMP))
		if not stage.world.walkable(b.position) and not b.aloft and b.hidden < 0.5 and b.jump.is_empty():
			wet += 1
			if "why" in args and wet % 300 == 1:
				print("    hors du praticable : %s %s, sortie %s, %.1f s, alt %.1f, chute %.1f" % [b.state, b.position, b.way_out, b.inside, b.alt, b.fall])
		if not b.position.is_finite():
			expect(false, "position infinie")
			break
		if steps % 9000 == 0:
			await process_frame
	var real := Time.get_ticks_msec() - t0
	print("%s : %d pv, tue en %d min %02d s (combat %d %%), %.0f degats/s recus, %d %% de tirs sur points faibles" % [spec.name, spec.hp, int(clock / 60.0), int(clock) % 60, 100 * fighting / clock, pain / clock, 100 * weak_share / maxi(shots, 1)])
	print("  attaques ", used)
	print("  coups portes ", touched, " ; joueur touche ", bot.hits.size(), " fois, potions ", log_t.get("potions", 0), ", evanoui ", bot.faints)
	print("  humeurs ", moods, " ; rages ", log_t.get("rage", 0))
	print("  parties ", breaks)
	print("  plus pres du camp %.0f m ; images hors du praticable %d ; %.2f ms par image" % [worst, wet, real / float(steps)])
	expect(died[0], "%s ne meurt pas" % spec.name)
	if not spec.small:
		expect(clock > 300.0 and clock < 660.0, "duree %d s hors de 5-11 min" % clock)
		for m in Moves.of(b.key):
			expect(used.has(m.id), "attaque jamais vue : " + m.name)
		expect(log_t.get("rage", 0) > 0, "jamais enrage")
		expect(moods.get("topple", 0) > 0, "jamais renverse")
		expect(moods.get("flee", 0) >= 2, "ne change pas de zone")
		expect(moods.get("flinch", 0) > 0, "ne chancelle jamais")
		for p in b.parts_status():
			expect(p.broken, "partie intacte : " + p.label)
	expect(worst > 27.0, "entre dans le campement")
	expect(wet < steps * 0.01, "marche hors du praticable")
	# death, then carving
	for i in 240:
		b.tick(STEP)
		b.fx.tick(STEP)
	expect(b.state == "dead" and b.hp <= 0.0, "etat final")
	var yields := []
	var guard := 0
	while not b.carve_points().is_empty() and guard < 20:
		guard += 1
		var c: Dictionary = b.carve_points()[0]
		expect(c.at.distance_to(b.position) < 14.0 or c.id == "tail", "depecage trop loin")
		yields.append_array(b.carve(c.id))
	print("  depecage ", yields)
	expect(yields.size() >= 1 and guard < 20, "rien a depecer")
	verdict("chasse " + b.key)


## Aims at what can be broken first, then at the weak points.
func target(b) -> Dictionary:
	var list: Array = b.hitboxes()
	if list.is_empty():
		return {}
	var open := []
	var weak := []
	for h in list:
		var d: Dictionary = b.species.parts[h.part]
		if d.has("brk") and not b.broken.has(h.part) or d.has("sever") and not b.severed:
			open.append(h)
		if d.get("weak", false):
			weak.append(h)
	var r := randf()
	if r < 0.30 and not open.is_empty():
		return open[randi() % open.size()]
	if r < 0.62 and not weak.is_empty():
		return weak[randi() % weak.size()]
	return list[randi() % list.size()]


func run_for(b, seconds: float) -> void:
	for i in int(seconds * 60.0):
		b.tick(STEP)
		b.fx.tick(STEP)


## Contract of CONTRAT.md, conditions, parry, extra keys.
func rules() -> void:
	var id := int(args[1])
	var b = arena(id)
	bot.global_position = b.grounded(b.position + Vector3(4, 0, -9))
	reset(b, OPEN)
	bot.hp = 1e9
	var spec: Dictionary = b.species
	for k in ["id", "name", "title", "zone", "small", "materials", "breaks", "hp", "key"]:
		expect(spec.has(k), "species." + k)
	for f in ["setup", "hitboxes", "take_hit", "body_circles", "focus_point", "parts_status", "carve_points", "carve", "apply_status", "parried"]:
		expect(b.has_method(f), "fonction " + f)
	for h in b.hitboxes():
		expect(spec.parts.has(h.part) and h.radius > 0.05 and h.center.distance_to(b.position) < 14.0, "zone " + h.part)
	var seen := {}
	for h in b.hitboxes():
		seen[h.part] = true
	for k in spec.parts:
		expect(seen.has(k) or spec.parts[k].has("hidden"), "aucune sphere pour " + k)
	for k in spec.breaks:
		expect(spec.parts.has(k) and (spec.parts[k].has("brk") or spec.parts[k].has("sever")), "breaks." + k)
	expect(b.body_circles().size() > 0, "body_circles vide")
	var a: Dictionary = b.take_hit("body", 100.0, b.focus_point(), {"kind": "shot"})
	expect(a.has("damage") and a.has("weak") and a.has("broken") and a.has("severed") and a.damage > 20, "reponse de take_hit")
	if spec.small:
		expect(b.carve_points().is_empty(), "depecage avant la mort")
		b.hp = b.max_hp
	# freeze: it really stops, and less and less long
	var spans := []
	for i in 4:
		reset(b, OPEN)
		b.apply_status("freeze", 1.0, 2.4)
		var n := 0
		var skull: Vector3 = b.rig.at("head", Vector3.ZERO)
		var moved := 0.0
		while b.frozen > 0.0 and n < 400:
			b.tick(STEP)
			moved = maxf(moved, b.rig.at("head", Vector3.ZERO).distance_to(skull)) if b.frozen > 0.0 else moved
			n += 1
		spans.append(snappedf(n / 60.0, 0.01))
		expect(moved < 0.001, "bouge en etant gele (%.3f m)" % moved)
	print("  gel 2,4 s, quatre fois de suite : ", spans)
	expect(spans[0] > 0.8, "gel sans effet")
	expect(spec.small or spans[3] < spans[0] * 0.5, "pas de resistance au gel")
	# root: the feet stay
	reset(b, OPEN)
	bot.global_position = b.grounded(b.position + Vector3(0, 0, 24))
	b.rest = 99.0
	b.apply_status("root", 1.0, 3.0)
	var held: float = b.root_left
	var at: Vector3 = b.position
	run_for(b, held - 0.1)
	print("  racines 3 s : tenu %.2f s, deplace de %.2f m" % [held, b.position.distance_to(at)])
	expect(held > 0.9 and b.position.distance_to(at) < 0.05, "les racines ne tiennent pas")
	# slow
	reset(b, OPEN)
	b.apply_status("slow", 0.45, 0.6)
	expect(b.slow > 0.1, "ralentissement sans effet")
	run_for(b, 0.8)
	expect(b.slow == 0.0, "ralentissement sans fin")
	# dot and silent: no jolt
	reset(b, OPEN)
	b.hp = b.max_hp
	b.stagger = 0.0
	stage.log_lines.clear()
	for i in 30:
		b.take_hit("body", 4.0, b.focus_point(), {"kind": "ability", "dot": true, "silent": true, "stagger": 0.0})
	expect(b.stagger == 0.0 and not "SFX beast_flinch" in stage.log_lines and not "SFX critter_chirp" in stage.log_lines, "les flammes font chanceler")
	# mark: no double count on weak points
	b.hp = b.max_hp
	var weak := ""
	for k in spec.parts:
		if spec.parts[k].get("weak", false) and not spec.parts[k].has("hidden"):
			weak = k
	var w0: int = b.take_hit(weak, 10.0, b.focus_point(), {"kind": "shot", "weak_mult": 1.5}).damage
	b.apply_status("mark", 1.0, 10.0)
	var w1: int = b.take_hit(weak, 10.0, b.focus_point(), {"kind": "shot", "weak_mult": 1.5}).damage
	expect(w0 == w1, "marque comptee deux fois")
	b.marked = 0.0
	# parry
	reset(b, OPEN)
	b.hp = b.max_hp
	b.begin(Moves.of(b.key)[1 if Moves.of(b.key).size() > 1 and not Moves.of(b.key)[1].get("air", false) else 0])
	run_for(b, 0.3)
	b.parried()
	expect(b.state == "flinch" and b.attack.is_empty() and b.opened > 1.5, "parade sans effet")
	run_for(b, 1.2)
	expect(b.state == "flinch", "ouverture trop courte")
	run_for(b, 1.5)
	expect(b.state != "flinch", "reste ouvert")
	if spec.get("flying", false):
		reset(b, OPEN)
		b.aloft = true
		b.alt = 8.0
		b.apply_status("freeze", 1.0, 2.4)
		b.wards.freeze = 0.0
		b.apply_status("freeze", 1.0, 2.4)
		run_for(b, 1.5)
		expect(b.state == "topple" and b.alt == 0.0, "gelee en vol, ne tombe pas")
	if b.key == "mange_pierre":
		reset(b, OPEN)
		b.begin(Moves.find(b.key, "burrow"))
		run_for(b, 2.6)
		expect(b.hidden > 0.5 and b.hitboxes().is_empty() and b.body_circles().is_empty(), "touchable sous terre")
	verdict("regles " + b.key)


## Where the striking spheres of each attack pass, in the frame of the creature at the start.
func reach() -> void:
	var b = arena(int(args[1]))
	bot.global_position = b.grounded(OPEN + Vector3(0, 0, -30))
	for m in Moves.of(b.key):
		if m.get("hit", []).is_empty() or m.has("script"):
			continue
		reset(b, OPEN)
		bot.global_position = b.grounded(b.position - b.global_basis.z * minf(m.far * 0.7, 14.0))
		var from: Transform3D = b.global_transform
		b.begin(m)
		var path := {}
		for i in int(m.dur * 60.0):
			b.tick(STEP)
			var t: float = b.clock * b.tempo()
			for k in m.hit.size():
				var h: Array = m.hit[k]
				if t >= h[0] and t <= h[1] and i % 4 == 0:
					var q: Vector3 = b.rig.at(h[2], Vector3(h[3][0], h[3][1], h[3][2]))
					var l: Vector3 = from.affine_inverse() * q
					var line: String = "%.2f:(%.1f %.1f | sol %.1f)" % [t, l.x, l.z, q.y - b.ground_y(q.x, q.z)]
					path[k] = path.get(k, []) + [line]
		print(m.id)
		for k in path:
			print("   r%.2f %s  %s" % [m.hit[k][4], m.hit[k][2], "  ".join(path[k])])
	quit()


# ---------------------------------------------------------------- sheets of poses

## Flat ground and the few functions of the game that a creature calls.
class Flat extends Node3D:
	class Ground:
		const WATER := -1.6
		const CAMP := Vector2(900, 900)
		func height(_x: float, _z: float) -> float:
			return 0.0
	class Land:
		const ZONES := [{"key": "camp", "center": Vector2(900, 900), "radius": 16.0}, {"key": "plaza", "center": Vector2(0, 0), "radius": 26.0}, {"key": "lake", "center": Vector2(80, 0), "radius": 26.0},
			{"key": "viaduct", "center": Vector2(0, -80), "radius": 26.0}, {"key": "court", "center": Vector2(-80, 0), "radius": 26.0}]
		var terrain := Ground.new()
		var flora = null
		var quality := 1
		func walkable(_p: Vector3) -> bool:
			return true
		func route(_a: Vector3, _b: Vector3) -> PackedVector3Array:
			return PackedVector3Array()
	var world := Land.new()
	var player = null
	var beasts: Array = []
	func sfx(_n: String, _at := Vector3.INF, _db := 0.0) -> void:
		pass
	func shake(_k: float) -> void:
		pass
	func hitstop(_s: float) -> void:
		pass


## A wide country without any physics body: 2 km, hills, the town zones far from the den.
class Vast extends Node3D:
	class Ground:
		const WATER := -1.6
		const CAMP := Vector2(30, 420)
		func height(x: float, z: float) -> float:
			return 6.0 * sin(x * 0.011) + 4.0 * cos(z * 0.017)
	class Land:
		var ZONES := [{"key": "camp", "center": Vector2(30, 420), "radius": 40.0}, {"key": "plaza", "center": Vector2(0, 40), "radius": 26.0}, {"key": "lake", "center": Vector2(96, -6), "radius": 34.0},
			{"key": "viaduct", "center": Vector2(0, -84), "radius": 24.0}, {"key": "heath", "center": Vector2(-40, -640), "radius": 60.0}]
		var terrain := Ground.new()
		var flora = null
		var quality := 1
		func walkable(p: Vector3) -> bool:
			return absf(p.x) < 1000.0 and absf(p.z) < 1000.0
		func route(_a: Vector3, _b: Vector3) -> PackedVector3Array:
			return PackedVector3Array()
	var world := Land.new()
	var player = null
	var beasts: Array = []
	func sfx(_n: String, _at := Vector3.INF, _db := 0.0) -> void:
		pass
	func shake(_k: float) -> void:
		pass
	func hitstop(_s: float) -> void:
		pass


func far() -> void:
	var id := int(args[1])
	seed(7)
	var land := Vast.new()
	root.add_child(land)
	bot = Bot.new()
	bot.game = land
	bot.set_process(false)
	bot.set_physics_process(false)
	land.add_child(bot)
	land.player = bot
	var b := Beast.new()               # not manual: its own _process runs, as in the game
	land.add_child(b)
	land.beasts.append(b)
	var den := Vector3(-660, 0, -120)
	b.setup(land, id, den)
	for d: float in [1200.0, 190.0, 60.0]:
		var steps := 0
		var before: float = b.age
		var time := 0.0
		var off := 0.0
		for i in 300:
			var to := Vector3(b.position.x + d, 0, b.position.z)
			bot.global_position = Vector3(to.x, land.world.terrain.height(to.x, to.z), to.z)
			b.lost = 0.0
			if b.state in ["alert", "combat", "attack"]:
				b.enter("roam")        # only the pace of thinking is measured here
			var was: float = b.age
			await process_frame
			time += root.get_process_delta_time()
			steps += 1 if b.age > was else 0
			if not b.aloft and b.jump.is_empty():
				off = maxf(off, absf(b.position.y - land.world.terrain.height(b.position.x, b.position.z)))
		var rate := steps / maxf(time, 0.001)
		print("  joueur a %4d m : %.1f calculs/s, temps vecu %.2f s pour %.2f s, ecart au sol max %.3f m" % [d, rate, b.age - before, time, off])
		expect(rate < (8.0 if d > 260.0 else (20.0 if d > 120.0 else 1000.0)), "calcule trop souvent a %d m" % d)
		expect(absf(b.age - before - time) < 0.5 or d < 120.0, "le temps ne passe pas a %d m" % d)
		expect(off < 0.35, "flotte ou s'enfonce a %d m" % d)
	if not b.small:                    # flights and walks keep to the country around the den
		for i in 3:
			var from: Vector3 = b.position
			bot.global_position = from + Vector3(12, 0, 0)
			b.run_away()
			var leap: float = b.goal.distance_to(from)
			print("  fuite %d : but a %.0f m, a %.0f m de la taniere" % [i + 1, leap, b.goal.distance_to(b.den)])
			expect(leap > 60.0 and leap < 140.0, "fuite de %.0f m" % leap)
			expect(b.goal.distance_to(b.den) < 260.0, "quitte son territoire")
			b.position = b.goal
		for i in 20:
			expect(b.spot_in(b.species.zone).distance_to(b.den) < 62.0, "se promene trop loin")
	verdict("grande carte " + b.key)


func poses() -> void:
	var out := args[1]
	var cam := studio()
	var flat := Flat.new()
	root.add_child(flat)
	bot = Bot.new()
	bot.game = flat
	flat.add_child(bot)
	flat.player = bot
	var doll := MeshInstance3D.new()             # the hunter, for scale
	var cap := CapsuleMesh.new()
	cap.radius = 0.3
	cap.height = 1.8
	doll.mesh = cap
	doll.position.y = 0.9
	bot.add_child(doll)
	var b := Beast.new()
	b.set_meta("manual", true)
	flat.add_child(b)
	flat.beasts.append(b)
	b.setup(flat, int(args[2]), Vector3.ZERO)
	b.fx.set_meta("manual", true)
	var want: Array = Array(args.slice(3))
	var h: float = b.model.info.height
	var l: float = b.model.info.length
	var all := []
	for m in Moves.of(b.key):
		all.append(m.id)
	for n in all + ["topple", "sleep", "roar", "flinch", "broken", "death"]:
		if not want.is_empty() and not n in want:
			continue
		seed(3)
		reset(b, Vector3.ZERO)
		b.rotation.y = 0.0
		b.rig.snap()
		var m: Dictionary = Moves.find(b.key, n)
		var times := []
		var dist := 5.5
		if not m.is_empty():
			dist = clampf(lerpf(m.near, m.far, 0.45), 4.2 if not b.small else 1.8, 15.0)
			var hot: float = m.warn
			times = [hot * 0.5, hot * 0.88, hot + 0.06, hot + 0.28, end_of_danger(m) + 0.25, (end_of_danger(m) + m.dur) * 0.5 + 0.1]
			if m.id in ["burrow"]:
				times = [0.8, 1.7, 3.2, 4.35, 4.7, 6.4]
			if m.id == "dive":
				times = [1.0, 1.6, 1.9, 2.15, 2.5, 3.6]
			if m.id == "tumble":
				times = [0.6, 1.3, 1.62, 1.85, 2.1, 3.6]
			if m.id == "hammer":
				times = [0.5, 1.0, 1.24, 1.42, 1.9, 3.0]
			if m.id == "breath":
				times = [0.6, 1.25, 1.6, 2.2, 2.9, 3.6]
			if m.id == "plunge":
				times = [0.7, 1.4, 2.2, 3.4, 4.6, 6.6]
			if m.id == "bunker":
				times = [0.5, 1.5, 3.0, 5.4, 5.8, 6.3]
		bot.global_position = Vector3(0, 0, dist if m.get("behind", false) else -dist)
		match n:
			"topple":
				b.topple(5.2)
				times = [0.2, 0.45, 0.8, 2.0, 4.6, 5.4]
			"death":
				b.hp = 1.0
				b.take_hit("body", 9e6, b.focus_point(), {"dir": Vector3.RIGHT})
				times = [0.2, 0.5, 0.9, 1.4, 2.0, 3.5]
			"sleep":
				b.enter("sleep")
				bot.global_position = Vector3(0, 0, -14)
				times = [0.3, 0.8, 1.6, 4.0]
			"roar":
				b.enter("alert")
				times = [0.4, 1.0, 1.4, 1.9, 2.5]
			"broken":                        # every part broken, the tail cut
				b.rotation.y = 0.0
				for part in b.species.parts:
					var d: Dictionary = b.species.parts[part]
					if d.has("brk") or d.has("sever"):
						b.take_hit(part, float(d.get("sever", d.get("brk", 0.0))) * 3.0, b.focus_point() + Vector3.UP, {"dir": Vector3.RIGHT, "cut": true})
				times = [0.15, 0.6, 1.4, 6.0]
			"flinch":
				b.parried()
				times = [0.1, 0.25, 0.6, 1.2, 1.9]
			_:
				if m.get("rage", false):
					b.enraged = true
					b.rage_left = 99.0
				if m.get("air", false):
					b.aloft = true
					b.alt = 9.0
					b.position.y = 9.0
					b.rig.flying = 1.0
				b.begin(m)
		var t := 0.0
		var i := 0
		while i < times.size() and t < 12.0:
			b.tick(STEP)
			b.fx.tick(STEP)
			bot.safe = 9.0
			t += STEP
			if fmod(t, 0.05) < STEP:
				await process_frame
			if t >= times[i]:
				var at: Vector3 = b.rig.at(b.model.info.spine[1], b.model.origin[b.model.bones[b.model.info.spine[1]]])
				at.y = lerpf(at.y, h * 0.5, 0.5)
				var back := maxf(l * (0.72 if l > 8.0 else 1.0), h) * 1.02
				cam.position = at + Vector3(-back, h * 0.12, -back * 0.62)
				cam.position.y = maxf(cam.position.y, 0.7)
				cam.look_at(at + Vector3(0, 0, -l * 0.12))
				cam.fov = 58.0
				await snap(out.path_join("pose_%s_%s_%d.jpg" % [b.key, n, i]), 2)
				i += 1
		b.fx.clear()
		if n == "death":
			break
	quit()


## Four pictures of a large creature where it lives: it comes, it strikes, it limps, the moon.
const HOMES := {5: Vector3(650, 0, 640), 6: Vector3(740, 0, -300), 12: Vector3(640, 0, 628), 13: Vector3(620, 0, -420)}   # species of the wide map
const SCENES := {   # place, attack and its moment, angle of the camera away from the sun
	"broussard": [Vector3(-51, 0, 24), "stomp", 1.12, 1.1],
	"mange_pierre": [Vector3(24, 0, -87), "quake", 0.98, -1.0],
	"verrelame": [Vector3(INF, 0, 0), "pounce", 1.24, 1.0, 1.65],
	"vouivre": [Vector3(39, 0, -24), "gust", 0.98, -1.1],
	"couronne": [Vector3(24, 0, -87), "ring", 1.22, 1.0],
	"porte_epave": [Vector3(650, 0, 640), "pound", 1.33, 1.0],
	"braisard": [Vector3(740, 0, -300), "breath", 2.05, 1.0, 1.35],
	"pinceur": [Vector3(640, 0, 628), "nip", 0.82, 0.9, 1.3],
	"gresillon": [Vector3(620, 0, -420), "crackle", 1.20, 0.9, 1.4],
}


func final() -> void:
	var out := args[1]
	seed(4)
	set_meta("quality", 2)
	stage = preload("res://friches/stage.gd").new()
	root.add_child(stage)
	bot = Bot.new()
	bot.game = stage
	stage.add_child(bot)
	stage.player = bot
	var b := Beast.new()
	b.set_meta("manual", true)
	stage.add_child(b)
	stage.add_beast(b)
	var key: String = Species.by_id(int(args[2])).key
	var scene: Array = SCENES[key]
	var where: Vector3 = scene[0]
	if where.x == INF:                 # the middle of its own hunting ground
		for z in stage.world.ZONES:
			if z.key == Species.by_id(int(args[2])).zone:
				where = Vector3(z.center.x, 0, z.center.y)
	b.setup(stage, int(args[2]), where)
	b.fx.set_meta("manual", true)
	var place: Vector3 = b.position
	var cam: Camera3D = stage.cam
	cam.near = 0.05
	await stage.world.prepare(place)
	filmed = true
	for i in 20:
		await process_frame
	var light = stage.world.light
	light.running = false
	var want: Array = Array(args.slice(3))
	var size: float = maxf(b.model.info.length, b.model.info.height * 1.35)
	for n: String in ["approach", "attack", "night", "wounded"]:
		if not want.is_empty() and not n in want:
			continue
		if key == "broussard":                      # by night, out of the shadow of the leaning tower
			place = b.grounded(Vector3(15, 0, 21) if n == "night" else where)
		seed(3)
		light.set_hour(23.0 if n == "night" else 17.0)
		reset(b, place)
		# the camera stands to one side of the light, on free ground
		var s: Vector3 = stage.world.sun.global_basis.z
		var bearing := Vector3(s.x, 0, s.z).normalized()
		var far_off := size * (1.05 if n in ["approach", "night"] else 1.25) + 1.0
		var to := bearing
		for k in 12:
			to = bearing.rotated(Vector3.UP, float(scene[3]) + (k + 1) / 2 * (0.22 if k % 2 == 0 else -0.22))
			if b.clear_line(place, place + to * (far_off + 1.5)):
				break
		if key == "couronne":              # room for the antlers
			far_off *= 1.22
		if n == "attack" and scene.size() > 4:
			far_off *= scene[4]
		var side := to.cross(Vector3.UP)
		var spot: Vector3 = b.grounded(place + to * far_off)
		var prey_dir := to.rotated(Vector3.UP, {"approach": 0.12, "attack": 0.42, "wounded": 1.05, "night": 0.55}[n])
		bot.global_position = b.grounded(place + prey_dir * 7.0)
		var m := {}
		var t := 0.0
		var last := 1.6
		match n:
			"approach":
				b.position = b.grounded(place - to * 6.0)
				last = 6.0
			"attack":
				m = Moves.find(key, scene[1])
				bot.global_position = b.grounded(place + prey_dir * clampf(lerpf(m.near, m.far, 0.4), 5.0, 9.0))
				last = scene[2]
			"wounded":
				for part in b.species.breaks:
					var d: Dictionary = b.species.parts[part]
					b.take_hit(part, float(d.get("sever", d.get("brk", 0.0))) * 3.0, b.focus_point(), {"dir": side, "cut": true})
				b.rig.stop()                  # on its feet again
				b.position = b.grounded(place - prey_dir * 5.0)
				b.hp = b.max_hp * 0.16
				last = 7.5
			"night":
				last = 2.35
		b.rotation.y = atan2(-prey_dir.x, -prey_dir.z)
		if n in ["approach", "wounded"]:
			b.rotation.y = atan2(-(bot.global_position - b.position).x, -(bot.global_position - b.position).z)
		b.rig.snap()
		if n == "attack":
			b.begin(m)
		elif n == "night":
			b.enter("alert")
		cam.fov = 58.0
		while t < last:
			if n in ["approach", "wounded"]:
				b.state = "hold"
				b.tired = 5.0 if n == "wounded" else 0.0
				b.travel(b.position - b.global_basis.z * 9.0, b.pace("walk"), STEP)
				b.rig.look = spot + Vector3.UP * 1.6
				b.rig.base = b.pose("combat") if n == "approach" else {"neck_p": -0.22, "ears": -0.4, "y": -0.05}
				if n == "approach" and b.position.distance_to(spot) < far_off * 0.92 or n == "wounded" and b.position.distance_to(place) < 0.6:
					last = t
			b.tick(STEP)
			b.fx.tick(STEP)
			bot.safe = 9.0
			t += STEP
			if fmod(t, 0.034) < STEP or t >= last:
				var mid: Vector3 = b.position + Vector3.UP * b.model.info.height * (0.50 if key != "couronne" else 0.56)
				cam.global_position = spot + Vector3.UP * 1.65
				cam.look_at(mid.lerp(b.focus_point(), 0.3))
				await process_frame
		for i in 24:                    # the temporal filters settle
			await process_frame
		await snap(out.path_join("%s_%s.jpg" % [key, n]), 4)
		b.fx.clear()
	quit()


## What the hunter sees: the real valley, his eyes at 1.7 m, six moments per attack.
func eyes() -> void:
	var out := args[1]
	seed(4)
	set_meta("quality", 2)
	stage = preload("res://friches/stage.gd").new()
	root.add_child(stage)
	bot = Bot.new()
	bot.game = stage
	stage.add_child(bot)
	stage.player = bot
	var b := Beast.new()
	b.set_meta("manual", true)
	stage.add_child(b)
	stage.add_beast(b)
	var place: Vector3 = HOMES.get(int(args[2]), Vector3(-6, 0, -76))
	b.setup(stage, int(args[2]), place)
	place = b.position
	b.fx.set_meta("manual", true)
	var cam: Camera3D = stage.cam
	cam.near = 0.05
	cam.fov = 75.0
	var want: Array = Array(args.slice(3)).filter(func(w): return not w.begins_with("hour=") and w != "rain")
	if "rain" in args and stage.world.light:           # a long shower: embers out by patches
		stage.world.light.set("rain", 1.0)
		b.quench = 0.8
	for w in args:
		if w.begins_with("hour=") and stage.world.light:
			stage.world.light.running = false
			stage.world.light.set_hour(float(w.substr(5)))
	await stage.world.prepare(b.position)
	filmed = true
	for i in 40:
		await process_frame
	var list := ["idle", "side", "head", "three"]
	for m in Moves.of(b.key):
		list.append(m.id)
	for n in list + ["topple", "sleep", "roar", "death"]:
		if not want.is_empty() and not n in want:
			continue
		seed(3)
		reset(b, place)
		b.rotation.y = 2.5
		b.rig.snap()
		var m: Dictionary = Moves.find(b.key, n)
		var d := 6.0 if not b.small else 3.0
		var times := [0.5, 1.6]
		var from := 0.0
		if not m.is_empty():
			d = clampf(lerpf(m.near, m.far, 0.4), 5.0 if not b.small else 2.2, 14.0)
			times = [m.warn * 0.55, m.warn * 0.92, m.warn + 0.12, m.warn + 0.4, end_of_danger(m) + 0.35]
			if m.id == "burrow":
				times = [1.4, 3.0, 4.2, 4.6, 5.0]
			if m.get("air", false):
				b.aloft = true
				b.alt = 9.0
				b.rig.flying = 1.0
			if m.get("rage", false):
				b.enraged = true
				b.rage_left = 99.0
			if m.get("behind", false):
				from = PI
		if n == "side":
			from = 1.4
		if n in ["head", "three"]:
			times = [1.2]
			from = 0.5
		bot.global_position = b.grounded(b.position + (-b.global_basis.z).rotated(Vector3.UP, from) * d)
		if not m.is_empty():
			b.begin(m)
		elif n == "topple":
			b.topple(5.2)
			times = [0.7, 2.0]
		elif n == "roar":
			b.enter("alert")
			times = [1.0, 1.7]
		elif n == "sleep":
			b.enter("sleep")
			bot.global_position = b.grounded(b.position - b.global_basis.z * 5.0 + b.global_basis.x * 5.0)
			times = [2.0]
		elif n == "death":
			b.hp = 1.0
			b.take_hit("body", 9e6, b.focus_point(), {"dir": b.global_basis.x})
			times = [0.8, 3.5]
		else:
			b.rest = 99.0
		var t := 0.0
		var i := 0
		while i < times.size() and t < 9.0:
			if n in ["idle", "side", "head", "three"]:
				b.state = "hold"
				b.rig.look = b.prey_body()
			b.tick(STEP)
			b.fx.tick(STEP)
			bot.safe = 9.0
			t += STEP
			if fmod(t, 0.034) < STEP:
				await process_frame
			var eye: Vector3 = bot.global_position + Vector3.UP * 1.7
			cam.global_position = eye
			var aim: Vector3 = b.focus_point() if b.hidden < 0.5 else b.position
			cam.look_at(aim.lerp(b.position + Vector3.UP * 1.2, 0.25))
			if n == "head":
				var skull: Vector3 = b.rig.at("head", b.model.origin[b.model.bones["head"]].lerp(Model.vec(b.model.info.mouth), 0.45))
				var k: float = 1.0 if not b.small else 0.35
				cam.global_position = skull + b.global_basis * Vector3(-1.5, 0.15, -1.9) * k
				cam.look_at(skull)
			elif n == "three":
				var l: float = maxf(b.model.info.length, b.model.info.height)
				var mid: Vector3 = b.position + Vector3.UP * b.model.info.height * 0.5
				cam.global_position = mid + b.global_basis * Vector3(-l * 0.62, 0.0, -l * 0.85)
				cam.global_position.y = maxf(b.ground_y(cam.global_position.x, cam.global_position.z) + 1.4, mid.y - 0.6)
				cam.look_at(mid)
			if t >= times[i]:
				await snap(out.path_join("eyes_%s_%s_%d.jpg" % [b.key, n, i]), 2)
				i += 1
		b.fx.clear()
		if n == "death":
			break
	quit()


# ---------------------------------------------------------------- the quarrel

const Duel := preload("res://friches/beast_duel.gd")


func two(ids: Array, apart: float) -> Array:
	var one = arena(ids[0], OPEN + Vector3(-apart * 0.5, 0, 0))
	var other = arena(ids[1], OPEN + Vector3(apart * 0.5, 0, 0))
	for b in [one, other]:
		b.state = "roam"
		b.goal = Vector3.INF
		b.nap = 60.0
	return [one, other]


func step(list: Array) -> void:
	for b in list:
		b.tick(STEP)
	list[0].fx.tick(STEP)


func quarrel() -> void:
	var ids := [int(args[1]), int(args[2])]
	var times: int = int(args[3]) if args.size() > 3 else 3
	bot = null
	for n in times:
		var pair := two(ids, 40.0)
		var a = pair[0]
		var b = pair[1]
		bot.hits.clear()
		bot.global_position = a.grounded(OPEN + Vector3(0, 0, 36))
		# they find each other by themselves
		Duel.last = -1e9
		a.age = 1000.0
		b.age = 1000.0
		var t := 0.0
		while a.duel == null and t < 6.0:
			step(pair)
			t += STEP
		expect(a.duel != null and b.duel == a.duel, "ne se querellent pas a 40 m")
		if a.duel == null:
			break
		var d = a.duel
		var acts := []
		var full: float = a.hp / a.max_hp + b.hp / b.max_hp
		var t0 := Time.get_ticks_usec()
		var steps := 0
		while not d.over and d.clock < 70.0:
			step(pair)
			steps += 1
			if acts.is_empty() or acts[-1] != d.act:
				acts.append(d.act)
		var cost := (Time.get_ticks_usec() - t0) / 1000.0 / maxf(steps, 1)
		var fled: float = d.loser.position.distance_to(d.winner.position) if d.loser else 0.0
		for i in 60 * 14:
			step(pair)
		var gone: float = d.loser.position.distance_to(d.winner.position) if d.loser else 0.0
		print("  %s contre %s : %.1f s, %s, coups %d et %d, vies %.2f et %.2f, au plus pres %.1f m, chevauchement %.2f m, %s cede et court a %.0f puis %.0f m, %.2f ms par image" % [a.key, b.key, d.clock, " ".join(acts), d.hits[a], d.hits[b], a.hp / a.max_hp, b.hp / b.max_hp, d.closest, d.deepest, d.loser.key if d.loser else "personne", fled, gone, cost])
		expect(d.why == "fini", "ne va pas au bout (%s)" % d.why)
		expect(d.clock > 22.0 and d.clock < 46.0, "duree %.1f s" % d.clock)
		expect(d.hits[a] + d.hits[b] >= 3, "trop peu de coups")
		expect(a.hp / a.max_hp + b.hp / b.max_hp < full - 0.02, "les coups ne comptent pas")
		expect(minf(a.hp / a.max_hp, b.hp / b.max_hp) >= 0.70, "blessures trop graves")
		expect(gone > 40.0, "le vaincu ne s'enfuit pas")
		expect(a.duel == null and b.duel == null and d.winner.state in ["roam", "alert", "combat", "attack"], "le vainqueur ne reprend pas sa vie (%s)" % d.winner.state)
		expect(d.deepest < 1.6, "les corps se traversent (%.2f m)" % d.deepest)
		expect(bot.hits.is_empty(), "le chasseur est touche a 36 m")
		for x in pair:
			stage.beasts.erase(x)
			x.queue_free()
	# a shot breaks it off, near and far; a blow too
	for how in ["coup de feu pres", "coup de feu loin", "blessure"]:
		var pair := two(ids, 30.0)
		var far := 100.0 if how == "coup de feu loin" else 24.0
		bot.global_position = pair[0].grounded(OPEN + Vector3(0, 0, far))
		var d = Duel.start(pair[0], pair[1])
		for i in 60 * 13:
			step(pair)
		expect(not d.over, "s'arrete seule")
		if how == "blessure":
			pair[1].take_hit("body", 300.0, pair[1].focus_point(), {"kind": "shot"})
		else:
			d.fired -= 1
		for i in 5:
			step(pair)
		print("  %s : %s, %s et %s" % [how, d.why, pair[0].state, pair[1].state])
		expect(d.over and pair[0].duel == null and pair[1].duel == null, "continue malgre " + how)
		var angry: int = pair.filter(func(x): return x.state in ["alert", "combat", "attack", "flinch", "topple"]).size()
		expect(angry <= 1 if how == "coup de feu loin" else angry >= 1, "%d betes contre le chasseur (%s)" % [angry, how])
		for x in pair:
			stage.beasts.erase(x)
			x.queue_free()
	# the owl at its eyes
	var pair := two(ids, 40.0)
	var a = pair[0]
	stage.beasts.erase(pair[1])
	pair[1].queue_free()
	bot.global_position = a.grounded(a.position + Vector3(0, 0, 9))
	a.enter("combat")
	a.rest = 0.3
	var guard := 0
	while (a.state != "attack" or a.attack.has("script")) and guard < 1200:
		step([a])
		guard += 1
	a.lure = a.mouth() + Vector3.UP
	a.distract(2.0)
	var calm := 0
	for i in 116:
		step([a])
		calm += 1 if a.state == "combat" else 0
	var after := 0.0
	while a.state != "attack" and after < 12.0:
		step([a])
		after += STEP
	print("  distraite : %d images sur 116 sans attaquer, attaque de nouveau %.1f s apres" % [calm, after])
	expect(calm > 90, "attaque malgre la chouette")
	expect(after < 12.0, "n'attaque plus jamais")
	verdict("querelle %s %s" % [a.key, Species.by_id(ids[1]).key])


func quarrel_seen() -> void:
	var out := args[1]
	seed(7)
	set_meta("quality", 2)
	stage = preload("res://friches/stage.gd").new()
	root.add_child(stage)
	bot = Bot.new()
	bot.game = stage
	stage.add_child(bot)
	stage.player = bot
	var ids := [int(args[2]), int(args[3])]
	var last: float = float(args[4]) if args.size() > 4 else 40.0
	var pair := []
	for i in 2:
		var b := Beast.new()
		b.set_meta("manual", true)
		stage.add_child(b)
		stage.add_beast(b)
		b.setup(stage, ids[i], OPEN + Vector3(-13 + 26 * i, 0, 0))
		b.rotation.y = -PI * 0.5 + PI * i
		b.fx.set_meta("manual", true)
		pair.append(b)
	var cam: Camera3D = stage.cam
	cam.near = 0.05
	await stage.world.prepare(OPEN)
	filmed = true
	for i in 20:
		await process_frame
	var light = stage.world.light
	light.running = false
	if args.size() > 5:
		light.set_hour(float(args[5]))
	bot.global_position = pair[0].grounded(OPEN + Vector3(4, 0, 26))
	var d = Duel.start(pair[0], pair[1])
	var n := 0
	var said := ""
	var due := 0.4
	var name := "%s_%s" % [pair[0].key, pair[1].key]
	var tall: float = maxf(pair[0].model.info.height, pair[1].model.info.height)
	while d.clock < last and not (d.over and n > 0):
		for i in 2:
			step(pair)
		var middle: Vector3 = (pair[0].position + pair[1].position) * 0.5
		var strikes: int = d.hits[pair[0]] + d.hits[pair[1]]
		if d.act + str(strikes) != said and strikes > 0 and d.act in ["clash", "blow", "yield"]:
			said = d.act + str(strikes)
			due = minf(due, d.clock + 0.07)
		if d.clock >= due:
			due = d.clock + 2.6
			var side: Vector3 = (pair[1].position - pair[0].position).normalized().cross(Vector3.UP)
			if side.dot(cam.global_position - middle) < 0.0:
				side = -side
			var far: float = (8.0 + pair[0].gap() * 0.62) if n % 4 != 3 else 34.0
			var eye: Vector3 = middle + side * far
			eye.y = stage.world.terrain.height(eye.x, eye.z) + 1.65
			cam.global_position = eye
			cam.fov = 66.0 if n % 4 != 3 else 40.0
			cam.look_at(middle + Vector3.UP * tall * 0.42)
			await snap(out.path_join("%s_%02d_%s.jpg" % [name, n, d.act]), 2)
			n += 1
		elif n % 9 == 0:
			await process_frame
	quit()


## The real game, nobody helping: how long before two roaming beasts quarrel near the hunter.
func roamers_meet() -> void:
	var g = load("res://friches/friches.tscn").instantiate()
	root.add_child(g)
	while not g.is_processing():
		await process_frame
	var opening = g.plus.find("arrivee")                      # a new game begins in the air: not here
	if opening:
		opening.fresh = false
	g.start_game()
	for i in 20:
		await process_frame
	g.pending.clear()
	g.progress.cleared["q0"] = 1 if g.progress.cleared is Dictionary else null
	g.journey.clock = Duel.FIRST + 5.0
	Duel.last = -1e9
	var place: Vector3 = g.open_spot(Vector3(48, 0, -40), 1.0)
	g.player.spawn_at(place, 0.0)
	var t0: float = g.journey.clock
	var d = null
	var near := INF
	Engine.time_scale = 2.0
	while d == null and g.journey.clock - t0 < 240.0:
		await process_frame
		g.player.hp = g.player.max_hp
		if g.here().distance_to(place) > 8.0:
			g.player.spawn_at(place, 0.0)
		var big: Array = g.beasts.filter(func(b): return is_instance_valid(b) and not b.small)
		for b in big:
			if b.duel:
				d = b.duel
			elif b.state in ["alert", "combat", "attack"]:      # it has seen the hunter: not what is looked for here
				b.enter("roam")
			for o in big:
				if o != b:
					near = minf(near, o.position.distance_to(b.position))
	print("  %s apres %.0f s de jeu ; au plus pres %.0f m ; %d grandes betes" % ["querelle" if d else "rien", g.journey.clock - t0, near, g.beasts.filter(func(b): return is_instance_valid(b) and not b.small).size()])
	expect(d != null, "aucune rencontre en quatre minutes")
	if d:
		var a = d.a
		var b = d.b
		print("  %s et %s, a %.0f m du chasseur" % [a.key, b.key, a.hunter_gap()])
		while not d.over and d.clock < 60.0:
			await process_frame
			g.player.hp = g.player.max_hp
		print("  %s en %.0f s, coups %d et %d, cede : %s" % [d.why, d.clock, d.hits[a], d.hits[b], d.loser.key if d.loser else "personne"])
		expect(d.over, "sans fin")
	Engine.time_scale = 1.0
	verdict("rodeurs")
