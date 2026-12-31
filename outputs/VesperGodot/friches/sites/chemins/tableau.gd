extends RefCounted
## The board of departures: a hundred and thirty-two letters that fall into place. One draw; the cards turn in
## palettes.gdshader. Letters and measures come from outputs/Blender/friches/chemin_gestes.py.

const SHADER := preload("res://friches/sites/chemins/palettes.gdshader")
const LETTERS := " ABCDEFGHIJKLMNOPQRSTUVWXYZÉÈÊÎÔÇ0123456789'’-:.,!?←↑→↓↗↘↙↖"
const COLS := 22
const ROWS := 6
const STEP := Vector2(0.112, 0.168)
const CARD := Vector2(0.104, 0.158)
const CREAM := Color(0.93, 0.88, 0.74)
const AMBER := Color(1.0, 0.66, 0.20)
const RED := Color(0.93, 0.36, 0.22)

var node := MultiMeshInstance3D.new()
var skin := ShaderMaterial.new()
var mm := MultiMesh.new()
var shown := PackedInt32Array()
var age := 100.0
var shine := 0.0
var goal := 0.0


func _init(host: Node3D, frame: Transform3D) -> void:
	skin.shader = SHADER
	var image := Image.load_from_file("res://friches/tex/chemins/palettes.webp")
	if image:
		image.generate_mipmaps()
		skin.set_shader_parameter("letters", ImageTexture.create_from_image(image))
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.use_colors = true
	mm.mesh = cards()
	mm.instance_count = COLS * ROWS
	shown.resize(COLS * ROWS)
	for i in COLS * ROWS:
		var p := Vector3((i % COLS - (COLS - 1) * 0.5) * STEP.x, ((ROWS - 1) * 0.5 - i / COLS) * STEP.y, 0.0)
		mm.set_instance_transform(i, Transform3D(Basis(), p))
		mm.set_instance_color(i, CREAM)
		mm.set_instance_custom_data(i, Color(0, 0, 0, 0))
	node.multimesh = mm
	node.material_override = skin
	node.transform = frame
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.custom_aabb = AABB(Vector3(-1.4, -0.7, -0.2), Vector3(2.8, 1.4, 0.4))
	node.visibility_range_end = 70.0
	host.add_child(node)


## Three halves of a card: above, below, and the one that falls between them.
static func cards() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var w := CARD.x * 0.5
	var h := CARD.y * 0.5
	for part in 3:
		var s := -1.0 if part == 1 else 1.0
		var z := 0.0 if part < 2 else 0.001
		for q in [[-w, 0.0], [w, 0.0], [w, 1.0], [-w, 0.0], [w, 1.0], [-w, 1.0]]:
			st.set_uv2(Vector2(part * 0.5, 0.0))
			st.set_uv(Vector2(q[0] / (2.0 * w) + 0.5, q[1]))
			st.set_normal(Vector3.BACK)
			st.add_vertex(Vector3(q[0], s * (0.0008 + q[1] * h), z))
	return st.commit()


static func plain(text: String) -> String:
	var out := text.to_upper()
	for pair in [["À", "A"], ["Â", "A"], ["Û", "U"], ["Ù", "U"], ["Ü", "U"], ["Ï", "I"], ["Ë", "E"], ["Œ", "OE"], ["Æ", "AE"], ["·", "-"], ["–", "-"], ["—", "-"], ["\u00a0", " "]]:
		out = out.replace(pair[0], pair[1])
	return out


## lines: [[text on the left, text on the right, colour], ...]. sudden: no card falls.
func write(lines: Array, sudden := false) -> void:
	age = 100.0 if sudden else 0.0
	for r in ROWS:
		var left := ""
		var right := ""
		var ink := CREAM
		if r < lines.size():
			left = plain(lines[r][0])
			right = plain(lines[r][1])
			ink = lines[r][2]
		var gap := maxi(COLS - left.length() - right.length(), 0)
		var line := (left + " ".repeat(gap) + right).left(COLS)
		for c in COLS:
			var i := r * COLS + c
			var to := maxi(LETTERS.find(line[c]), 0) if c < line.length() else 0
			var falls := 0 if sudden else 5 + (c * 7 + r * 11) % 6 + int(c * 1.1) + r
			if not sudden and to == 0 and shown[i] == 0:
				falls = 2 + (c * 5 + r * 3) % 4
			mm.set_instance_color(i, Color(ink, 1.0))
			mm.set_instance_custom_data(i, Color(to if sudden else shown[i], to, 0.0 if sudden else 0.05 + (c * 3 + r * 5) % 7 * 0.02, falls))
			shown[i] = to


func update(delta: float) -> void:
	if age < 20.0:
		age += delta
	shine = move_toward(shine, goal, delta * (2.5 if goal > shine else 0.12))
	skin.set_shader_parameter("age", age)
	skin.set_shader_parameter("glow", shine)
