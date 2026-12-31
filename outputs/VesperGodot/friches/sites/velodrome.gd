extends "res://friches/sites/works/place.gd"
## Le Vélodrome: a hunting ground inside a ring of planks. The south-east bend has fallen and lets the beasts
## in; the east one leans on grass terraces, the west one stands on its trestles, and both are steep enough to
## run up and leap from. North, the stand with its glass awning and the mechanics' workshop under the rows;
## south, the judges' tower and the bell of the last lap. Models: outputs/Blender/friches/works_track.py.
## When no beast is in, one lap can be run against a bicycle that nobody rides; it keeps the pace of the best
## time, and once beaten it goes for a turn by itself in the evening.

const WOOD := {"moss": 0.75, "rust": 0.30}
const EARTH := {"moss": 2.8}

# The ring as works_track.py draws it: half length of a straight, foot radius of the bends, width of the track.
const HALF := 9.0
const RI := 18.5
const WIDE := 7.0
const LOOP := 4.0 * HALF + TAU * RI
const GAP := [HALF + RI * (24.0 / 180.0 + 0.5) * PI, HALF + RI * (60.0 / 180.0 + 0.5) * PI]   # nothing left of the planks there
const JOSSE := 18.6                # seconds of the first lap to beat
const REST := -1000.0

var bell := Vector3.ZERO
var ghost := {}                    # the bicycle: node, wheels, cranks
var ride := REST                   # seconds since the pistol, negative during the count, REST: nobody rides
var pace := JOSSE                  # what the bicycle takes for this lap
var racing := false                # the hunter runs too
var player_game
var run_u := 0.0                   # what the hunter has covered, and where along the ring
var last_u := 0.0
var wheel_turn := 0.0
var hum: AudioStreamPlayer3D
var board                          # ecran.gd
var slate: Label3D
var petals: GPUParticles3D
var party: MultiMeshInstance3D     # lamps over the track, once somebody has run again
var party_lights: Array = []
var lit := 0.0
var count := 0
var wait_ := 40.0


func base() -> Transform3D:
	return Transform3D(Basis(), at(0, 0))


func begin(owner, data: Dictionary) -> void:
	super(owner, data)
	petals = breathe({"amount": 260, "life": 4.0, "box": Vector3(0.6, 0.3, 3.4), "way": Vector3.UP, "spread": 42.0, "speed": Vector2(3.0, 8.0), "damp": 1.8, "once": true, "burst": 0.85,
		"fall": Vector3(0, -2.2, 0), "swirl": 0.4, "turn": 300.0, "quad": 0.10, "size": Vector2(0.6, 1.3), "room": 16.0,
		"colors": [Color(1, 1, 1, 0.9), Color(1, 1, 1, 0.95), Color(1, 1, 1, 0.0)],
		"hues": [Color(0.86, 0.30, 0.20), Color(0.93, 0.70, 0.22), Color(0.93, 0.90, 0.82), Color(0.24, 0.42, 0.56), Color(0.62, 0.72, 0.30)]})


func plan() -> void:
	var c: Vector2 = place.at
	footprints.append(Rect2(c + Vector2(-15.6, -36.2), Vector2(31.2, 10.6)))
	footprints.append(Rect2(c + Vector2(-2.6, 25.2), Vector2(5.2, 4.6)))
	# The ring itself: no tree grows through the planks that are left.
	for k in 26:
		var a := k * TAU / 26.0
		var x := clampf(cos(a) * 40.0, -9.0, 9.0) + cos(a) * 22.0
		clearings.append([Vector3(c.x + x, c.y + sin(a) * 22.0, 6.0), 0.9])
	for q in [Vector2(36, -16), Vector2(38, -6), Vector2(27, -24), Vector2(-33, 0), Vector2(-28, -18), Vector2(-28, 18), Vector2(0, -41)]:
		clearings.append([Vector3(c.x + q.x, c.y + q.y, 7.0), 0.6])
	for x in [-9.0, 0.0, 9.0]:
		clearings.append([Vector3(c.x + x, c.y, 17.5), 0.30])
	lairs.append({"at": at(0, 0), "radius": 18.0})


func far(node: Node3D) -> void:
	outline(node, "velodrome_loin", base(), WOOD)


func build() -> void:
	var f := base()
	var m: Resource = await piece("velodrome", f, WOOD)
	await piece("velodrome_terre", f, EARTH)
	# Bicycles, where their riders got off.
	var paints := [Color(0.42, 0.10, 0.06), Color(0.10, 0.22, 0.20), Color(0.46, 0.30, 0.09), Color(0.09, 0.12, 0.20), Color(0.44, 0.40, 0.30)]
	var i := 0
	for q in [[spot_of(m, f, "stand_a"), 100.0, 0.10], [spot_of(m, f, "stand_b"), 78.0, -0.12], [at(3.0, 25.9, 0.0), 96.0, -0.20], [at(8.4, 14.6, 0.10), 40.0, 1.36], [f * Vector3(-7.2, 1.5, -26.6), 4.0, -0.16], [at(-31.6, 15.6, 0.0), 122.0, 0.22]]:
		var t := Transform3D(Basis(Vector3.UP, deg_to_rad(q[1])) * Basis(Vector3.RIGHT, q[2]), q[0])
		await piece("velo", t, {"paint": paints[i % paints.size()], "moss": 0.35, "rust": 0.42, "solid": false, "marks": false, "plants": false, "seed": float(i)})
		i += 1
	await breath()
	var bench := spot_of(m, f, "bench")
	thing("lanterne", Transform3D(Basis(), bench), Vector3(1.9, 0, -0.05), 10.0, 0.0, 60.0)
	thing("bidon", Transform3D(Basis(), bench), Vector3(-0.9, 0, -0.12), 0.0, 0.0, 40.0)
	thing("marteau", Transform3D(Basis(), bench), Vector3(-0.3, 0, 0.05), 70.0, 0.0, 40.0)
	thing("caisse_a", Transform3D(Basis(), f * Vector3(-13.7, -0.05, -33.6)), Vector3.ZERO, 12.0, 0.9)
	thing("tabouret", Transform3D(Basis(), f * Vector3(-9.3, -0.05, -34.0)), Vector3.ZERO, 20.0, 0.0, 60.0)
	thing("seau", Transform3D(Basis(), f * Vector3(-6.4, -0.05, -31.4)), Vector3.ZERO, 0.0, 0.0, 60.0)
	thing("panier", Transform3D(Basis(), f * Vector3(10.2, 3.80, -31.0)), Vector3.ZERO, 30.0, 0.0)
	lamp(bench + Vector3(1.9, 0.42, -0.05), Color(1.0, 0.66, 0.34), 1.3, 8.0)
	await breath()
	if FileAccess.file_exists(FOLDER + "velo_guirlande.res"):
		await lampions(f)
	await starting_line()
	await hear(["pistolet", "tour", "rouelibre:loop"])
	for q in [[-41.0, 21.0, 1.05], [-44.0, -14.0, 1.15], [20.0, 41.0, 1.0], [44.0, 24.0, 0.95], [-20.0, -40.0, 0.95], [27.0, -41.0, 1.1]]:
		world.flora.tree(at(q[0], q[1], -0.1), q[2])
	await settle()

	bell = spot_of(m, f, "bell")
	acts.append({"at": spot_of(m, f, "ringer"), "text": "Sonner la cloche du dernier tour", "do": last_lap, "reach": 2.4})
	acts.append({"at": f * Vector3(-0.8, 0, -17.2) + Vector3(0, at(-0.8, -17.2).y - f.origin.y + 0.9, 0), "text": "Courir un tour contre le vélo de Josse", "do": challenge, "reach": 3.0})
	relics.append({"id": "velodrome", "at": spot_of(m, f, "relic"), "title": "Ordre d’arrivée, dernier dimanche",
		"text": "Premier : Josse, sur le vélo de son frère. Second : son frère, à pied. Troisième : un chevreuil, hors concours. Temps : beau. La cloche du dernier tour n’a pas été sonnée, personne ne voulait que ça finisse."})
	vistas.append({"at": spot_of(m, f, "vista"), "name": "Faîte de la tribune du Vélodrome"})
	vistas.append({"at": spot_of(m, f, "lookout"), "name": "Tour des juges"})


## Strings of lamps along the flags and the awning. They come on again with the first lap, then every evening.
func lampions(f: Transform3D) -> void:
	var m: Resource = await piece("velo_guirlande", f, {"moss": 0.0, "rust": 0.4, "solid": false, "marks": false, "plants": false})
	party = bulbs(m.get_meta("bulbs").map(func(q: Dictionary) -> Array: return [f * q.p, q.r, Color(q.c.x, q.c.y, q.c.z)]), null, 0.16)
	for q in [Vector3(-7.0, 6.2, -17.0), Vector3(6.0, 6.2, -17.0), Vector3(-3.0, 7.0, 0.0), Vector3(3.0, 6.0, 15.0)]:
		party_lights.append(lamp(f * q, Color(1.0, 0.70, 0.38), 0.0, 19.0))
		lamps.pop_back()
	lit = 1.0 if kept().has("best") else 0.0
	party.material_override.set_shader_parameter("lit", 1.15 * lit)


## The bicycle that waits on the line, and the striped post beside it.
func starting_line() -> void:
	var post := Transform3D(Basis(), at(-2.3, -17.5, 0.0))
	var m: Resource = await piece("velo_depart", post, {"moss": 0.2, "rust": 0.3, "plants": false})
	slate = Label3D.new()
	slate.position = spot_of(m, post, "slate")
	slate.pixel_size = 0.0016
	slate.font_size = 72
	slate.outline_size = 0
	slate.modulate = Color(0.90, 0.89, 0.84, 0.88)
	slate.shaded = true
	slate.visibility_range_end = 40.0
	host.add_child(slate)
	chalk()
	var root := Node3D.new()
	host.add_child(root)
	var paint := {"paint": Color(0.40, 0.09, 0.05), "moss": 0.1, "rust": 0.25, "solid": false, "marks": false, "plants": false, "seed": 2.0}
	var parts := {}
	for q in [["body", "velo_cadre", Vector3.ZERO], ["rear", "velo_roue", Vector3(-0.52, 0.34, 0)], ["front", "velo_roue", Vector3(0.52, 0.34, 0)], ["cranks", "velo_pedalier", Vector3(-0.07, 0.30, 0)]]:
		var node := Node3D.new()
		node.position = q[2]
		root.add_child(node)
		var before := host
		host = node
		await piece(q[1], Transform3D(), paint)
		host = before
		parts[q[0]] = node
	ghost = {"node": root, "parts": parts}
	place_bicycle(0.0, 0.0)
	host.add_child(petals)
	board = load("res://friches/sites/works/ecran.gd").new()
	host.add_child(board)


func chalk() -> void:
	var best: float = kept().get("best", 0.0)
	slate.text = "Josse   %s\nVous   %s" % [clock_text(JOSSE), clock_text(best) if best > 0.0 else "…"]


func clock_text(t: float) -> String:
	return "%d s %d" % [int(t), int(fposmod(t, 1.0) * 10.0)]


# ---------------------------------------------------------------- the ring, as works_track.py draws it

## Foot of the track u metres from the start: [point (x, z), way out, depth in the bend].
func path(u: float) -> Array:
	u = fposmod(u, LOOP)
	var s1 := HALF
	var s2 := HALF + PI * RI
	var s3 := 3.0 * HALF + PI * RI
	var s4 := 3.0 * HALF + TAU * RI
	if u < s1:
		return [Vector2(u, -RI), Vector2(0, -1), u - s1]
	if u < s2:
		var n := Vector2.from_angle((u - s1) / RI - PI * 0.5)
		return [Vector2(HALF, 0) + n * RI, n, minf(u - s1, s2 - u)]
	if u < s3:
		return [Vector2(HALF - (u - s2), RI), Vector2(0, 1), maxf(s2 - u, u - s3)]
	if u < s4:
		var n := Vector2.from_angle((u - s3) / RI + PI * 0.5)
		return [Vector2(-HALF, 0) + n * RI, n, minf(u - s3, s4 - u)]
	return [Vector2(u - LOOP, -RI), Vector2(0, -1), s4 - u]


## Frame of a wheel on the boards, w metres up the slope: x the way of the race, y out of the boards.
func track(u: float, w: float) -> Transform3D:
	var q := path(u)
	var bank := deg_to_rad(13.0 + 27.0 * smoothstep(-4.0, 13.0, float(q[2])))
	var a := 0.72 * bank
	var k := 0.32 * bank / WIDE
	var out := (sin(a + k * w) - sin(a)) / k
	var up := (cos(a) - cos(a + k * w)) / k
	var p: Vector2 = q[0] + q[1] * out
	var foot := at(q[0].x, q[0].y)
	var n := Vector3(q[1].x, 0, q[1].y)
	var nrm := Vector3.UP * cos(a + k * w) - n * sin(a + k * w)
	# Where the planks have fallen it goes through the grass.
	var v := fposmod(u, LOOP)
	var lost := smoothstep(GAP[0] - 1.5, GAP[0] + 1.0, v) * (1.0 - smoothstep(GAP[1] - 1.0, GAP[1] + 1.5, v))
	var g := at(p.x, p.y)
	var y := lerpf(foot.y + 0.27 + up, g.y + 0.02, lost)
	nrm = nrm.lerp(Vector3.UP * 0.92 - n * 0.30, lost).normalized()
	var way := Vector3(-q[1].y, 0, q[1].x)
	return Transform3D(Basis(way, nrm, way.cross(nrm)).orthonormalized(), Vector3(g.x, y, g.z))


## Where somebody is along the ring, and how far up from its foot (below zero: on the grass).
func along(p: Vector3) -> Vector2:
	var x: float = p.x - place.at.x
	var z: float = p.z - place.at.y
	if absf(x) <= HALF:
		return Vector2(fposmod(x, LOOP) if z < 0.0 else HALF + PI * RI + HALF - x, absf(z) - RI)
	if x > 0.0:
		var d := Vector2(x - HALF, z)
		return Vector2(HALF + RI * (d.angle() + PI * 0.5), d.length() - RI)
	var d := Vector2(x + HALF, z)
	return Vector2(3.0 * HALF + PI * RI + RI * (fposmod(d.angle(), TAU) - PI * 0.5), d.length() - RI)


func place_bicycle(u: float, turned: float) -> void:
	var bend: float = smoothstep(-4.0, 13.0, float(path(u)[2]))
	var t := track(u, 0.75 + 1.2 * bend)
	wheel_turn += turned / 0.34
	ghost.node.transform = t
	for name in ["rear", "front"]:
		ghost.parts[name].basis = Basis(Vector3.BACK, -wheel_turn)
	ghost.parts.cranks.basis = Basis(Vector3.BACK, -wheel_turn * 0.36)


# ---------------------------------------------------------------- one lap

func challenge(game) -> void:
	if ride > REST:
		return
	if threatened(game, at(0, 0)):
		game.notify("La piste est prise : la bête d’abord", "warn")
		return
	player_game = game
	racing = true
	pace = minf(JOSSE, kept().get("best", JOSSE))
	ride = -3.2
	count = 4
	run_u = 0.0
	last_u = 0.0


## Metres covered by the bicycle, t seconds after the pistol: two seconds to get going, then even.
func covered(t: float) -> float:
	var v := LOOP / (pace - 1.0)
	return v * (t * t * 0.25 if t < 2.0 else t - 1.0)


func lap(delta: float) -> void:
	var before := ride
	ride += delta
	if ride < 0.0:
		var n := ceili(-ride)
		if racing and n < count and n <= 3:
			count = n
			board.write("Un tour de piste", str(n), "L’air de Josse : %s" % clock_text(pace))
			voice("tour", bell, -9.0, 140.0, false, 0.75)
		return
	if before < 0.0:
		if racing:
			voice("pistolet", at(-2.3, -17.5, 2.0), 0.0, 260.0)
			last_lap(player_game)
			var me := along(player_game.here())
			last_u = wrapf(me.x, -LOOP * 0.5, LOOP * 0.5)
			run_u = last_u
			if last_u > 2.5 or last_u < -9.0 or me.y > 9.0 or me.y < -5.0:
				board.write("Faux départ", "On part de la ligne", "", 4.0)
				stop()
				return
		hum = voice("rouelibre", ghost.node.position, -4.0, 45.0, true)
	var gone := covered(ride)
	if gone < LOOP:
		place_bicycle(gone, gone - covered(maxf(ride - delta, 0.0)))
	else:
		place_bicycle(0.0, 0.0)
		if hum:
			hum.queue_free()
			hum = null
		if not racing:
			ride = REST
			return
	if hum:
		hum.position = ghost.node.position
	if not racing:
		return
	var me := along(player_game.here())
	var step := wrapf(me.x - last_u, -LOOP * 0.5, LOOP * 0.5)
	if me.y > -4.0 and me.y < 11.0 and absf(step) < 7.0:
		run_u += step
		last_u = me.x
	var off: bool = me.y <= -4.0 or me.y >= 11.0 or absf(step) >= 7.0
	board.write("Revenez sur la piste" if off else "Un tour de piste", clock_text(ride), "%d m" % maxi(0, ceili(LOOP - run_u)))
	if run_u >= LOOP - 0.3:
		arrive()
	elif ride > 60.0 or player_game.hunting or not player_game.input_enabled:
		board.write("Le tour est perdu", "Ce n’est pas grave", "Il recommence quand on veut", 4.0)
		stop()


func arrive() -> void:
	var t := ride
	var best: float = kept().get("best", 0.0)
	var first: bool = not kept().has("won")
	if best == 0.0 or t < best:
		keep("best", t)
		chalk()
	var line := "Record battu" if best > 0.0 and t < best else ("À %s de votre record" % clock_text(t - best) if best > 0.0 else "")
	if t < pace:
		petals.position = track(0.0, 2.0).origin + Vector3(0, 0.4, 0)
		petals.restart()
		voice("tour", bell, 3.0, 200.0)
		board.write("Premier", clock_text(t), line if line else "Josse vous attend à l’arrivée, à pied", 6.0)
		if first:
			gift("won", "Un tour devant le vélo de Josse", 90)
	else:
		board.write("Second", clock_text(t), "Le vélo de Josse est arrivé avant vous", 6.0)
	stop()


func stop() -> void:
	racing = false
	if hum:
		hum.queue_free()
		hum = null
	if covered(maxf(ride, 0.0)) >= LOOP or ride < 2.0:
		ride = REST
		place_bicycle(0.0, 0.0)


func update(camera: Camera3D, delta: float) -> void:
	super(camera, delta)
	if ghost.is_empty():
		return
	if party and kept().has("best") and lit < 1.0:
		lit = minf(lit + delta / 5.0, 1.0)
		party.material_override.set_shader_parameter("lit", 1.15 * lit)
	var glow := lit * dusk()
	for l in party_lights:
		l.visible = glow > 0.02
		l.light_energy = 2.6 * glow
	if ride > REST:
		lap(delta)
		return
	# Beaten once, it goes for a turn by itself at the end of the day.
	if world.light.hour > 18.4 and world.light.hour < 21.5 and kept().has("won") and near(camera) < 95.0:
		wait_ -= delta
		if wait_ < 0.0 and not threatened(the_game(), at(0, 0)):
			wait_ = 55.0
			pace = 26.0
			racing = false
			ride = -0.01


func last_lap(_game) -> void:
	for k in 3:
		voice("tour", bell, 3.0 - k * 1.5, 200.0)
		await host.get_tree().create_timer(0.55).timeout
		if not is_instance_valid(host):
			return
