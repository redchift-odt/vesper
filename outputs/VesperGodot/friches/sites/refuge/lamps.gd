extends RefCounted
## The few real lights of the village. The walls already know their lanterns (lamplight map); these only
## follow the hunter, so that hands, weapon, grass, water and beasts take the same light. At most twelve
## at a time with those of the three hearths, two or three with shadows.

const LAYER := 1 << 10            # the village is drawn on its own layer: these lights skip it
const HOLD := 0.30                # seconds between two choices

var pool: Array = []              # {light, lamp: index now, next: index wanted, power}
var lamps: Array = []             # {p: Vector3, e, inside}
var flicker := FastNoiseLite.new()
var clock := 0.0
var most := 9                     # lights in the pool
var wait := 0.0


func setup(host: Node3D, list: Array, quality: int, rest: Callable) -> void:
	lamps = list
	flicker.frequency = 1.6
	for i in (most if quality > 0 else mini(most, 5)):
		var light := OmniLight3D.new()
		light.light_color = Color(1.0, 0.66, 0.36)
		light.omni_range = 9.0
		light.omni_attenuation = 1.4
		light.light_energy = 0.0
		light.light_specular = 0.6
		light.light_cull_mask = 0xFFFFF & ~LAYER
		light.shadow_enabled = quality >= 2 and i < 2
		light.shadow_caster_mask = 0xFFFFF & ~LAYER    # nor does it cast shadows: only hunter, owls and beasts do
		light.shadow_bias = 0.06
		light.visible = false
		host.add_child(light)
		pool.append({"light": light, "lamp": -1, "next": -1, "power": 0.0})
		await rest.call()


func update(camera: Camera3D, delta: float, night: float, lit: float) -> void:
	clock += delta
	wait -= delta
	if wait <= 0.0:
		wait = HOLD
		choose(camera, lit)
	for i in pool.size():
		var slot: Dictionary = pool[i]
		var light: OmniLight3D = slot.light
		var goal := 0.0
		if slot.next == slot.lamp and slot.lamp >= 0:
			var l: Dictionary = lamps[slot.lamp]
			goal = l.e * (lerpf(1.3, 0.6, night) if l.inside else lit * lerpf(1.3, 0.75, night))
		slot.power = move_toward(slot.power, goal, delta * 3.0)
		if slot.power <= 0.001 and slot.next != slot.lamp:
			slot.lamp = slot.next
			if slot.lamp >= 0:
				light.global_position = lamps[slot.lamp].p
				light.omni_range = 6.5 if lamps[slot.lamp].inside else 9.0
		light.visible = slot.power > 0.002
		light.light_energy = slot.power * (1.0 + 0.10 * flicker.get_noise_1d(clock * 4.0 + i * 37.0))


## The nearest lanterns that matter, those in front of the eye first. A light only moves once it is out.
func choose(camera: Camera3D, lit: float) -> void:
	var eye := camera.global_position
	var ahead := -camera.global_basis.z
	var best: Array = []
	for i in lamps.size():
		var l: Dictionary = lamps[i]
		var way: Vector3 = l.p - eye
		var d := way.length()
		if d > 34.0 or (not l.inside and lit < 0.03) or (l.inside and d > 14.0):
			continue
		best.append([d * (1.0 if way.dot(ahead) > 0.0 else 1.6) - l.e * 1.5, i])
	best.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	var wanted := {}
	for k in mini(best.size(), pool.size()):
		wanted[best[k][1]] = true
	for slot in pool:
		if wanted.has(slot.lamp):
			slot.next = slot.lamp
			wanted.erase(slot.lamp)
		else:
			slot.next = -1
	var rest := wanted.keys()
	for slot in pool:
		if slot.next < 0 and not rest.is_empty():
			slot.next = rest.pop_front()
