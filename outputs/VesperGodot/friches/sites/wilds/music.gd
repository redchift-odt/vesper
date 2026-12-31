extends RefCounted
## A music box (or a steam pipe): one note computed once on a worker thread, played at every pitch by a few voices.

const VOICES := 6
const RATE := 22050

var tone: AudioStreamWAV
var host: Node3D
var place := Vector3.ZERO
var voices: Array[AudioStreamPlayer3D] = []
var turn := 0


func _init(parent: Node3D, at: Vector3, kind := "comb") -> void:
	host = parent
	place = at
	WorkerThreadPool.add_task(flute if kind == "flute" else comb)


## Four partials that die at their own pace.
func comb() -> void:
	var data := PackedByteArray()
	data.resize(RATE * 2 * 14 / 10)
	for i in data.size() / 2:
		var t := float(i) / RATE
		var v := sin(TAU * 523.25 * t) * exp(-3.4 * t) * 0.55
		v += sin(TAU * 1046.9 * t) * exp(-5.0 * t) * 0.22
		v += sin(TAU * 3270.0 * t) * exp(-11.0 * t) * 0.13
		v += sin(TAU * 6400.0 * t) * exp(-40.0 * t) * 0.10
		data.encode_s16(i * 2, int(clampf(v * minf(1.0, t * 900.0), -1.0, 1.0) * 30000.0))
	press(data)


## Breath first, then a round tone that wavers a little.
func flute() -> void:
	var data := PackedByteArray()
	data.resize(RATE * 2)
	var air := RandomNumberGenerator.new()
	air.seed = 5
	var hiss := 0.0
	for i in data.size() / 2:
		var t := float(i) / RATE
		var open := minf(1.0, t * 22.0) * smoothstep(1.0, 0.45, t)
		var a := TAU * 392.0 * t + 0.09 * sin(TAU * 5.2 * t) * minf(1.0, t * 4.0)
		hiss = lerpf(hiss, air.randf_range(-1.0, 1.0), 0.42)
		var v := (sin(a) * 0.52 + sin(a * 2.0) * 0.15 + sin(a * 3.0) * 0.06) * open + hiss * (0.30 * exp(-16.0 * t) + 0.045 * open)
		data.encode_s16(i * 2, int(clampf(v, -1.0, 1.0) * 30000.0))
	press(data)


func press(data: PackedByteArray) -> void:
	var w := AudioStreamWAV.new()
	w.format = AudioStreamWAV.FORMAT_16_BITS
	w.mix_rate = RATE
	w.data = data
	set_deferred("tone", w)


## `k` semitones above C; `drag` below 1 when the clockwork tires.
func pluck(k: int, loud: float, drag := 1.0) -> void:
	if tone == null:
		return
	if voices.size() < VOICES:
		var p := AudioStreamPlayer3D.new()
		p.stream = tone
		p.unit_size = 7.0
		p.max_distance = 90.0
		if AudioServer.get_bus_index("FrichesWorld") >= 0:
			p.bus = "FrichesWorld"
		p.position = place
		host.add_child(p)
		voices.append(p)
	var v := voices[turn % voices.size()]
	turn += 1
	v.pitch_scale = pow(2.0, k / 12.0) * drag
	v.volume_db = loud
	v.play()
