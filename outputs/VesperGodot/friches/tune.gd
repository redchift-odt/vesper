extends Node
## Finds the settings of this machine at the first launch, so that nobody has to look for them: a first guess
## before the valley is built, then a short measure of the real picture, without the pace of the screen.
## Done once (progress.tuned); afterwards the player's own choice rules (F7, or the pause menu).

const NAMES := ["Rapide", "Équilibrée", "Haute"]
const SHARP := [0.5, 0.6, 0.7, 0.85, 1.0]        # share of the screen's resolution the valley is drawn at
const FITS := [24.0, 22.0, 20.0]                 # longest frame, ms: the view of the title is one of the heaviest of the valley

var game
var busy := false


## Light bounces ask for a real graphics card and, with some drivers, for more than eight gigabytes of memory.
static func guess() -> int:
	var card := RenderingServer.get_video_adapter_type()
	if card != RenderingDevice.DEVICE_TYPE_DISCRETE_GPU:
		return 0
	return 2 if OS.get_memory_info().physical > 20.0e9 else 1


static func sharpen(view: Viewport, share: float) -> void:
	view.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR if share >= 1.0 else Viewport.SCALING_3D_MODE_FSR
	view.scaling_3d_scale = share


func measure() -> void:
	var progress = game.progress
	busy = true
	Engine.max_fps = 0
	var screen := DisplayServer.window_get_vsync_mode()
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	await pause(2.5)                             # the shaders settle first
	while true:
		var level: int = progress.quality
		var ms := await pace()
		print("réglage : %s, netteté %d %% : %.1f ms" % [NAMES[progress.quality], roundi(progress.sharp * 100), ms])
		if ms <= FITS[level] or progress.quality != level:      # fast enough, or the player decided
			break
		if progress.quality > 0:
			progress.quality -= 1
			game.world.apply_quality(progress.quality)
		elif progress.sharp > SHARP[0]:
			progress.sharp = SHARP[SHARP.find(progress.sharp) - 1]
			sharpen(get_viewport(), progress.sharp)
		else:
			break
		await pause(1.5)
	DisplayServer.window_set_vsync_mode(screen)
	busy = false
	progress.tuned = true
	progress.save()
	while game.menu != "" or not game.input_enabled:
		await get_tree().process_frame
	await pause(9.0)
	game.notify("Qualité réglée pour cet ordinateur : %s. F7 pour changer." % NAMES[progress.quality], "info")


## The usual frame, in milliseconds: the middle one, so that a hitch does not count.
func pace() -> float:
	var frames := []
	var last := Time.get_ticks_usec()
	var end := last + 1500000
	while last < end or frames.size() < 8:
		await get_tree().process_frame
		var now := Time.get_ticks_usec()
		frames.append((now - last) / 1000.0)
		last = now
	frames.sort()
	return frames[frames.size() / 2]


func pause(seconds: float) -> void:
	await get_tree().create_timer(seconds, true, false, true).timeout


## In the background the game leaves the machine to the others.
func _notification(what: int) -> void:
	if busy:
		return
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		Engine.max_fps = 20
	elif what == NOTIFICATION_APPLICATION_FOCUS_IN:
		Engine.max_fps = 0
