extends Control
## Reticle of each class, scope glass, hit marker, bow draw, reload ring, hook target and
## revealed weak points. Thin off-white strokes with a dark halo; amber only for weak points.

const INK := Color(0.96, 0.945, 0.90)
const AMBER := Color(1.0, 0.76, 0.36)
const SHADE := Color(0.03, 0.03, 0.025, 0.42)
const SCOPE := preload("res://friches/player_scope.gdshader")

var player = null
var lens := ColorRect.new()
var lens_mat := ShaderMaterial.new()
var strokes := Control.new()
var k := 1.0                     # size of one design pixel (1080p)
var gap := 12.0                  # smoothed spread, in pixels
var hit_age := 9.0
var hit_weak := false
var hit_broken := false
var hit_power := 0.0
var hook := {}
var hook_wait := 0.0
var hook_seen := 0.0
var seen_hit := -10.0


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	lens.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	lens.mouse_filter = Control.MOUSE_FILTER_IGNORE
	lens_mat.shader = SCOPE
	lens.material = lens_mat
	lens.visible = false
	add_child(lens)
	strokes.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	strokes.mouse_filter = Control.MOUSE_FILTER_IGNORE
	strokes.draw.connect(paint)
	add_child(strokes)


func _process(delta: float) -> void:
	if player == null or player.game == null:
		return
	var menu: String = str(player.game.menu) if "menu" in player.game else ""
	visible = player.show_reticle and menu == "" and bool(player.game.input_enabled) and player.state != "fainted" and player.action_left <= 0.0
	hit_age += delta
	if player.last_hit.time > seen_hit:
		seen_hit = player.last_hit.time
		hit_age = 0.0
		hit_weak = player.last_hit.weak
		hit_broken = str(player.last_hit.broken) != ""
		hit_power = clampf(player.last_hit.damage / 130.0, 0.0, 1.0)
	# The hook target is searched a few times per second only.
	hook_wait -= delta
	if hook_wait <= 0.0:
		hook_wait = 0.08
		hook = player.grapple_target() if player.grapple_cooldown <= 0.0 and player.hook.state == "none" and player.weapons.ads < 0.3 else {}
	hook_seen = move_toward(hook_seen, 1.0 if hook.get("anchor", false) else 0.0, delta * 7.0)
	k = size.y / 1080.0
	var pixels := size.y * 0.5 / tan(deg_to_rad(player.camera.fov) * 0.5)
	gap = lerpf(gap, clampf(tan(deg_to_rad(player.weapons.spread())) * pixels, 3.0 * k, 130.0 * k), 1.0 - exp(-delta * 18.0))
	var zoom: float = smoothstep(0.55, 1.0, player.weapons.ads) if player.vm.scoped else 0.0
	lens.visible = zoom > 0.01
	if lens.visible:
		lens_mat.set_shader_parameter("amount", zoom)
		var icy: bool = player.kit.key == "rime"
		lens_mat.set_shader_parameter("frost", 1.0 if icy else 0.0)
		lens_mat.set_shader_parameter("metal", Color(0.86, 0.90, 0.94) if icy else Color(0.86, 0.62, 0.28))
		lens_mat.set_shader_parameter("drift", Vector2(player.vm.sway.x, player.vm.sway.y) * 1.4 + Vector2(0, player.recoil_pitch * 1.6))
	strokes.queue_redraw()


# ---------------------------------------------------------------- strokes

func line(a: Vector2, b: Vector2, c: Color, w := 1.6) -> void:
	strokes.draw_line(a, b, Color(SHADE, SHADE.a * c.a), (w + 2.0) * k, true)
	strokes.draw_line(a, b, c, w * k, true)


func arc(at: Vector2, r: float, from: float, to: float, c: Color, w := 1.6) -> void:
	var n := maxi(6, int(absf(to - from) * r / 5.0))
	strokes.draw_arc(at, r, from, to, n, Color(SHADE, SHADE.a * c.a), (w + 2.0) * k, true)
	strokes.draw_arc(at, r, from, to, n, c, w * k, true)


func dot(at: Vector2, r: float, c: Color) -> void:
	strokes.draw_circle(at, r + 1.0 * k, Color(SHADE, SHADE.a * c.a), true, -1.0, true)
	strokes.draw_circle(at, r, c, true, -1.0, true)


func paint() -> void:
	if player == null:
		return
	var o := size * 0.5
	var key: String = player.kit.key
	var w = player.weapons
	var ink := Color(INK, 0.88)
	var quiet: float = 1.0 - clampf(player.sprint_amount * 0.65, 0.0, 0.65)
	if player.vm.lower_now > 0.5 or player.state in ["climb", "swim", "down"]:
		quiet *= 0.25
	ink.a *= quiet
	var zoom: float = smoothstep(0.6, 0.95, w.ads) if player.vm.scoped else 0.0
	if zoom > 0.0:
		scope(o, key, zoom)
	ink.a *= 1.0 - zoom
	if ink.a > 0.02:
		call("mark_" + key, o, ink, w)
	reload_ring(o, quiet)
	hit_mark(o)
	hook_mark()
	for at in player.abilities.revealed():
		reveal(at)


## ROOK: a broken ring, exactly the pattern of the shot.
func mark_rook(o: Vector2, c: Color, _w) -> void:
	for i in 4:
		var a := PI * 0.5 * i + PI * 0.25
		arc(o, gap, a - 0.42, a + 0.42, c, 1.8)
	dot(o, 1.6 * k, c)
	var stored: float = clampf(player.abilities.absorbed / 245.0, 0.0, 1.0)
	if stored > 0.02:
		arc(o, gap + 9.0 * k, PI * 0.5 - stored * 0.9, PI * 0.5 + stored * 0.9, Color(AMBER, c.a), 2.4)


## WISP: three short blades that breathe with the burst.
func mark_wisp(o: Vector2, c: Color, _w) -> void:
	for i in 3:
		var d := Vector2.from_angle(-PI * 0.5 + TAU * i / 3.0)
		line(o + d * (gap + 5.0 * k), o + d * (gap + 14.0 * k), c, 1.8)
	dot(o, 1.4 * k, c)
	var charges := 0
	for id in player.abilities.marks:
		charges = maxi(charges, player.abilities.marks[id].charges.size())
	for i in mini(charges, 5):
		dot(o + Vector2((i - (mini(charges, 5) - 1) * 0.5) * 9.0 * k, 30.0 * k + gap), 2.0 * k, Color(0.80, 0.78, 1.0, c.a))


## VICAR: a watchmaker's cross.
func mark_vicar(o: Vector2, c: Color, _w) -> void:
	var g := maxf(gap * 0.6, 7.0 * k)
	for d in [Vector2.LEFT, Vector2.RIGHT, Vector2.DOWN]:
		line(o + d * g, o + d * (g + 11.0 * k), c, 1.5)
	dot(o, 1.5 * k, c)
	holy(o, c)


func holy(o: Vector2, c: Color) -> void:
	for i in player.abilities.judgment:
		var at := o + Vector2((i - 1) * 13.0 * k, -40.0 * k)
		line(at + Vector2(0, -5) * k, at + Vector2(0, 5) * k, Color(AMBER, c.a), 2.0)
		line(at + Vector2(-3, -2) * k, at + Vector2(3, -2) * k, Color(AMBER, c.a), 2.0)


## BRIAR: two leaves closing on the target as the string comes back.
func mark_briar(o: Vector2, c: Color, w) -> void:
	var r := lerpf(26.0, 11.0, w.draw) * k
	var full: bool = w.draw >= 1.0
	var perfect: bool = full and w.full_time < w.PERFECT
	var tone := Color(AMBER, c.a) if perfect else c
	for s in [0.0, PI]:
		arc(o, r, s - 0.62, s + 0.62, tone, 2.0 if full else 1.6)
	dot(o, 1.5 * k, tone)
	# Drop of the arrow at 30, 45 and 60 metres.
	if w.draw > 0.2:
		var g: Dictionary = player.gun
		var v := lerpf(g.min_speed, g.speed, w.draw)
		var pixels := size.y * 0.5 / tan(deg_to_rad(player.camera.fov) * 0.5)
		for d in [30.0, 45.0, 60.0]:
			var t: float = d / v
			var y: float = 0.5 * float(g.gravity) * t * t / d * pixels
			if y > 4.0 * k and y < 90.0 * k:
				line(o + Vector2(-3, 0) * k + Vector2(0, y), o + Vector2(3, 0) * k + Vector2(0, y), Color(c, c.a * 0.6), 1.2)


## CINDER: a chevron and the drop of the flare.
func mark_cinder(o: Vector2, c: Color, _w) -> void:
	line(o + Vector2(-9, 9) * k, o, c, 1.9)
	line(o + Vector2(9, 9) * k, o, c, 1.9)
	arc(o, 25.0 * k, PI * 1.18, PI * 1.38, c, 1.5)
	arc(o, 25.0 * k, PI * 1.62, PI * 1.82, c, 1.5)
	var g: Dictionary = player.gun
	var pixels := size.y * 0.5 / tan(deg_to_rad(player.camera.fov) * 0.5)
	for d in [15.0, 25.0, 35.0]:
		var t: float = d / float(g.speed)
		var y: float = 0.5 * float(g.gravity) * t * t / d * pixels
		line(o + Vector2(-2.5, 0) * k + Vector2(0, y + 10.0 * k), o + Vector2(2.5, 0) * k + Vector2(0, y + 10.0 * k), Color(c, c.a * 0.6), 1.3)


## RIME: half of a snow crystal, and the frost gathered on the beast.
func mark_rime(o: Vector2, c: Color, _w) -> void:
	var g := maxf(gap * 0.7, 7.0 * k)
	for i in 6:
		var d := Vector2.from_angle(TAU * i / 6.0)
		line(o + d * g, o + d * (g + (8.0 if i % 3 == 0 else 5.0) * k), c, 1.5)
	dot(o, 1.3 * k, c)
	frost_arc(o, 34.0 * k, c.a)


func frost_arc(o: Vector2, r: float, alpha: float) -> void:
	var frost := 0.0
	var frozen := false
	for id in player.abilities.marks:
		var s: Dictionary = player.abilities.marks[id]
		frost = maxf(frost, s.frost)
		frozen = frozen or s.frozen > 0.0
	if frost > 1.0 or frozen:
		var f := 1.0 if frozen else clampf(frost / 100.0, 0.0, 1.0)
		arc(o, r, PI * 0.5 - 0.7, PI * 0.5 + 0.7, Color(INK, 0.18 * alpha), 2.6)
		arc(o, r, PI * 0.5 + 0.7 - 1.4 * f, PI * 0.5 + 0.7, Color(0.74, 0.90, 1.0, alpha), 2.6)


func scope(o: Vector2, key: String, zoom: float) -> void:
	var c := Color(0.02, 0.02, 0.02, 0.85 * zoom)
	var r := size.y * 0.42
	var thin := 1.3 * k
	for d in [Vector2.LEFT, Vector2.RIGHT, Vector2.DOWN]:
		strokes.draw_line(o + d * 7.0 * k, o + d * r * 0.42, c, thin, true)
		strokes.draw_line(o + d * r * 0.42, o + d * r * 0.99, c, 4.0 * k, true)
	strokes.draw_line(o + Vector2.UP * r * 0.62, o + Vector2.UP * r * 0.99, c, 4.0 * k, true)
	for i in range(1, 5):
		var y := r * 0.42 * i / 5.0
		strokes.draw_line(o + Vector2(-5.0 * k, y), o + Vector2(5.0 * k, y), c, thin, true)
		for s in [-1.0, 1.0]:
			strokes.draw_line(o + Vector2(s * y, -4.0 * k), o + Vector2(s * y, 4.0 * k), c, thin, true)
	strokes.draw_circle(o, 1.9 * k, Color(AMBER if key == "vicar" else Color(0.72, 0.90, 1.0), zoom), true, -1.0, true)
	if key == "vicar":
		# Patience: the ring closes while the hunter holds his breath.
		var f: float = player.weapons.focus
		if f > 0.02:
			strokes.draw_arc(o, 30.0 * k, -PI * 0.5 - PI * f, -PI * 0.5 + PI * f, 48, Color(AMBER, zoom * (0.45 + 0.5 * f)), (1.4 + 1.2 * float(f >= 1.0)) * k, true)
		holy(o, Color(1, 1, 1, zoom))
	else:
		frost_arc(o, 34.0 * k, zoom)


func reload_ring(o: Vector2, alpha: float) -> void:
	var t: float = player.reload_progress
	if t < 0.0:
		return
	var r := 38.0 * k
	arc(o, r, 0.0, TAU, Color(INK, 0.13 * alpha), 2.0)
	arc(o, r, -PI * 0.5, -PI * 0.5 + TAU * t, Color(INK, 0.9 * alpha), 2.4)


func hit_mark(o: Vector2) -> void:
	var life := 0.30 if hit_weak else 0.20
	if hit_broken:
		life = 0.55
	if hit_age > life:
		return
	var t := hit_age / life
	var c := Color(AMBER if hit_weak or hit_broken else INK, 1.0 - t * t)
	var from := (8.0 + 5.0 * (1.0 - pow(1.0 - t, 3.0))) * k
	var long := (8.0 + 7.0 * hit_power + (4.0 if hit_weak else 0.0)) * k
	for i in 4:
		var d := Vector2.from_angle(PI * 0.25 + PI * 0.5 * i)
		line(o + d * from, o + d * (from + long), c, 3.0 if hit_weak else 2.0)
	if hit_broken:
		arc(o, (22.0 + 26.0 * t) * k, 0.0, TAU, Color(AMBER, 1.0 - t), 2.0)


func hook_mark() -> void:
	if hook_seen <= 0.02 or not hook.has("point") or player.camera.is_position_behind(hook.point):
		return
	var at: Vector2 = player.camera.unproject_position(hook.point)
	var r := (17.0 - 5.0 * hook_seen) * k
	var c := Color(INK, 0.85 * hook_seen)
	for i in 4:
		var d := Vector2.from_angle(PI * 0.5 * i)
		var n := d.orthogonal()
		line(at + d * r - n * 3.6 * k - d * 3.6 * k, at + d * r, c, 1.6)
		line(at + d * r + n * 3.6 * k - d * 3.6 * k, at + d * r, c, 1.6)


func reveal(at: Vector3) -> void:
	if player.camera.is_position_behind(at):
		return
	var p: Vector2 = player.camera.unproject_position(at)
	var r := (9.0 + 1.5 * sin(player.clock * 5.0)) * k
	var c := Color(AMBER, 0.9)
	var q := [p + Vector2(0, -r), p + Vector2(r, 0), p + Vector2(0, r), p + Vector2(-r, 0)]
	for i in 4:
		line(q[i].lerp(q[(i + 1) % 4], 0.18), q[i].lerp(q[(i + 1) % 4], 0.82), c, 1.7)
