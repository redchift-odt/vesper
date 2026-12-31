extends "res://friches/sites/chemins/lieu.gd"
## Le Terminus: line 7 stopped here and the vine got on. Somebody sleeps on the rear bench, shoes hung to dry.
## The board of departures still works by hand: turn its crank and it announces the nearest place nobody has
## told you about, which the map then remembers. Models: outputs/Blender/friches/chemin_terminus.py.

const Board := preload("res://friches/sites/chemins/tableau.gd")
const WINDS := ["↑", "↗", "→", "↘", "↓", "↙", "←", "↖"]
## What the last lines say, one after the other.
const NEWS := [["Vesper", "supprimé"], ["Hier", "complet"], ["Demain", "à l’heure"], ["La malle", "attendue"], ["Tramway 7", "endormi"], ["La mer", "tout droit"],
	["Le printemps", "en gare"], ["Les absents", "voie 7"], ["Retard", "cent douze ans"], ["Rien", "à l’heure"], ["Le retour", "à pied"], ["Un ours", "voie 2"]]

var board
var turned := -1.0                 # seconds since the crank was taken
var angle := 0.0
var news := 0
var lamp: OmniLight3D


func plan() -> void:
	super()
	if offers():
		acts.append({"at": spot("tableau"), "text": "Tourner la manivelle des départs", "do": crank, "reach": 2.6})


func dress_up() -> void:
	var m := marks_of("tableau")[0] as Dictionary
	board = Board.new(host, frame_of(m))
	board.write([["Départs", "ligne 7", Board.CREAM], ["", "", Board.CREAM], ["Ves  r", "sup  im", Board.CREAM], ["", "", Board.CREAM], ["  mer", "bi ntôt", Board.CREAM], ["", "", Board.CREAM]], true)
	await breath()
	lamp = OmniLight3D.new()
	lamp.light_color = Color(1.0, 0.76, 0.46)
	lamp.omni_range = 5.0
	lamp.omni_attenuation = 1.5
	lamp.light_energy = 0.0
	lamp.visible = false
	host.add_child(lamp)
	lamp.global_position = m.at + Vector3(0, 0.35, 0.85)


func crank(_game) -> void:
	if turned >= 0.0 and turned < 5.5:
		return
	turned = 0.0
	hush(12.0)
	voice("cliquet", moving.manivelle.global_position, 0.0, 6.0)
	later(1.0, announce)


## The two nearest places the hunter has never set foot in, those the map does not show first.
func missing() -> Array:
	var g = game()
	var out := []
	if g == null or not "journey" in g or not g.journey.ready():
		return out
	for p in g.journey.atlas.plan.places:
		var q: Vector2 = g.journey.atlas.places[p.key].at
		if p.key == key or g.journey.found(p.key):
			continue
		out.append({"name": p.name, "at": q, "far": q.distance_to(place.at) + (900.0 if g.journey.known(q) else 0.0), "steps": q.distance_to(place.at)})
	out.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.far < b.far)
	return out.slice(0, 2)


func announce() -> void:
	voice("palettes", board.node.global_position, 2.0, 7.0)
	var lines := [["Départs", "ligne 7", Board.CREAM]]
	var next := missing()
	for p in next:
		var way: Vector2 = p.at - place.at
		var wind: String = WINDS[posmod(roundi(atan2(way.x, -way.y) / (PI / 4.0)), 8)]
		lines.append([p.name, "", Board.AMBER if p == next[0] else Board.CREAM])
		lines.append(["  %s %d m" % [wind, int(p.steps / 10.0) * 10], "voie libre" if p == next[0] else "à pied", Board.CREAM])
	while lines.size() < Board.ROWS:
		var n: Array = NEWS[news % NEWS.size()]
		lines.append([n[0], n[1], Board.RED if n[1] == "supprimé" else Board.CREAM])
		news += 1
	board.write(lines)
	board.goal = 1.0
	later(3.4, func() -> void:
		var g = game()
		voice("tram", at(-2.4, -1.6, 2.6), -1.0, 12.0)
		if g and not next.is_empty():
			g.journey.reveal(next[0].at, 150.0)
			var first := gift(110, "Le tableau savait encore un départ : %s. C’est sur ta carte." % next[0].name, {"cuivre_rouille": 2})
			if not first:
				g.notify("Voie libre : %s, à %d m. C’est sur ta carte." % [next[0].name, int(next[0].steps / 10.0) * 10], "good")
		elif g and not gift(110, "Le tableau n’a plus un départ à t’apprendre. Tu connais toute la ligne, et le reste.", {"cuivre_rouille": 2}):
			g.notify("Tu connais toute la ligne, et le reste.", "good"))


func move(delta: float, _t: float) -> void:
	if board == null:
		return
	board.update(delta)
	lamp.light_energy = board.shine * lerpf(0.5, 1.5, night)
	lamp.visible = board.shine > 0.01
	if turned < 0.0:
		return
	turned += delta
	if turned < 1.5:
		angle -= delta * TAU * 2.7 * smoothstep(0.0, 0.2, turned) * (1.0 - smoothstep(1.1, 1.5, turned))
	moving.manivelle.transform = rest_pose.manivelle * Transform3D(Basis(Vector3.BACK, angle), Vector3.ZERO)
	if turned > 75.0:                  # the dynamo has nothing left
		board.goal = 0.0
		turned = -1.0
