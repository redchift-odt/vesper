extends RefCounted
## Materials of each species, applied to a freshly built beast_model.gd.

const Model := preload("res://friches/beast_model.gd")

const TOOTH := {"tile": Vector2(1, 1), "rough_part": 0.25, "root_color": Color(0.36, 0.26, 0.15), "tip_color": Color(0.70, 0.62, 0.45), "rings": 6.0}


static func detail(name: String) -> Texture2D:
	return Model.texture(Model.TEX + "d_%s_n.jpg" % name, true)


static func dress(m: Model, quality: int) -> void:
	match m.key:
		"broussard": broussard(m, quality)
		"verrelame": verrelame(m, quality)
		"couronne": couronne(m, quality)
		"vouivre": vouivre(m, quality)
		"mange_pierre": mange_pierre(m, quality)
		"porte_epave": porte_epave(m, quality)
		"braisard": braisard(m, quality)
		"sauteur": sauteur(m, quality)
		"glaneur": glaneur(m, quality)
		"pinceur": pinceur(m, quality)
		"gresillon": gresillon(m, quality)


static func eyes(m: Model, inner: Color, outer: Color, pupil: Vector2, lid: Color, more := {}) -> void:
	m.set_eyes("iris_in", inner)
	m.set_eyes("iris_out", outer)
	m.set_eyes("pupil", pupil)
	m.set_eyes("lid_color", lid)
	for k in more:
		m.set_eyes(k, more[k])


static func teeth(m: Model, names := ["teeth_up", "teeth_low"]) -> void:
	for t in names:
		m.dress(t, m.horn_material("horn", TOOTH), false)


static func broussard(m: Model, q: int) -> void:
	m.dress_skin("body", {"detail_map": detail("hide"), "detail_scale": 15.0, "detail_depth": 0.45, "tint": Color(0.93, 0.90, 0.87)},
		{"length_m": 0.055, "density": 15.0, "tip": Color(0.42, 0.44, 0.18), "droop": 0.5}, q)
	var ivory := {"tile": Vector2(2, 5), "rough_part": 0.30, "root_color": Color(0.42, 0.32, 0.20), "tip_color": Color(0.80, 0.73, 0.58)}
	m.dress("tusks", m.horn_material("horn", ivory))
	m.dress("tusks_up", m.horn_material("horn", ivory))
	teeth(m)
	m.dress("hair", m.hair_material({"fur_root": Color(0.085, 0.06, 0.045), "fur_tip": Color(0.36, 0.27, 0.17)}))
	m.dress("heart", Model.material("beast_core"))
	eyes(m, Color(0.72, 0.42, 0.12), Color(0.26, 0.12, 0.04), Vector2(0.62, 0.26), Color(0.085, 0.062, 0.048))


static func verrelame(m: Model, _q: int) -> void:
	m.dress_skin("body", {"detail_map": detail("horn"), "detail_scale": 11.0, "detail_depth": 0.55, "sheen": 0.55, "spec": 0.30, "rough_scale": 1.55, "cavity": 0.9, "tint": Color(0.56, 0.60, 0.63), "glow_color": Color(0.35, 0.85, 0.75)})
	for k in ["crest", "crystals", "tail_spikes", "tail_blade"]:
		m.dress(k, Model.material("beast_glass"))
	for t in ["teeth_up", "teeth_low", "claws"]:
		m.dress(t, m.horn_material("horn", {"tile": Vector2(1, 1), "rough_part": 0.10, "gloss": 0.12, "root_color": Color(0.16, 0.20, 0.18), "tip_color": Color(0.62, 0.72, 0.66), "rings": 5.0}), false)
	eyes(m, Color(0.90, 0.72, 0.20), Color(0.34, 0.30, 0.06), Vector2(0.14, 0.62), Color(0.030, 0.032, 0.034), {"glow": 0.22, "rage_color": Color(0.35, 1.0, 0.85)})


static func couronne(m: Model, q: int) -> void:
	m.dress_skin("body", {"detail_map": detail("bark"), "detail_scale": 13.0, "detail_depth": 0.50, "cavity": 0.65, "tint": Color(0.86, 0.84, 0.82), "glow": 0.45, "glow_color": Color(1.0, 0.52, 0.14)},
		{"length_m": 0.050, "density": 16.0, "tip": Color(0.40, 0.43, 0.17), "droop": 0.5}, q)
	for s in ["l", "r"]:
		m.dress("antler_" + s, m.horn_material("bark", {"tile": Vector2(1.0, 1.6), "rough_part": 9.0, "base_tint": Color(0.86, 0.80, 0.72), "core_color": Color(0.70, 0.52, 0.30), "tip_color": Color(0.36, 0.30, 0.22), "metres": 1.0}))
		m.dress("bloom_" + s, Model.material("beast_plant", {"atlas": Model.texture(Model.TEX + "p_sprig.webp"), "saturation": 0.95, "sway": 0.02, "tint": Color(0.84, 0.81, 0.83)}))
	teeth(m, ["teeth_up"])
	m.dress("heart", Model.material("beast_core"))
	m.dress("hair", m.hair_material({"fur_root": Color(0.10, 0.075, 0.055), "fur_tip": Color(0.30, 0.24, 0.17), "moss_root": Color(0.17, 0.17, 0.12), "moss_tip": Color(0.52, 0.54, 0.43), "sway": 0.05}))
	eyes(m, Color(0.85, 0.50, 0.12), Color(0.20, 0.09, 0.03), Vector2(0.60, 0.24), Color(0.040, 0.032, 0.027), {"glow": 0.35, "rage_color": Color(1.0, 0.42, 0.08)})


static func vouivre(m: Model, _q: int) -> void:
	m.dress_skin("body", {"detail_map": detail("hide"), "detail_scale": 17.0, "detail_depth": 0.30, "sheen": 0.95, "sheen_shift": 0.35, "spec": 0.55, "cavity": 0.8, "tint": Color(0.74, 0.80, 0.84), "glow_color": Color(0.42, 0.72, 1.0), "glow": 0.25})
	for s in ["l", "r"]:
		m.dress("wing_" + s, Model.material("beast_wing"))
		m.dress("batten_" + s, m.horn_material("hide", {"tile": Vector2(1, 2), "rough_part": 9.0, "base_tint": Color(0.50, 0.58, 0.60), "gloss": 0.45}))
	for k in ["vane", "frill"]:
		m.dress(k, Model.material("beast_wing", {"scale": Vector2(2.0, 2.0), "root_color": Color(0.14, 0.18, 0.19), "edge_color": Color(0.36, 0.40, 0.36)}))
	for k in ["horns", "claws"]:
		m.dress(k, m.horn_material("horn", {"tile": Vector2(1, 3), "rough_part": 0.35, "root_color": Color(0.15, 0.14, 0.13), "tip_color": Color(0.50, 0.47, 0.40)}))
	for k in ["barbs_up", "barbs_low"]:
		m.dress(k, m.horn_material("hide", {"tile": Vector2(1, 3), "rough_part": 0.5, "base_tint": Color(0.42, 0.46, 0.46), "root_color": Color(0.14, 0.15, 0.15), "tip_color": Color(0.42, 0.34, 0.24)}), false)
	teeth(m)
	m.dress("gem", Model.material("beast_core", {"deep": Color(0.04, 0.13, 0.32), "light": Color(0.45, 0.78, 1.0), "glow": 0.8, "rate": 0.8}))
	eyes(m, Color(0.92, 0.78, 0.35), Color(0.32, 0.25, 0.08), Vector2(0.13, 0.66), Color(0.040, 0.048, 0.054), {"glow": 0.25, "rage_color": Color(0.45, 0.75, 1.0)})


static func mange_pierre(m: Model, q: int) -> void:
	m.dress_skin("body", {"detail_map": detail("rock"), "detail_scale": 13.0, "detail_depth": 0.55, "glow": 0.30, "glow_color": Color(0.95, 0.52, 0.12), "resin": Color(0.66, 0.74, 0.70), "cavity": 1.0, "spec": 0.45, "tint": Color(0.66, 0.635, 0.61)})
	var shell: ShaderMaterial = null
	for s in ["shell_a", "shell_b", "shell_c"]:
		shell = m.dress_skin(s, {"detail_map": detail("rock"), "detail_scale": 12.0, "detail_depth": 0.55, "cavity": 0.8, "tint": Color(0.90, 0.88, 0.84), "glow": 0.35, "glow_color": Color(1.0, 0.50, 0.12)},
			{"length_m": 0.045, "density": 13.0, "tip": Color(0.42, 0.44, 0.18), "droop": 0.4}, mini(q, 1), "mange_pierre_shell")
	var horn := {"tile": Vector2(2, 3), "rough_part": 0.42, "root_color": Color(0.20, 0.15, 0.11), "tip_color": Color(0.62, 0.53, 0.40), "gloss": 0.38}
	for k in ["claws", "mandible_l", "mandible_r"]:
		m.dress(k, m.horn_material("rock" if k == "claws" else "horn", horn))
	teeth(m)
	eyes(m, Color(0.95, 0.52, 0.12), Color(0.38, 0.14, 0.03), Vector2(0.30, 0.30), Color(0.075, 0.062, 0.052), {"glow": 0.35})


static func porte_epave(m: Model, _q: int) -> void:
	m.dress_skin("body", {"detail_map": detail("hide"), "detail_scale": 17.0, "detail_depth": 0.22, "cavity": 0.85, "spec": 0.50, "metal": 0.55, "rough_scale": 0.95, "tint": Color(0.78, 0.755, 0.76), "glow_color": Color(1.0, 0.45, 0.16)})
	for s in ["shell_a", "shell_b", "shell_c"]:
		m.dress_skin(s, {"detail_map": detail("rock"), "detail_scale": 15.0, "detail_depth": 0.22, "cavity": 0.7, "spec": 0.42}, {}, 0, "porte_epave_shell")
	m.dress("panes", Model.material("beast_window"), false)
	m.dress("pearl", Model.material("beast_pearl"))
	m.dress("whiskers", m.horn_material("hide", {"tile": Vector2(1, 9), "rough_part": 0.5, "base_tint": Color(0.62, 0.34, 0.22), "root_color": Color(0.34, 0.12, 0.07), "tip_color": Color(0.70, 0.44, 0.27), "rings": 60.0, "gloss": 0.4}))
	m.dress("hair", m.hair_material({"fur_root": Color(0.16, 0.075, 0.04), "fur_tip": Color(0.62, 0.44, 0.25), "sway": 0.01}), false)
	eyes(m, Color(0.40, 0.72, 0.66), Color(0.035, 0.09, 0.09), Vector2(0.72, 0.20), Color(0.34, 0.13, 0.07), {"glow": 0.12, "white": Color(0.018, 0.022, 0.024), "iris_size": 0.80, "rage_color": Color(1.0, 0.36, 0.10)})
	lamp(m, "house", Vector3(-0.5, 1.7, -0.9), Color(1.0, 0.64, 0.30), 5.5)      # the pearl shines through the windows


## A light carried by a bone; beast.gd sets its strength.
static func lamp(m: Model, bone: String, at: Vector3, c: Color, reach: float) -> void:
	m.lamp = OmniLight3D.new()
	m.lamp.light_color = c
	m.lamp.omni_range = reach
	m.lamp.omni_attenuation = 1.3
	m.lamp.light_energy = 0.0
	m.lamp.visible = false
	var hold := BoneAttachment3D.new()
	hold.bone_name = bone
	m.skel.add_child(hold)
	hold.add_child(m.lamp)
	m.lamp.position = at


static func braisard(m: Model, _q: int) -> void:
	var fire := Color(1.0, 0.24, 0.035)
	m.dress_skin("body", {"detail_map": detail("rock"), "detail_scale": 15.0, "detail_depth": 0.38, "cavity": 0.8, "spec": 0.42, "sheen": 0.35, "sheen_shift": 0.55, "glow": 1.9, "kindle": 1.7, "glow_color": fire, "tint": Color(0.86, 0.84, 0.86)})
	for s in ["shell_a", "shell_b", "shell_c"]:
		m.dress_skin(s, {"detail_map": detail("rock"), "detail_scale": 12.0, "detail_depth": 0.36, "cavity": 0.8, "spec": 0.45, "sheen": 0.45, "sheen_shift": 0.55, "glow": 1.6, "kindle": 1.7, "glow_color": fire, "tint": Color(0.88, 0.86, 0.89)}, {}, 0, "braisard_shell")
	var glass := {"deep": Color(0.045, 0.105, 0.125), "clear": Color(0.30, 0.52, 0.55), "glow_color": Color(1.0, 0.42, 0.12), "clarity": 0.50, "bend": 0.06, "ember_level": 0.9}
	for k in ["crest", "thorns_a", "thorns_b", "thorns_c", "tail_spikes", "tail_blade"]:
		m.dress(k, Model.material("beast_glass", glass))
	for k in ["claws", "teeth_up", "teeth_low"]:
		m.dress(k, m.horn_material("horn", {"tile": Vector2(1, 1), "rough_part": 0.15, "gloss": 0.14, "root_color": Color(0.045, 0.042, 0.045), "tip_color": Color(0.20, 0.21, 0.23), "rings": 5.0}), k == "claws")
	m.dress("gills", Model.material("beast_gill"))
	eyes(m, Color(1.0, 0.46, 0.08), Color(0.42, 0.09, 0.015), Vector2(0.62, 0.22), Color(0.030, 0.026, 0.026), {"glow": 0.55, "rage_color": Color(1.0, 0.55, 0.14)})
	lamp(m, "chest", Vector3(0, -0.55, -0.6), Color(1.0, 0.34, 0.08), 6.0)          # the ground glows under its belly


static func sauteur(m: Model, q: int) -> void:
	m.dress_skin("body", {"detail_map": detail("hide"), "detail_scale": 5.0, "detail_depth": 0.30, "spec": 0.45},
		{"length_m": 0.018, "density": 7.0, "tip": Color(0.42, 0.46, 0.17), "droop": 0.4}, mini(q, 1))
	m.dress("hair", m.hair_material({"moss_root": Color(0.09, 0.12, 0.05), "moss_tip": Color(0.38, 0.43, 0.18), "sway": 0.01}), false)
	eyes(m, Color(0.95, 0.62, 0.12), Color(0.38, 0.18, 0.03), Vector2(0.55, 0.20), Color(0.08, 0.085, 0.05), {"glow": 0.15})


static func glaneur(m: Model, q: int) -> void:
	m.dress_skin("body", {"detail_map": detail("bark"), "detail_scale": 5.0, "detail_depth": 0.40},
		{"length_m": 0.014, "density": 7.0, "tip": Color(0.40, 0.43, 0.17)}, mini(q, 1))
	m.dress("hair", m.hair_material({"fur_root": Color(0.11, 0.085, 0.06), "fur_tip": Color(0.42, 0.34, 0.24), "sway": 0.012}))
	eyes(m, Color(0.90, 0.60, 0.16), Color(0.30, 0.14, 0.04), Vector2(0.30, 0.30), Color(0.10, 0.082, 0.06), {"glow": 0.15})


static func pinceur(m: Model, _q: int) -> void:
	m.dress_skin("body", {"detail_map": detail("hide"), "detail_scale": 4.0, "detail_depth": 0.25, "cavity": 0.8, "spec": 0.50, "sheen": 0.15})
	eyes(m, Color(0.24, 0.26, 0.13), Color(0.035, 0.045, 0.025), Vector2(0.75, 0.16), Color(0.10, 0.09, 0.05), {"glow": 0.10, "white": Color(0.03, 0.03, 0.025), "iris_size": 0.75, "rage_color": Color(1.0, 0.5, 0.2)})


static func gresillon(m: Model, _q: int) -> void:
	m.dress_skin("body", {"detail_map": detail("hide"), "detail_scale": 5.0, "detail_depth": 0.30, "cavity": 0.8, "spec": 0.48, "metal": 0.30, "sheen": 0.20})
	m.dress("crest", m.horn_material("horn", {"tile": Vector2(1, 1), "rough_part": 0.06, "gloss": 0.26, "root_color": Color(0.050, 0.046, 0.046), "tip_color": Color(0.17, 0.175, 0.19), "rings": 3.0, "glow_color": Color(0.55, 0.72, 1.0)}))
	m.dress("claws", m.horn_material("horn", {"tile": Vector2(1, 1), "rough_part": 0.12, "gloss": 0.22, "root_color": Color(0.05, 0.045, 0.045), "tip_color": Color(0.16, 0.15, 0.15), "rings": 4.0}), false)
	eyes(m, Color(1.0, 0.66, 0.14), Color(0.48, 0.16, 0.02), Vector2(0.16, 0.60), Color(0.050, 0.044, 0.045), {"glow": 0.22, "rage_color": Color(0.6, 0.8, 1.0)})
