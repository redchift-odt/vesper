extends RefCounted
## Sky, sun, moon, haze, weather and picture settings of Les Friches. world.gd owns one: world.light.
## Everything follows two values, the hour (0..24) and the weather; other modules may read
## `hour`, `night` (0 day .. 1 night), `golden`, `rain`, `wet`, `wind`.

const DAY_MINUTES := 36.0      # a whole day, in real minutes
const START := 16.4            # hour of the first morning at the village: long warm light
const RISE := 5.4
const FALL := 20.2
const NOON_HEIGHT := 58.0
const STEP := 0.4              # seconds between two moves of the sun

## cover: clouds hiding the sun; haze: thicker air; rain; wind.
const WEATHERS := {
	"clair": {"name": "Ciel clair", "cover": 0.0, "haze": 1.0, "rain": 0.0, "wind": 0.35, "odds": 5},
	"voile": {"name": "Ciel voilé", "cover": 0.42, "haze": 1.35, "rain": 0.0, "wind": 0.55, "odds": 3},
	"brume": {"name": "Brume", "cover": 0.14, "haze": 4.2, "rain": 0.0, "wind": 0.1, "odds": 2},
	"pluie": {"name": "Pluie", "cover": 0.88, "haze": 2.1, "rain": 0.6, "wind": 0.7, "odds": 2},
	"orage": {"name": "Orage", "cover": 1.0, "haze": 2.4, "rain": 1.0, "wind": 1.0, "odds": 1},
}

var hour := START
var running := true            # false: the clock stands still (title screen, checks)
var weather := "clair"
var cover := 0.0
var thick := 1.0
var rain := 0.0
var wind := 0.35
var wet := 0.0                 # the ground dries slowly after the rain
var night := 0.0
var golden := 0.0
var height := 30.0             # of the sun, degrees
var to_sun := Vector3.UP
var flash := 0.0               # lightning, 0..1
var next_change := 420.0
var next_flash := 9.0
var since_step := 0.0
var sky_mat: ShaderMaterial
var hm: FogMaterial
var falls                      # rain.gd: rain, splashes, fireflies
var shafts                     # shafts.gd: wells of light under the trees
var bolt: Callable             # set by the game: called with the delay of the thunder, in seconds

var world
var env: Environment
var sun: DirectionalLight3D
var haze: FogVolume


func setup(owner) -> void:
	world = owner
	env = owner.env
	sun = owner.sun
	sky_and_light()
	apply()


# ---------------------------------------------------------------- the clock

func set_hour(h: float) -> void:
	hour = fposmod(h, 24.0)
	apply()


## Change the weather; sudden: without the slow transition.
func set_weather(name: String, sudden := false) -> void:
	weather = name
	next_change = randf_range(240.0, 560.0)
	if sudden:
		var w: Dictionary = WEATHERS[name]
		cover = w.cover
		thick = w.haze
		rain = w.rain
		wind = w.wind
		wet = 1.0 if w.rain > 0.0 else 0.0
	apply()


func pick_weather() -> String:
	var bag := []
	for k in WEATHERS:
		# A storm is always announced by a covered sky.
		if k == "orage" and not weather in ["pluie", "voile"]:
			continue
		if k != weather:
			for i in WEATHERS[k].odds:
				bag.append(k)
	return bag[randi() % bag.size()]


func clock_text() -> String:
	return "%d h %02d" % [int(hour), int(fposmod(hour, 1.0) * 60.0)]


## Called every frame by the game (never while a menu pauses the world).
func update(camera: Camera3D, delta: float) -> void:
	if camera and haze:
		var c := camera.global_position
		var floor_y: float = maxf(world.terrain.height(c.x, c.z), world.terrain.WATER) if world.terrain else 0.0
		haze.position = Vector3(c.x, lerpf(haze.position.y, floor_y + 10.0, 1.0 - exp(-delta * 0.6)), c.z)
	if running:
		# Nights pass faster than days.
		hour = fposmod(hour + delta * 24.0 / (DAY_MINUTES * 60.0) * lerpf(0.85, 1.9, night), 24.0)
		next_change -= delta
		if next_change < 0.0:
			set_weather(pick_weather())
	var w: Dictionary = WEATHERS[weather]
	var k := delta / 26.0
	cover = move_toward(cover, w.cover, k)
	thick = move_toward(thick, w.haze, k * 3.0)
	# The clouds come first, then the rain.
	rain = move_toward(rain, w.rain if cover > 0.7 else 0.0, k * 1.4)
	wind = move_toward(wind, w.wind, k)
	wet = move_toward(wet, 1.0 if rain > 0.1 else 0.0, delta / (18.0 if rain > 0.1 else 90.0))
	flash = maxf(0.0, flash - delta * 4.5)
	if weather == "orage" and rain > 0.8:
		next_flash -= delta
		if next_flash < 0.0:
			next_flash = randf_range(5.0, 17.0)
			flash = randf_range(0.6, 1.0)
			if bolt.is_valid():
				bolt.call(randf_range(0.4, 3.5))
	if falls == null:
		falls = preload("res://friches/rain.gd").new()
		falls.setup(self)
	if shafts == null and world.flora:
		shafts = preload("res://friches/shafts.gd").new()
		shafts.setup(self)
	if camera:
		falls.update(camera)
		if shafts:
			shafts.update(camera)
	since_step += delta
	if since_step > STEP or flash > 0.0:
		since_step = 0.0
		apply()


static func smooth(a: float, b: float, v: float) -> float:
	return smoothstep(a, b, v)


## Light, sky and air for the present hour and weather.
func apply() -> void:
	if sky_mat == null:
		return
	# Path of the sun: up in the east, high in the south, down in the west (x east, z south).
	var along := (hour - RISE) / (FALL - RISE)
	var yaw := deg_to_rad(lerpf(98.0, -98.0, along))
	height = sin(PI * along) * NOON_HEIGHT if along > -0.15 and along < 1.15 else -NOON_HEIGHT * 0.45
	height = maxf(height, -26.0)
	var e := deg_to_rad(height)
	to_sun = Vector3(sin(yaw) * cos(e), sin(e), cos(yaw) * cos(e))
	night = 1.0 - smoothstep(-11.0, -2.0, height)
	golden = exp(-pow((height - 5.0) / 8.0, 2.0))
	var day := smoothstep(-2.0, 13.0, height)
	# The moon crosses the sky while the sun is away.
	var late := fposmod(hour - FALL, 24.0) / (24.0 - FALL + RISE)
	var moon_yaw := deg_to_rad(lerpf(80.0, -80.0, clampf(late, 0.0, 1.0)))
	var moon_e := deg_to_rad(16.0 + 30.0 * sin(PI * clampf(late, 0.0, 1.0)))
	var to_moon := Vector3(sin(moon_yaw) * cos(moon_e), sin(moon_e), cos(moon_yaw) * cos(moon_e))
	var by_moon := height < -5.0
	var from := to_moon if by_moon else Vector3(sin(yaw) * cos(maxf(e, 0.035)), sin(maxf(e, 0.035)), cos(yaw) * cos(maxf(e, 0.035)))
	sun.look_at_from_position(Vector3.ZERO, -from, Vector3.UP)
	var veil := 1.0 - cover
	if by_moon:
		sun.light_color = Color(0.62, 0.74, 1.0)
		sun.light_energy = 0.62 * smoothstep(-5.0, -10.0, height) * lerpf(0.25, 1.0, veil) + flash * 5.0
		sun.light_volumetric_fog_energy = 1.4
	else:
		sun.light_color = Color("ffebc8").lerp(Color("ffb063"), 1.0 - smoothstep(4.0, 24.0, height)).lerp(Color("ff7d45"), 1.0 - smoothstep(-1.0, 6.0, height))
		sun.light_energy = 3.7 * smoothstep(-1.6, 11.0, height) * lerpf(0.07, 1.0, veil * veil) + flash * 5.0
		sun.light_volumetric_fog_energy = lerpf(1.9, 2.4, golden) * lerpf(0.4, 1.0, veil)
	sun.light_indirect_energy = 1.25
	var mist := clampf((thick - 2.6) / 1.6, 0.0, 1.0)
	# Air: ivory by day, copper at both ends, slate blue at night, grey under the clouds.
	var air := Color(0.60, 0.74, 0.88).lerp(Color(0.95, 0.68, 0.50), golden * 0.75 * veil)
	air = air.lerp(Color(0.90, 0.90, 0.86), mist * 0.6)
	air = air.lerp(Color(0.62, 0.66, 0.68), cover * 0.7)
	env.fog_light_color = air.lerp(Color(0.32, 0.44, 0.66), night)
	env.fog_light_energy = lerpf(lerpf(0.16, 0.60, day), 0.055, night) * lerpf(1.0, 0.86, cover) * lerpf(1.0, 1.22, mist) + flash * 0.4
	# Thin enough for a tower to stand out at a kilometre, blue-grey planes behind one another.
	var base := 0.00085 if world.quality >= 1 else 0.0014
	env.fog_density = base * lerpf(1.0, 0.8, night) * lerpf(thick, 11.0, mist)
	env.fog_sun_scatter = (0.07 if world.quality >= 1 else 0.16) * lerpf(1.0, 2.2, golden) * veil * (1.0 - night)
	# Morning mist lies on the ground: thick at the knees, clear above the roofs.
	# The shafts need walls or branches to show: open country keeps a clearer air.
	var shut := 1.0
	var wood := 0.0              # under the trees the eye opens: more light in the shade
	if "atlas" in world and world.atlas and not world.atlas.region_data.is_empty():
		var at := haze.position
		wood = clampf(world.atlas.share("forest", at.x, at.z), 0.0, 1.0)
		shut = clampf(world.atlas.share("town", at.x, at.z) + wood + 0.7 * world.atlas.share("village", at.x, at.z), 0.0, 1.0)
	env.volumetric_fog_density = lerpf(0.00012, 0.0005, shut)
	hm.density = 0.0020 * lerpf(lerpf(0.16, lerpf(0.72, 2.2, wood), shut), 1.0, mist) * thick * lerpf(1.0, 1.35, mist) * lerpf(1.0, 1.25, golden)
	hm.height_falloff = lerpf(0.09, 0.14, mist)
	hm.emission = air * 0.0035 * mist * day * (1.0 - night)
	sun.light_volumetric_fog_energy *= lerpf(1.0, 0.38, mist)
	env.volumetric_fog_ambient_inject = lerpf(0.05, 0.5, mist)
	hm.albedo = Color(1.0, 0.985, 0.96).lerp(Color(0.8, 0.88, 1.0), night)
	# Under the leaves the shade is green and gold, not the blue of the sky; the eye opens a little.
	env.ambient_light_color = Color(0.72, 0.80, 0.50)
	env.ambient_light_sky_contribution = lerpf(1.0, 0.45, wood * day * veil)
	env.ambient_light_energy = lerpf(lerpf(1.2, 1.25, wood), 3.0, night)
	env.sdfgi_energy = lerpf(lerpf(1.6, 2.2, wood), 3.4, night)
	env.tonemap_exposure = lerpf(lerpf(1.32, 1.0, day), 2.5, night) * lerpf(1.0, 1.42, cover) * lerpf(1.0, 1.22, wood * day)
	env.glow_intensity = lerpf(0.5, 0.75, maxf(night, golden * 0.4))
	env.adjustment_saturation = lerpf(1.16, 0.98, cover * 0.6 + night * 0.4)
	sky_mat.set_shader_parameter("to_sun", to_sun)
	sky_mat.set_shader_parameter("to_moon", to_moon)
	sky_mat.set_shader_parameter("sun_tint", Color("fff0d8").lerp(Color("ff9a50"), 1.0 - smoothstep(2.0, 22.0, height)))
	sky_mat.set_shader_parameter("stretch", log(37.8 / 90.0) / log(clampf(height, 14.0, 62.0) / 90.0))
	sky_mat.set_shader_parameter("day", day)
	sky_mat.set_shader_parameter("golden", golden * veil)
	sky_mat.set_shader_parameter("night", night)
	sky_mat.set_shader_parameter("cover", cover)
	sky_mat.set_shader_parameter("veiled", smoothstep(0.02, 0.40, cover))
	sky_mat.set_shader_parameter("flash", flash)
	RenderingServer.global_shader_parameter_set("wet", wet)
	RenderingServer.global_shader_parameter_set("rain", rain)
	RenderingServer.global_shader_parameter_set("night", night)
	RenderingServer.global_shader_parameter_set("wind", wind)


# ---------------------------------------------------------------- set up

## Veiled late morning: ivory haze, soft warm sun with visible shafts, bright readable shadows.
func sky_and_light() -> void:
	sky_mat = world.shader("sky")
	sky_mat.set_shader_parameter("panorama", world.texture("res://friches/tex/sky/kloofendal_38d.jpg"))
	sky_mat.set_shader_parameter("summer", world.texture("res://friches/tex/sky/kloofendal_48d.jpg"))
	world.materials.sky = sky_mat
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	env.sky.sky_material = sky_mat
	env.sky.radiance_size = Sky.RADIANCE_SIZE_256
	env.sky.process_mode = Sky.PROCESS_MODE_REALTIME      # the hour never stops
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_sky_contribution = 1.0
	env.ambient_light_energy = 1.0
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.12
	env.tonemap_agx_contrast = 1.42          # the default is milky under so much haze
	env.glow_enabled = true
	env.glow_intensity = 0.5
	env.glow_strength = 0.95
	env.glow_bloom = 0.015
	env.glow_hdr_threshold = 1.1
	env.glow_hdr_scale = 1.6
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SCREEN
	for i in 7:
		env.set_glow_level(i, [0.0, 0.3, 0.6, 0.8, 0.8, 0.5, 0.25][i])
	env.adjustment_enabled = true
	env.adjustment_contrast = 1.0
	env.adjustment_saturation = 1.0
	env.adjustment_color_correction = preload("res://friches/grade.gd").build()
	# Aerial perspective: towers and hills dissolve into the haze of the horizon.
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_EXPONENTIAL
	env.fog_light_color = Color(0.80, 0.84, 0.83)
	env.fog_light_energy = 1.0
	env.fog_sun_scatter = 0.12
	env.fog_aerial_perspective = 0.72
	env.fog_sky_affect = 0.0
	env.ssao_radius = 1.4
	env.ssao_intensity = 1.2
	env.ssao_power = 1.4
	env.ssao_detail = 0.6
	env.ssao_light_affect = 0.0
	env.volumetric_fog_density = 0.0
	env.volumetric_fog_albedo = Color(0.97, 0.985, 1.0)
	env.volumetric_fog_emission = Color(0, 0, 0)
	env.volumetric_fog_anisotropy = 0.42
	env.volumetric_fog_length = 120.0
	env.volumetric_fog_detail_spread = 2.2
	env.volumetric_fog_gi_inject = 0.0
	env.volumetric_fog_ambient_inject = 0.05
	env.volumetric_fog_sky_affect = 0.0
	env.volumetric_fog_temporal_reprojection_enabled = true
	env.volumetric_fog_temporal_reprojection_amount = 0.94
	env.sdfgi_use_occlusion = true
	env.sdfgi_cascades = 4
	env.sdfgi_min_cell_size = 0.4
	env.sdfgi_y_scale = Environment.SDFGI_Y_SCALE_75_PERCENT
	env.sdfgi_energy = 2.0
	env.sdfgi_bounce_feedback = 0.6
	env.sdfgi_read_sky_light = true
	env.ssil_radius = 5.0
	env.ssil_intensity = 0.9
	env.ssil_normal_rejection = 1.0
	var world_env := WorldEnvironment.new()
	world_env.environment = env
	world.add_child(world_env)
	sun.name = "Sun"
	sun.light_color = Color("fff0d8")
	sun.light_energy = 3.3
	sun.shadow_enabled = true
	sun.directional_shadow_split_1 = 0.055
	sun.directional_shadow_split_2 = 0.16
	sun.directional_shadow_split_3 = 0.42
	sun.directional_shadow_blend_splits = true
	sun.directional_shadow_fade_start = 0.85
	sun.shadow_bias = 0.035
	sun.shadow_normal_bias = 1.1
	sun.shadow_blur = 1.1
	sun.light_indirect_energy = 1.25
	sun.light_volumetric_fog_energy = 1.9
	world.add_child(sun)
	# Morning haze lying in the streets: this is what draws the shafts of light.
	haze = FogVolume.new()
	haze.name = "Haze"
	haze.size = Vector3(340, 44, 340)
	haze.position = Vector3(0, 10, 0)
	hm = FogMaterial.new()
	hm.density = 0.0020
	hm.albedo = Color(1.0, 0.985, 0.96)
	hm.height_falloff = 0.09
	hm.edge_fade = 0.25
	haze.material = hm
	world.add_child(haze)
	apply_quality(world.quality)


func apply_quality(level: int) -> void:
	level = clampi(level, 0, 2)
	world.quality = level
	env.volumetric_fog_enabled = level >= 1
	env.sdfgi_enabled = level >= 2
	env.ssil_enabled = level >= 2
	env.ssao_enabled = level >= 1
	env.glow_enabled = true
	# Without volumetric haze the depth fog does all the aerial perspective.
	# Without SDFGI, the sky alone lights the shade.
	env.ambient_light_energy = 1.5
	apply()
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS if level >= 1 else DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.directional_shadow_max_distance = [90.0, 140.0, 190.0][level]
	sun.light_angular_distance = 0.5 if level >= 2 else 0.0
	RenderingServer.directional_shadow_atlas_set_size([2048, 4096, 8192][level], true)
	RenderingServer.directional_soft_shadow_filter_set_quality([RenderingServer.SHADOW_QUALITY_SOFT_LOW,
		RenderingServer.SHADOW_QUALITY_SOFT_MEDIUM, RenderingServer.SHADOW_QUALITY_SOFT_ULTRA][level])
	RenderingServer.environment_set_volumetric_fog_volume_size([48, 80, 128][level], [48, 64, 96][level])
	if world.materials.has("water"):
		world.materials.water.set_shader_parameter("steps", [0, 16, 32][level])
	var vp: Viewport = world.get_viewport()
	if vp == null:
		return
	vp.use_debanding = true
	vp.msaa_3d = Viewport.MSAA_4X if level >= 2 else (Viewport.MSAA_2X if level == 1 else Viewport.MSAA_DISABLED)
	vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED if level >= 1 else Viewport.SCREEN_SPACE_AA_FXAA
