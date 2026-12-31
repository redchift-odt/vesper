extends "res://friches/sites/wilds/kit.gd"
## Les Cabanes: the hunters' outpost of Le Berceau, floors and huts hung in the great trunks, a fire
## below, that likes pine cones. Drawn by outputs/Blender/friches/wilds_cabanes.py.

const BLAZE := 9.0                # seconds

var shower: GPUParticles3D
var glare: OmniLight3D
var blaze := -1.0
var hearth := Vector3.ZERO        # the fire itself; spots.fire is the seat beside it


func plan() -> void:
	super()
	if not sheet.get("fires", []).is_empty():
		hearth = here(sheet.fires[0].at)
		acts.append({"at": hearth + Vector3.UP * 0.55, "text": "Jeter une pomme de pin au feu", "do": feed, "reach": 2.9})


func build() -> void:
	await furnish()
	var o := frame.origin
	mist(o + Vector3(0, 1.6, 0), Vector3(40, 6, 40), 0.012, Color(0.95, 1.0, 0.88), RenderingServer.FOG_VOLUME_SHAPE_ELLIPSOID)
	await breath(600)
	motes(o + Vector3(0, 5.0, 0), Vector3(14, 5, 14), 130)
	await breath()
	if hearth == Vector3.ZERO:
		return
	# Sparks that climb to the huts.
	await breath(600)
	shower = particles(hearth + Vector3.UP * 0.5, 340, 6.5, 9.0)
	shower.emitting = false
	shower.preprocess = 0.0
	shower.visibility_aabb = AABB(Vector3(-9, -1, -9), Vector3(18, 26, 18))
	shower.visibility_range_end = 160.0
	var m: ParticleProcessMaterial = shower.process_material
	m.emission_sphere_radius = 0.22
	m.spread = 14.0
	m.initial_velocity_min = 2.2
	m.initial_velocity_max = 4.6
	m.gravity = Vector3(0.05, 0.62, 0.03)
	m.damping_min = 0.35
	m.damping_max = 0.75
	m.turbulence_enabled = true
	m.turbulence_noise_strength = 1.8
	m.turbulence_noise_scale = 2.6
	m.turbulence_influence_min = 0.015
	m.turbulence_influence_max = 0.045
	m.scale_min = 0.5
	m.scale_max = 1.3
	m.color_ramp = ramp([Color(1.0, 0.86, 0.45, 1.0), Color(1.0, 0.45, 0.10, 0.9), Color(0.55, 0.08, 0.0, 0.0)])
	shower.draw_pass_1 = sprite(0.042, 3.4, true)
	glare = lamp(hearth + Vector3.UP * 1.5, Color(1.0, 0.55, 0.22), 0.0, 17.0)
	lamps.pop_back()


func feed(game) -> void:
	if shower == null or blaze >= 0.0 and blaze < 2.5:
		return
	blaze = 0.0
	game.sfx("tool_tap", hearth, -2.0)
	var tree: SceneTree = world.get_tree()
	await tree.create_timer(0.45).timeout
	say("explosion", hearth, -20.0)
	say("wing_flap", hearth + Vector3(0, 2, 0), -6.0)
	await tree.create_timer(4.5).timeout
	if kept().has("feu"):
		if rng.randf() < 0.4:
			say("owl_murmur", hearth + Vector3(-7, 9, -6), 2.0)
	else:
		say("owl_murmur", hearth + Vector3(-7, 9, -6), 2.0)
		gift("feu", "Là-haut, un hibou a compté les étincelles", 30)


func update(camera: Camera3D, delta: float) -> void:
	super(camera, delta)
	if glare == null:
		return
	if blaze >= 0.0:
		blaze += delta
		if blaze > BLAZE:
			blaze = -1.0
	var force := smoothstep(0.35, 0.6, blaze) * (1.0 - smoothstep(1.5, BLAZE, blaze)) if blaze >= 0.0 else 0.0
	shower.emitting = blaze > 0.4 and blaze < 3.4
	glare.light_energy = 5.0 * force * (0.85 + 0.5 * flicker.get_noise_1d(age * 4.0))
