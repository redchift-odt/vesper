extends RefCounted
## Weapons, hands and small tools of the first-person view: loads the packed scenes of
## models/arms and the sheets of tex/arms once, decodes them ahead of time in the background.

const Pix := preload("res://friches/pix.gd")
const MODELS := "res://friches/models/arms/"
const TEX := "res://friches/tex/arms/"
const SKIN := preload("res://friches/player_arms.gdshader")
const LEAF := preload("res://friches/player_arms_leaf.gdshader")
const BOW := preload("res://friches/player_arms_bow.gdshader")
const BOW_LEAF := preload("res://friches/player_arms_bow_leaf.gdshader")
const GLASS := preload("res://friches/player_glass.gdshader")

## Weapon of each class model, and the hands that hold it.
const ARMS := {"Field0": "breakwater", "Field1": "swift", "Field2": "watch", "Field5": "thorn", "Field6": "flare", "Field7": "glacier"}
const HANDS := {"breakwater": "rook", "swift": "wisp", "watch": "vicar", "thorn": "briar", "flare": "cinder", "glacier": "rime"}

## Clear matters: tint (alpha = body of the glass), rough, glow, pulse, swirl.
const CLEAR := {
	"lens": [Color(0.30, 0.42, 0.55, 0.35), 0.03, 0.0, 0.0, 0.0],
	"horn": [Color(0.78, 0.52, 0.30, 0.62), 0.22, 0.0, 0.0, 0.0],
	"lilac": [Color(0.72, 0.52, 1.0, 0.45), 0.08, 0.9, 0.6, 0.6],
	"blown": [Color(0.72, 0.88, 0.94, 0.20), 0.05, 0.0, 0.0, 0.0],
	"frostlight": [Color(0.55, 0.88, 1.0, 0.55), 0.10, 1.5, 0.7, 1.0],
	"frostdrop": [Color(0.55, 0.88, 1.0, 0.55), 0.10, 1.5, 0.7, 1.0],
	"embers": [Color(1.0, 0.24, 0.02, 1.0), 0.6, 1.5, 1.0, 1.0],
	"seve": [Color(0.72, 0.95, 0.40, 0.55), 0.08, 1.1, 0.6, 0.7],
	"amber": [Color(1.0, 0.62, 0.16, 0.60), 0.08, 0.55, 0.3, 0.4],
	"potion": [Color(0.42, 0.62, 0.24, 0.72), 0.06, 0.25, 0.4, 0.8],
	"scaleglass": [Color(0.52, 0.84, 0.95, 0.46), 0.05, 0.34, 0.4, 0.5],
}

static var scenes := {}
static var sheets := {}          # name -> ImageTexture
static var pictures := {}        # name -> Image, decoded and waiting for the main thread
static var jobs := {}            # name -> task id
static var lock := Mutex.new()
static var matters := {}


static func scene(name: String) -> PackedScene:
	if not scenes.has(name):
		var path := MODELS + name + ".scn"
		scenes[name] = load(path) if ResourceLoader.exists(path) else null
	return scenes[name]


static func has_arm(name: String) -> bool:
	return FileAccess.file_exists(MODELS + name + ".scn")


static func decode(name: String) -> void:
	var im := Pix.read(TEX + name + ".webp")
	lock.lock()
	pictures[name] = im
	lock.unlock()


## Starts decoding every sheet of a weapon and of its hands, without waiting.
static func warm(arm: String) -> void:
	for owner in [arm, "hand_" + HANDS.get(arm, "")]:
		for s in ["a", "b"]:
			for k in ["c", "m", "n"]:
				var name := "%s_%s_%s" % [owner, s, k]
				if sheets.has(name) or jobs.has(name) or not FileAccess.file_exists(TEX + name + ".webp"):
					continue
				jobs[name] = WorkerThreadPool.add_task(decode.bind(name))


## Lets go of the sheets of the other weapons: one class is in hand at a time (about 100 MB of pictures).
static func forget_others(arm: String) -> void:
	for owner: String in ARMS.values():
		if owner == arm:
			continue
		for who: String in [owner, "hand_" + String(HANDS[owner])]:
			for table: Dictionary in [matters, sheets]:
				for key: String in table.keys():
					if key.begins_with(who + "/") or key.begins_with(who + "_"):
						table.erase(key)


static func sheet(name: String) -> Texture2D:
	if sheets.has(name):
		return sheets[name]
	if jobs.has(name):
		WorkerThreadPool.wait_for_task_completion(jobs[name])
		jobs.erase(name)
	if not pictures.has(name):
		if not FileAccess.file_exists(TEX + name + ".webp"):
			return null
		decode(name)
	var im: Image = pictures[name]
	pictures.erase(name)
	sheets[name] = ImageTexture.create_from_image(im) if im else null
	return sheets[name]


## Material of one piece: "skinA", "leafB" (sheets of its owner) or a clear matter.
static func matter(owner: String, kind: String) -> ShaderMaterial:
	var key := owner + "/" + kind
	if matters.has(key):
		return matters[key]
	var m := ShaderMaterial.new()
	if CLEAR.has(kind):
		var q: Array = CLEAR[kind]
		m.shader = GLASS
		m.set_shader_parameter("tint", q[0])
		m.set_shader_parameter("rough", q[1])
		m.set_shader_parameter("glow", q[2])
		m.set_shader_parameter("pulse", q[3])
		m.set_shader_parameter("swirl", q[4])
		if kind == "blown":
			m.set_shader_parameter("rime", 0.8)
		elif kind == "embers":
			m.set_shader_parameter("heat", 1.0)
		elif kind == "frostlight":
			m.set_shader_parameter("span", Vector2(-0.0795, -0.0205))
	else:
		var leaf := kind.begins_with("leaf")
		if owner == "thorn":
			m.shader = BOW_LEAF if leaf else BOW
		else:
			m.shader = LEAF if leaf else SKIN
		var s := kind.right(1).to_lower()
		m.set_shader_parameter("paint", sheet("%s_%s_c" % [owner, s]))
		m.set_shader_parameter("matter", sheet("%s_%s_m" % [owner, s]))
		m.set_shader_parameter("relief", sheet("%s_%s_n" % [owner, s]))
		if owner == "glacier":              # silver blackens, it does not rust
			m.set_shader_parameter("rust_deep", Vector3(0.030, 0.028, 0.032))
			m.set_shader_parameter("rust_pale", Vector3(0.150, 0.132, 0.110))
			m.set_shader_parameter("matte", 0.46)
		m.set_shader_parameter("cloth", 1.0 if owner.begins_with("hand_") else 0.0)
	matters[key] = m
	return m


## A weapon ready to be shown: {root, parts, pieces, marks, holds}. Pieces outside the asked state are hidden.
static func arm(name: String) -> Dictionary:
	var packed := scene(name)
	if packed == null:
		return {}
	var root: Node3D = packed.instantiate()
	var out := {"root": root, "name": name, "parts": {}, "rest": {}, "pieces": [], "marks": root.get_meta("marks"), "holds": root.get_meta("holds")}
	for n: Node3D in root.get_children():
		out.parts[String(n.name)] = n
		out.rest[String(n.name)] = n.position
		for piece: MeshInstance3D in n.get_children():
			out.pieces.append(piece)
	return out


## Shows the pieces of one state (0 de récup, 1 renforcée, 2 trophée).
static func dress(arm: Dictionary, tier: int) -> void:
	for piece: MeshInstance3D in arm.pieces:
		piece.visible = str(tier) in String(piece.get_meta("tiers"))
		if piece.visible and piece.material_override == null:
			piece.material_override = matter(arm.name, piece.get_meta("matter"))
	# Metal, wood and leather that every state shares look as tired as the state asks.
	for kind in ["skinA", "skinB"]:
		if matters.has(arm.name + "/" + kind):
			matters[arm.name + "/" + kind].set_shader_parameter("age", 1.0 if tier == 0 and ARMS.values().has(arm.name) else 0.0)
