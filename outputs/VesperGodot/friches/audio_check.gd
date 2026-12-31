extends SceneTree
## Headless check of the sound of Les Friches (nothing reaches the loudspeakers):
## every contract name exists and loads, every voice starts, moods and places change what is heard,
## backgrounds of ten points of the map at four hours and under the rain, roof, mist, bells, silences
## between two pieces of music, seamless loops inside the engine, cost of a frame, missing parts.
## godot --headless --path . -s res://friches/audio_check.gd [-- names town map music bells cost menus loops]

const Audio := preload("res://friches/audio.gd")
const SECTION := "## Son"
const SCRIPTS := ["friches.gd", "player.gd", "player_shots.gd", "weapons.gd", "abilities.gd", "classes.gd", "beast.gd", "beast_ai.gd", "beast_attacks.gd", "beast_fx.gd", "life.gd", "hud.gd", "journey.gd", "vespers.gd", "wilds.gd",
	"plus/peche.gd", "plus/pistes.gd", "plus/hameaux.gd", "plus/photo.gd", "plus/carnet.gd", "plus/rencontres.gd", "plus/vent.gd",
	"plus/chouette.gd", "plus/colosse.gd", "plus/colporteur.gd", "beast_duel.gd", "fauna.gd", "species.gd"]
## Names of the great map that the contract table may not list yet.
const NEW_NAMES := ["talk", "thunder", "evening_chime", "grande_cloche", "cloche_loin", "bell_hum", "fauna_deer", "fauna_heron", "fauna_sheep", "fauna_gull", "fauna_fox", "fauna_boar", "fauna_flock",
	"cast_whip", "float_plop", "reel_tick", "reel_drag", "line_sing", "fish_flap", "bow_creak", "charm",
	"critter_crab", "critter_spark", "duel_clash", "chapter", "marrons"]
const NEW_BEASTS := ["porte_epave", "braisard"]
const PLACED := ["evening_chime"]             # rung from somewhere even without a position
## Ten points of the map: [place, offset, region that must be heard, its background].
const POINTS := {
	"Grand-Place": [Vector2(0, 40), "town", "amb_ruin"], "Refuge": [Vector2(36, 408), "village", "amb_life"], "Arbre mère": [Vector2(-668, -118), "forest", "amb_forest"],
	"Autoroute": [Vector2(-500, 60), "forest", "amb_forest"], "Orangerie": [Vector2(-560, 520), "marsh", "amb_marsh"], "Grève": [Vector2(668, 652), "coast", "amb_surf_near"],
	"Lande": [Vector2(-300, -620), "highland", "amb_moor"], "Barrage": [Vector2(-40, -730), "highland", "amb_moor"], "Fonderies": [Vector2(620, -370), "rust", "amb_rust"],
	"Prairie": [Vector2(-330, 290), "meadow", "amb_insects"],
}


class FakeLight:
	extends RefCounted
	var hour := 14.0
	var night := 0.0
	var golden := 0.0
	var rain := 0.0
	var wind := 0.35
	var wet := 0.0
	var cover := 0.0
	var thick := 1.0
	var weather := "clair"

	func at(h: float, r := 0.0) -> void:
		hour = h
		night = 1.0 if h > 21.0 or h < 4.5 else (smoothstep(19.6, 21.0, h) if h > 12.0 else 1.0 - smoothstep(4.5, 6.2, h))
		rain = r
		cover = 1.0 if r > 0.0 else 0.0
		wind = lerpf(0.35, 0.9, r)
		wet = 1.0 if r > 0.0 else 0.0


class FakeSite:
	extends RefCounted
	var built := true
	var spots := {}
	var people: Array = []
	var wheel: Node3D
	var rotor: Node3D


class FakeSites:
	extends RefCounted
	var known := {}

	func find(key: String):
		return known.get(key)


## The old town alone: no atlas, no light, no places.
class FakeTown:
	extends RefCounted
	var terrain
	var ZONES := [
		{"key": "camp", "center": Vector2(0, 128), "radius": 16.0}, {"key": "plaza", "center": Vector2(0, 40), "radius": 26.0},
		{"key": "lake", "center": Vector2(96, -6), "radius": 34.0}, {"key": "viaduct", "center": Vector2(0, -84), "radius": 24.0},
		{"key": "court", "center": Vector2(-80, -40), "radius": 17.0},
	]
	var camp_points := {"fire": Vector3(0, 6, 126)}


class FakeWorld:
	extends FakeTown
	var atlas
	var light := FakeLight.new()
	var sites := FakeSites.new()


class FakeBells:
	extends RefCounted
	var playing := false


class FakeProgress:
	extends RefCounted
	var vespers := false


class FakeBeast:
	extends Node3D
	var species := {"id": 3, "key": "vouivre", "small": false}
	var enraged := false
	var state := "combat"


class FakePlayer:
	extends Node3D
	var velocity := Vector3.ZERO
	var gliding := false
	var swimming := false
	var class_index := 2


class FakeGame:
	extends Node3D
	var world
	var player
	var menu := ""
	var bells
	var progress := FakeProgress.new()
	var beasts: Array = []


var game: FakeGame
var town: FakeTown
var country: FakeWorld
var audio
var cam := Camera3D.new()
var failures: PackedStringArray = []
var checks := 0


func _initialize() -> void:
	run.call_deferred()


func check(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		failures.append(what)
		print("  FAIL ", what)


## Advances the audio by some seconds of game time without waiting for them.
func pass_time(at: Vector3, seconds: float) -> void:
	cam.global_position = at
	for i in int(seconds * 20.0):
		audio.update(at, 0.05)


func eye(x: float, z: float, up := 1.7) -> Vector3:
	return Vector3(x, game.world.terrain.height(x, z) + up, z)


func run() -> void:
	var t0 := Time.get_ticks_msec()
	var terrain = load("res://friches/terrain.gd").new()
	var atlas = load("res://friches/atlas.gd").new()
	atlas.open()
	terrain.atlas = atlas
	terrain.generate()
	game = FakeGame.new()
	town = FakeTown.new()
	town.terrain = terrain
	country = FakeWorld.new()
	country.terrain = terrain
	country.atlas = atlas
	game.world = town
	root.add_child(game)
	game.add_child(cam)
	cam.current = true
	game.player = FakePlayer.new()
	game.add_child(game.player)
	audio = Audio.new()
	var t1 := Time.get_ticks_msec()
	game.add_child(audio)
	audio.setup(game)
	var t2 := Time.get_ticks_msec()
	check(audio.loader != null, "long files are read on another thread")
	audio.music("explore")
	audio.play("ui_select")
	audio.update(eye(0, 40), 0.02)           # nothing breaks while they come
	audio.music("")
	while audio.loader and audio.loader.is_alive():
		await process_frame
	var t3 := Time.get_ticks_usec()
	audio.finish_loading()
	var hitch := (Time.get_ticks_usec() - t3) / 1000.0
	print("loaded %d sounds: %d ms at start, long files in %d ms beside the game, %.1f ms to take them over; driver %s" % [audio.library.size(), t2 - t1, Time.get_ticks_msec() - t2, hitch, AudioServer.get_driver_name()])
	check(hitch < 30.0, "no hitch when the long files are ready (%.1f ms)" % hitch)
	await process_frame
	var parts := OS.get_cmdline_user_args()
	for part: Array in [["names", names], ["voices", voices], ["town", places], ["map", backgrounds], ["map", weather], ["map", posts], ["music", moods], ["music", pieces], ["bells", bells], ["cost", cost], ["menus", menus], ["loops", loops]]:
		if not parts.is_empty() and not part[0] in parts:
			continue
		var before := Time.get_ticks_msec()
		game.world = town if part[0] in ["names", "voices", "town"] else country
		audio.setup(game)
		await part[1].call()
		print("-- %s, %.1f s" % [part[1].get_method(), (Time.get_ticks_msec() - before) / 1000.0])
	audio.set_volume(0.0)
	check(AudioServer.is_bus_mute(AudioServer.get_bus_index("Friches")), "volume 0 mutes")
	audio.set_volume(0.8)
	check(not AudioServer.is_bus_mute(AudioServer.get_bus_index("Friches")), "volume 0.8 is heard")
	audio.free()
	check(AudioServer.get_bus_index("Friches") < 0 and AudioServer.get_bus_index("FrichesOutside") < 0, "buses removed on exit")
	terrain.settle()
	game.free()
	await create_timer(0.3).timeout          # the mixer lets go of the last voices
	print("%d checks in %.1f s" % [checks, (Time.get_ticks_msec() - t0) / 1000.0])
	print("AUDIO PASS" if failures.is_empty() else "AUDIO FAIL (%d)" % failures.size())
	quit(0 if failures.is_empty() else 1)


## Names of the contract table, plus every literal name the game's scripts ask for.
func wanted_names() -> Dictionary:
	var out := {}
	var word := RegEx.create_from_string("`([a-z][a-z_0-9]*)`")
	var inside := false
	for line in FileAccess.get_file_as_string("res://friches/CONTRAT.md").split("\n"):
		if line.begins_with("## "):
			inside = line.begins_with(SECTION)
		elif inside and line.begins_with("| "):
			for m in word.search_all(line):
				out[m.get_string(1)] = "contract"
	var call := RegEx.create_from_string("(?:sfx\\(|(?<![.\\w])say\\(|\"sound\": |\"voice\": )\"([a-z_0-9]+)\"")
	for file in SCRIPTS:
		if FileAccess.file_exists("res://friches/" + file):
			for m in call.search_all(FileAccess.get_file_as_string("res://friches/" + file)):
				if not out.has(m.get_string(1)):
					out[m.get_string(1)] = file
	return out


func names() -> void:
	var wanted := wanted_names()
	var from_contract := wanted.values().count("contract")
	check(from_contract >= 70, "contract table read (%d names)" % from_contract)
	var streams := 0
	for n in wanted:
		check(audio.has(n), "sound %s (%s)" % [n, wanted[n]])
	for n in audio.library:
		for tag in audio.library[n]:
			for s in audio.library[n][tag]:
				streams += 1
				check(s.get_length() > 0.05, "%s.%s has a length" % [n, tag])
	for n in NEW_NAMES:
		check(audio.has(n), "sound %s (great map)" % n)
	check(audio.library.talk[""].size() >= 6, "six ways to say hello")
	check(audio.library.thunder.near.size() >= 2 and audio.library.thunder.far.size() >= 2 and audio.library.thunder.near.size() + audio.library.thunder.far.size() >= 3, "thunder, near and far")
	check(audio.library.cloche_loin.keys().size() == audio.QUARTERS.size() and audio.QUARTERS.keys().all(func(k): return audio.library.cloche_loin.has(k)), "a bell for each quarter")
	for key in audio.BEDS.keys() + audio.PIECES.keys() + audio.POSTS.keys():
		check(audio.has(key), "%s exists" % key)
	for list in [audio.DAY_LIFE, audio.NIGHT_LIFE, audio.THINGS, audio.OWN_THINGS]:
		for key in list:
			for n in list[key]:
				check(audio.has(n), "%s of %s" % [n, key])
	var moves = load("res://friches/arms_moves.gd")
	for arm in moves.ARMS:
		check(moves.SOUNDS.has(arm), "%s has its sounds" % arm)
		for act in moves.SOUNDS[arm]:
			check(moves.ARMS[arm].has(act), "%s of %s exists" % [act, arm])
			for cue in moves.SOUNDS[arm][act]:
				check(audio.has(cue[1]) and cue[0] > 0.0 and cue[0] < 1.0, "%s of %s, %s" % [cue[1], arm, act])
	for n in audio.ARM_SOUNDS:
		check(audio.library[n].keys().all(func(k): return k in ["rook", "wisp", "vicar", "briar", "cinder", "rime"]), "%s is given by hero" % n)
	for beast in NEW_BEASTS:
		for n in audio.BEAST_VOICES + ["beast_topple"]:
			check(audio.library[n].has(beast), "%s of %s" % [n, beast])
	for n in ["step_grass", "step_stone", "step_water", "beast_step", "hit_flesh", "hit_hard", "hit_weak", "shot_shotgun", "shot_carbine", "shot_rifle", "shot_bow", "shot_cannon", "shot_frost", "shot_revolver"]:
		check(audio.has(n) and audio.library[n][""].size() >= 3, "%s has variants" % n)
	if ResourceLoader.exists("res://friches/species.gd"):
		var species: Dictionary = load("res://friches/species.gd").SPECIES
		for id in species:
			for n in audio.BEAST_VOICES:
				check(species[id].small or audio.library[n].has(species[id].key), "%s of %s" % [n, species[id].key])
	for c in load("res://friches/classes.gd").CLASSES:
		for n in audio.HERO_SOUNDS:
			check(audio.library[n].has(c.key), "%s of %s" % [n, c.key])
	print("  %d contract names, %d more used by the scripts, %d files" % [from_contract, wanted.size() - from_contract, streams])


func voices() -> void:
	var here := eye(0, 40)
	pass_time(here, 0.5)
	var beast := FakeBeast.new()
	game.add_child(beast)
	beast.global_position = here + Vector3(0, 0, -20)
	game.beasts.append(beast)
	var silent := []
	var far := here + Vector3(6, 0, -8)
	var all := wanted_names()
	for n in NEW_NAMES:
		all[n] = "great map"
	for n in all:
		for at in [Vector3.INF, far]:
			audio.answers.clear()
			for v in audio.voices:
				v.player.stop()
			audio.clock += 5.0
			audio.play(n, at)
			var found := false
			for v in audio.voices:
				if v.player.playing and v.name == n:
					found = true
					check(v.flat == ((at == Vector3.INF and not n in PLACED) or n in audio.UI), "%s: placed in the world only with a position" % n)
			if not found:
				silent.append(n)
	check(silent.is_empty(), "every name starts a voice (%s)" % ", ".join(silent))
	var busy: int = audio.active()
	audio.play("nothing_like_this", far)
	audio.play("")
	audio.play("step_grass", Vector3(NAN, 0, 0))
	check(audio.active("nothing_like_this") == 0 and audio.active() <= busy + 1, "unknown names are ignored")
	# Its own throat for each species, a small one for the pack.
	audio.clock += 5.0
	audio.play("beast_roar", far)
	check(roar_tag() == "vouivre", "the roar belongs to the nearest species (%s)" % roar_tag())
	beast.species = {"id": 10, "key": "lierreux", "small": true}
	audio.clock += 5.0
	audio.play("beast_roar", far)
	check(audio.active("critter_chirp") == 1, "small creatures do not roar")
	beast.species = {"id": 3, "key": "vouivre", "small": false}
	# Crowds: the limits hold, consecutive variants differ.
	var last = null
	var repeats := 0
	for i in 300:
		audio.clock += 0.11
		audio.play("hit_flesh", far)
		audio.play("step_grass")
		audio.play("shot_carbine")
		for v in audio.voices:
			if v.name == "hit_flesh" and v.born == audio.clock:
				repeats += int(v.player.stream == last)
				last = v.player.stream
	check(audio.active("hit_flesh") <= 4 and audio.active("step_grass") <= 3 and audio.active("shot_carbine") <= 6, "limits of simultaneous voices")
	check(repeats == 0, "no variant twice in a row")
	audio.play("beast_roar", far)
	audio.clock += 1.0
	for i in 60:
		audio.clock += 0.05
		for n in ["beast_step", "roots", "crystal_shot", "crystal_shatter", "critter_chirp", "beast_slam", "beast_swipe", "splash", "hit_hard", "explosion"]:
			audio.play(n, far + Vector3(i % 7, 0, 0))
	check(audio.active("beast_roar") >= 1, "a roar survives the crowd")
	check(audio.active() <= audio.FLAT_VOICES + audio.SPACE_VOICES, "the pool never grows")
	beast.free()
	game.beasts.clear()
	await process_frame


func roar_tag() -> String:
	for v in audio.voices:
		if v.player.playing and v.name == "beast_roar":
			for tag in audio.library.beast_roar:
				if v.player.stream in audio.library.beast_roar[tag]:
					return tag
	return ""


func heard() -> Array:
	var out := []
	for key in audio.decks:
		if audio.decks[key].player.playing and audio.decks[key].level > 0.5:
			out.append(key)
	return out


## Lets the silence between two pieces go by.
func skip_silence() -> void:
	audio.hush = 0.0
	audio.bells = 0.0


func moods() -> void:
	var at := eye(-668, -118)
	country.light.at(14.0)
	for key in audio.PIECES:
		check(audio.decks.has(key), "music %s" % key)
	for key in ["camp", "explore", "combat", "victory", "camp"]:
		audio.decks.mus_victory.player.stop()          # its last chord is over
		audio.music(key)
		pass_time(at, 6.0)
		skip_silence()
		pass_time(at, 6.0)
		var now := heard()
		check(now.size() == 1 and (now[0] == "mus_" + key if key in ["combat", "victory"] else now[0] != "mus_combat" and now[0] != "mus_victory"), "mood %s: one piece alone (%s)" % [key, now])
	# A fade, not a cut.
	var old: String = heard()[0]
	audio.music("explore")
	var biggest := 0.0
	for i in 200:
		var before: float = audio.decks[old].level
		pass_time(at, 0.05)
		biggest = maxf(biggest, absf(audio.decks[old].level - before))
	check(biggest < 0.03 and not old in heard(), "a piece fades away slowly (%.3f a frame)" % biggest)
	# A short lull does not stop the hunt music; the rage layer follows the beast.
	var beast := FakeBeast.new()
	game.add_child(beast)
	game.beasts.append(beast)
	audio.music("combat")
	pass_time(at, 3.0)
	var sync: AudioStreamSynchronized = audio.decks.mus_combat.player.stream
	check(sync.get_sync_stream_volume(1) < -50.0, "no rage layer at first")
	audio.music("explore")
	pass_time(at, 1.5)
	audio.music("combat")
	pass_time(at, 1.0)
	check(audio.decks.mus_combat.level > 0.95, "a two-second lull keeps the hunt music")
	beast.enraged = true
	pass_time(at, 2.0)
	check(sync.get_sync_stream_volume(1) > -1.0, "the rage layer comes in")
	beast.enraged = false
	pass_time(at, 5.0)
	check(sync.get_sync_stream_volume(1) < -50.0, "the rage layer goes")
	# Ducking.
	var bus := AudioServer.get_bus_index("FrichesMusic")
	audio.clock += 5.0
	audio.play("beast_roar", at + Vector3(10, 0, 0))
	pass_time(at, 0.3)
	check(AudioServer.get_bus_volume_db(bus) < -9.0, "music steps back under a roar (%.1f dB)" % AudioServer.get_bus_volume_db(bus))
	pass_time(at, 5.0)
	check(AudioServer.get_bus_volume_db(bus) > -0.5, "music returns after the roar")
	game.beasts.clear()
	beast.free()
	audio.music("explore")
	pass_time(at, 12.0)
	check(heard().is_empty() and audio.hush > 8.0, "the land breathes after a hunt (%.0f s)" % audio.hush)
	for key in ["", "no_such_mood"]:
		audio.music("camp")
		skip_silence()
		pass_time(at, 8.0)
		audio.music(key)
		pass_time(at, 12.0)
		check(heard().is_empty(), "mood '%s' is silence" % key)


## The piece fits the place and the hour, and real silences are left between two of them.
func pieces() -> void:
	var cases := [
		["Arbre mère", 14.0, "explore", "mus_forest"], ["Orangerie", 14.0, "explore", "mus_forest"], ["Grève", 14.0, "explore", "mus_coast"], ["Lande", 14.0, "explore", "mus_coast"],
		["Fonderies", 14.0, "explore", "mus_rust"], ["Grand-Place", 14.0, "explore", "mus_explore"], ["Prairie", 14.0, "explore", "mus_explore"],
		["Arbre mère", 23.5, "explore", "mus_night"], ["Fonderies", 23.5, "explore", "mus_night"], ["Refuge", 10.0, "camp", "mus_village"], ["Refuge", 23.0, "camp", "mus_camp"], ["Orangerie", 19.0, "camp", "mus_camp"],
	]
	for c in cases:
		country.light.at(c[1])
		var p: Vector2 = POINTS[c[0]][0]
		settle_at(eye(p.x, p.y))
		audio.playing = c[2]
		var count := {}
		for i in 300:
			audio.last_piece = ""
			var key: String = audio.choose_piece()
			count[key] = int(count.get(key, 0)) + 1
		var best := ""
		for key in count:
			if best == "" or count[key] > count[best]:
				best = key
		check(best == c[3], "%s at %.0f h plays %s (%s)" % [c[0], c[1], c[3], count])
	audio.playing = ""
	# Forty minutes of walking: how much music, how much silence.
	country.light.at(14.0)
	var at := eye(-330, 290)
	audio.mood = ""
	audio.music("explore")
	var sung := 0.0
	var shortest := INF
	var gap := 0.0
	var started := []
	var now := ""
	var age := 0.0
	for i in 40 * 60 * 5:
		cam.global_position = at
		audio.update(at, 0.2)
		if audio.piece != "":
			if now != audio.piece:
				now = audio.piece
				age = 0.0
				if not started.is_empty():
					shortest = minf(shortest, gap)
				started.append(now)
			age += 0.2
			sung += 0.2
			gap = 0.0
			if age > audio.decks[now].player.stream.get_length():         # the driver of the check has no clock of its own
				audio.decks[now].player.stop()
				now = ""
		else:
			gap += 0.2
	var twice := 0
	for i in range(1, started.size()):
		twice += int(started[i] == started[i - 1])
	print("  forty minutes in the meadows: %d pieces, %.0f %% of music, shortest silence %.0f s, %d repeats" % [started.size(), sung / 24.0, shortest, twice])
	check(started.size() >= 6 and sung / 2400.0 > 0.25 and sung / 2400.0 < 0.7 and shortest > 40.0, "music comes and goes")
	check(twice == 0, "no piece follows itself")
	audio.music("")
	pass_time(at, 8.0)


## What the ear knows of a place, at once.
func settle_at(at: Vector3) -> void:
	audio.ear = at
	audio.gust = country.light.wind
	audio.calm = 1.0
	audio.read_sky()
	for i in 8:
		audio.read_land()


## Mean level of every background file, measured inside the engine.
func measure() -> Dictionary:
	var out := {}
	for key in audio.BEDS:
		var s: AudioStreamOggVorbis = audio.library[key][""][0]
		var pb := s.instantiate_playback()
		var sum := 0.0
		for k in 4:
			pb.start(s.get_length() * (0.1 + 0.23 * k))
			for f in pb.mix_audio(1.0, 4096):
				sum += f.length_squared() * 0.5
		out[key] = sum / (4.0 * 4096.0) * db_to_linear(2.0 * float(audio.BEDS[key][0]))
	return out


## Ten points of the map, four hours, and the rain.
func backgrounds() -> void:
	var power := measure()
	var levels := {}
	var now: float = audio.clock
	for name in POINTS:
		var spot: Array = POINTS[name]
		var at := eye(spot[0].x, spot[0].y)
		for when in [["aube 6 h", 6.2, 0.0], ["midi 13 h", 13.0, 0.0], ["soir 19 h 30", 19.5, 0.0], ["nuit 23 h 30", 23.5, 0.0], ["pluie fine 13 h", 13.0, 0.3], ["averse 13 h", 13.0, 1.0]]:
			country.light.at(when[1], when[2])
			audio.breeze.seed = 1
			audio.clock = 60.0
			settle_at(at)
			audio.cover = 0.0
			var l: Dictionary = audio.bed_levels(at)
			levels[name + when[0]] = l
			var loud := []
			var total := 0.0
			for key in l:
				var e: float = power[key] * l[key] * l[key]
				total += e
				if l[key] > 0.02:
					loud.append([e, "%s %.2f" % [key.trim_prefix("amb_"), l[key]]])
			loud.sort_custom(func(a, b): return a[0] > b[0])
			var db := 10.0 * log(maxf(total, 1e-12)) / log(10.0)
			print("  %-12s %-16s %6.1f dB  %s" % [name, when[0], db, ", ".join(loud.slice(0, 6).map(func(x): return x[1]))])
			check(db > -46.0 and db < (-18.0 if when[2] > 0.5 else -23.0), "%s, %s: neither empty nor crowded (%.1f dB)" % [name, when[0], db])
			var peak := 0.0
			for key in l:
				peak = maxf(peak, l[key])
			check(peak <= 1.001, "%s, %s: no level above 1" % [name, when[0]])
		var noon: Dictionary = levels[name + "midi 13 h"]
		check(audio.land[spot[1]] > 0.3, "%s lies in %s (%.2f)" % [name, spot[1], audio.land[spot[1]]])
		check(noon[spot[2]] > (0.12 if spot[2] == "amb_ruin" else 0.35), "%s sounds like %s (%.2f)" % [name, spot[1], noon[spot[2]]])
		check(noon.amb_night < 0.01 and noon.amb_dawn < 0.01 and noon.amb_rain_light + noon.amb_rain_heavy < 0.01, "%s: midday is dry and awake" % name)
		var dawn: Dictionary = levels[name + "aube 6 h"]
		check(dawn.amb_dawn > 0.3 and dawn.amb_cicadas < 0.01, "%s: dawn chorus (%.2f)" % [name, dawn.amb_dawn])
		var dark: Dictionary = levels[name + "nuit 23 h 30"]
		check(dark.amb_night > 0.3 and dark.amb_cicadas + dark.amb_insects + dark.amb_dawn < 0.02, "%s: night has crickets, not cicadas (%.2f)" % [name, dark.amb_night])
		var pour: Dictionary = levels[name + "averse 13 h"]
		check(pour.amb_rain_heavy > 0.8 and pour.amb_insects + pour.amb_cicadas < 0.01, "%s: the downpour hushes the insects" % name)
		check(levels[name + "pluie fine 13 h"].amb_rain_light > 0.6 and levels[name + "pluie fine 13 h"].amb_rain_heavy < 0.05, "%s: a drizzle is not a downpour" % name)
	audio.clock = now
	# From one land to the next there is no wall.
	country.light.at(13.0)
	var worst := 0.0
	var where := ""
	for way in [[Vector2(-690, -150), Vector2(-560, 560)], [Vector2(30, 420), Vector2(640, 640)], [Vector2(620, -420), Vector2(-300, -650)], [Vector2(0, 40), Vector2(30, 420)]]:
		var before := {}
		var steps := int(way[0].distance_to(way[1]) / 4.0)
		for i in steps:
			var p: Vector2 = way[0].lerp(way[1], float(i) / steps)
			audio.ear = eye(p.x, p.y)
			audio.read_land()
			var l: Dictionary = audio.bed_levels(audio.ear)
			for key in ["amb_forest", "amb_marsh", "amb_moor", "amb_rust", "amb_life", "amb_ruin", "amb_wind"]:
				if absf(l[key] - float(before.get(key, l[key]))) > worst:
					worst = absf(l[key] - before[key])
					where = "%s at %s" % [key, p.round()]
			before = l
	check(worst < 0.2, "lands melt into one another (%.2f in four metres, %s)" % [worst, where])


## Rain on a roof, mist, drops after the shower, thunder.
func weather() -> void:
	var p: Vector2 = POINTS["Refuge"][0]
	var at := eye(p.x, p.y)
	country.light.at(13.0, 1.0)
	pass_time(at, 8.0)
	var open: float = audio.beds.amb_rain_heavy.level
	check(audio.cover < 0.05 and open > 0.8, "open sky: the whole downpour (%.2f)" % open)
	var roof := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	shape.shape.size = Vector3(30, 0.3, 30)
	roof.add_child(shape)
	game.add_child(roof)
	roof.global_position = at + Vector3(0, 3, 0)
	for i in 3:
		await physics_frame
	pass_time(at, 9.0)
	var out := AudioServer.get_bus_index("FrichesOutside")
	check(audio.cover > 0.9, "a roof overhead is felt (%.2f)" % audio.cover)
	check(audio.beds.amb_rain_roof.level > 0.7 and audio.beds.amb_rain_heavy.level < open * 0.7, "rain drums on the roof")
	check(AudioServer.is_bus_effect_enabled(out, 0) and audio.outside_filter.cutoff_hz < 2500.0 and AudioServer.get_bus_volume_db(out) < -3.0, "the outside is muffled (%.0f Hz)" % audio.outside_filter.cutoff_hz)
	var q: Vector2 = POINTS["Fonderies"][0]
	var iron := eye(q.x, q.y)
	roof.global_position = iron + Vector3(0, 3, 0)
	for i in 3:
		await physics_frame
	pass_time(iron, 9.0)
	check(audio.beds.amb_rain_tin.level > 0.5 and audio.beds.amb_rain_roof.level < 0.3, "sheet iron in the valley of rust")
	roof.free()
	for i in 3:
		await physics_frame
	country.light.at(13.0)
	country.light.wet = 0.9
	pass_time(at, 9.0)
	check(audio.beds.amb_drips.level > 0.4 and audio.beds.amb_rain_heavy.level < 0.05, "drops after the shower")
	check(not AudioServer.is_bus_effect_enabled(out, 0), "clear again in the open")
	country.light.wet = 0.0
	country.light.thick = 4.2
	pass_time(at, 3.0)
	check(AudioServer.is_bus_effect_enabled(out, 0) and audio.outside_filter.cutoff_hz < 7000.0 and audio.outside_filter.cutoff_hz > 3000.0, "mist softens the far away (%.0f Hz)" % audio.outside_filter.cutoff_hz)
	country.light.thick = 1.0
	pass_time(at, 2.0)
	for c in [[-2.8, "near"], [-9.0, "far"]]:
		for v in audio.voices:
			v.player.stop()
		audio.clock += 5.0
		audio.play("thunder", Vector3.INF, c[0])
		check(tag_of("thunder") == c[1], "thunder at %.1f dB is %s (%s)" % (c + [tag_of("thunder")]))


## Loops that belong somewhere, and the voice of each inhabitant.
func posts() -> void:
	var village := FakeSite.new()
	village.wheel = Node3D.new()
	game.add_child(village.wheel)
	village.wheel.global_position = eye(20, 430)
	village.spots = {"fire": eye(36, 414)}
	village.people = [{"key": "hulotte", "at": eye(30, 420)}, {"key": "effraie", "at": eye(50, 420)}, {"key": "cheveche", "at": eye(70, 420)}]
	country.sites.known = {"refuge": village, "barrage": FakeSite.new()}
	country.light.at(13.0)
	pass_time(eye(30, 416), 2.0)
	var running := []
	for v in audio.post_players:
		if v.player.playing:
			running.append(v.post.name)
	check("amb_wheel" in running and "amb_fire" in running and not "amb_fall" in running, "wheel and fire of the Refuge (%s)" % ", ".join(running))
	pass_time(eye(-40, -740), 2.0)
	running.clear()
	for v in audio.post_players:
		if v.player.playing:
			running.append(v.post.name)
	check(running == ["amb_fall"], "the fall of the dam (%s)" % ", ".join(running))
	var pitch := {}
	for who in village.people:
		pitch[who.key] = audio.voice_of(who.at)
		check(audio.voice_of(who.at + Vector3(0.4, 0, 0.3)) == pitch[who.key], "%s keeps its voice" % who.key)
	check(absf(pitch.hulotte - pitch.effraie) > 0.01 and absf(pitch.effraie - pitch.cheveche) > 0.01, "inhabitants do not share a voice (%s)" % [pitch.values()])
	audio.known_sites.clear()
	audio.posts.clear()
	for v in audio.post_players:
		v.player.stop()
		v.post = {}
	country.sites.known = {}
	village.wheel.free()
	await process_frame


func tag_of(sound: String) -> String:
	for v in audio.voices:
		if v.player.playing and v.name == sound:
			for tag in audio.library[sound]:
				if v.player.stream in audio.library[sound][tag]:
					return tag
	return ""


var since := 0.0
var rung_at := {}


## New bells heard during some seconds, in order.
func bells_heard(at: Vector3, seconds: float) -> Array:
	var out := []
	for i in int(seconds * 10.0):
		pass_time(at, 0.1)
		for v in audio.voices:
			if v.name in ["evening_chime", "cloche_loin", "grande_cloche"] and v.born > rung_at.get(v.player.get_instance_id(), since):
				rung_at[v.player.get_instance_id()] = v.born
				for tag in audio.library[v.name]:
					if v.player.stream in audio.library[v.name][tag]:
						out.append((v.name + "." + tag).trim_suffix("."))
	return out


func bells() -> void:
	var at := eye(-330, 290)
	audio.answers.clear()
	since = audio.clock
	country.light.at(17.95)
	pass_time(at, 1.0)
	audio.bells = 0.0
	country.light.at(18.02)
	var rung := bells_heard(at, 45.0)
	check(rung.size() in [2, 3] and rung[0] == "evening_chime.refuge", "vespers at six, one or two answers (%s)" % ", ".join(rung))
	check(bells_heard(at, 60.0).is_empty(), "vespers ring once an evening")
	game.progress.vespers = true
	country.light.at(17.95)
	pass_time(at, 1.0)
	country.light.at(18.02)
	rung = bells_heard(at, 60.0)
	check(rung.size() == 8 and rung[0] == "evening_chime.refuge" and rung[7] == "cloche_loin.place", "every quarter answers once the great bell has rung (%s)" % ", ".join(rung))
	# The ceremony of vespers.gd: nobody answers twice, the music gives way.
	country.light.at(14.0)
	audio.bells = 0.0
	audio.music("explore")
	skip_silence()
	pass_time(at, 4.0)
	check(heard().size() == 1, "music before the ceremony")
	game.bells = FakeBells.new()
	game.bells.playing = true
	audio.play("grande_cloche", at + Vector3(12, 0, 0), 4.0)
	rung = bells_heard(at, 6.0)
	for i in 7:
		audio.play("cloche_loin", audio.ear + Vector3(45, 12, 0))
		rung += bells_heard(at, 2.8)
	var expected: Array = ["grande_cloche"] + audio.QUARTERS.keys().map(func(k): return "cloche_loin." + k)
	check(rung == expected, "the seven quarters answer in their order (%s)" % ", ".join(rung))
	check(heard().is_empty(), "the music gives way to the ceremony")
	check(audio.calm < 0.2, "the birds listen to the bells")
	game.bells.playing = false
	game.bells = null
	audio.music("")
	pass_time(at, 6.0)


## The script must stay under 0.4 ms a frame, at every kind of place.
func cost() -> void:
	audio.music("explore")
	for name in ["Refuge", "Arbre mère", "Grève", "Fonderies"]:
		country.light.at(14.0, 0.5)
		var p: Vector2 = POINTS[name][0]
		var at := eye(p.x, p.y)
		pass_time(at, 2.0)
		var spent := PackedInt64Array()
		var slow := []
		for i in 1800:
			cam.global_position = at + Vector3(sin(i * 0.01) * 6.0, 0, 0)
			var t0 := Time.get_ticks_usec()
			audio.update(at, 1.0 / 60.0)
			spent.append(Time.get_ticks_usec() - t0)
			if spent[-1] > 900:
				slow.append([i, spent[-1], audio.tick > 0.10, audio.slow_tick > 0.68, audio.voices.filter(func(v): return v.born == audio.clock).map(func(v): return v.name)])
		var sum := 0
		for x in spent:
			sum += x
		spent.sort()
		print("  update at %-11s %4.0f us on average, 95 %% under %d us, 99 %% under %d us, worst %d us" % [name, sum / 1800.0, spent[1710], spent[1782], spent[1799]])
		if not slow.is_empty():
			print("    slow frames [index, us, tick, slow tick, started]: %s" % [slow])
		check(sum / 1800.0 < 400.0, "%s: under 0.4 ms a frame" % name)
	audio.music("")
	pass_time(eye(0, 40), 6.0)


## The old town without atlas, light nor places: the fallbacks.
func places() -> void:
	var spots := {"camp": eye(0, 128), "plaza": eye(0, 40), "lake": eye(58, -6), "viaduct": eye(0, -84), "court": eye(-80, -40), "roof": eye(-40, 20, 30.0)}
	var level := {}
	for key in spots:
		pass_time(spots[key], 9.0)
		level[key] = {}
		for bed in audio.beds:
			level[key][bed] = audio.beds[bed].level
		check(audio.fire.playing == (key == "camp"), "camp fire at %s" % key)
		print("  %-8s wind %.2f  ruins %.2f  insects %.2f  water %.2f  reverb %.2f" % [key, level[key].amb_wind, level[key].amb_ruin, level[key].amb_insects, level[key].amb_water, audio.enclosure])
	check(level.lake.amb_water > 0.6 and level.plaza.amb_water < 0.1, "water only by the basin")
	check(level.viaduct.amb_ruin > level.plaza.amb_ruin + 0.2, "the viaduct sounds hollow")
	check(level.roof.amb_wind > level.plaza.amb_wind + 0.1, "more wind up high")
	check(level.roof.amb_insects < level.plaza.amb_insects, "insects stay in the grass")
	# Wildlife: varied, then silent during a hunt.
	var seen := {}
	for i in 4000:
		pass_time(spots.plaza, 0.1)
		for v in audio.voices:
			if v.player.playing and v.player.bus in [&"FrichesAmbience", &"FrichesOutside"]:
				seen[v.name] = true
	check(seen.size() >= 7, "varied wildlife (%s)" % ", ".join(seen.keys()))
	audio.music("combat")
	pass_time(spots.plaza, 3.0)
	check(audio.calm < 0.05, "birds fall silent during a hunt")
	audio.music("")
	# Under water, then speed.
	var deep := Vector3(96, game.world.terrain.WATER - 0.6, -6)
	pass_time(deep, 1.0)
	var bus := AudioServer.get_bus_index("FrichesWorld")
	check(audio.wet > 0.9 and AudioServer.is_bus_effect_enabled(bus, 0) and audio.water_filters[0].cutoff_hz < 900.0, "muffled under water")
	check(audio.beds.amb_under.player.playing, "underwater background")
	pass_time(spots.plaza, 2.0)
	check(not AudioServer.is_bus_effect_enabled(bus, 0), "clear again out of the water")
	game.player.gliding = true
	game.player.velocity = Vector3(0, -2, -14)
	pass_time(spots.roof, 1.0)
	check(audio.beds.loop_air.level > 0.4, "air while gliding")
	game.player.gliding = false
	game.player.velocity = Vector3.ZERO
	pass_time(spots.plaza, 3.0)
	check(audio.beds.loop_air.level < 0.05, "no air at rest")


func menus() -> void:
	audio.music("camp")
	skip_silence()
	pass_time(eye(0, 128), 5.0)
	check(heard().size() == 1, "music at the camp")
	var deck: Dictionary = audio.decks[heard()[0]]
	paused = true
	for i in 4:
		await process_frame
	audio.clock += 5.0
	audio.play("ui_select")
	audio.update(eye(0, 128), 0.02)
	var at: float = deck.player.get_playback_position()
	await create_timer(0.7, true).timeout
	check(deck.player.playing and deck.player.get_playback_position() > at, "music goes on in menus")
	check(audio.can_process(), "audio runs while the tree is paused")
	var done := true
	for v in audio.voices:
		if v.name == "ui_select" and v.player.playing and v.player.get_playback_position() <= 0.0:
			done = false
	check(done, "interface sounds play in menus")
	paused = false


## Plays every loop across its joint inside the engine: the signal must not jump there more than it
## does around, and the sound must start again at once.
func loops() -> void:
	for n in audio.library:
		if not (n.begins_with("amb_") or n.begins_with("loop_") or n.begins_with("mus_")):
			continue
		var s: AudioStreamOggVorbis = audio.library[n][""][0]
		if n.begins_with("mus_") and not n in audio.HUNT:         # a passage: it begins and ends in silence
			var tail := s.instantiate_playback()
			tail.start(s.get_length() - 0.1)
			var last := 0.0
			for f in tail.mix_audio(1.0, 4000):
				last = maxf(last, f.length())
			check(not s.loop and last < 0.01, "%s ends by itself (%.4f)" % [n, last])
			continue
		var length := s.get_length()
		check(s.loop and length > 10.0 and absf(length - roundf(length)) < 0.0001, "%s is a loop of whole seconds (%.4f)" % [n, length])
		var pb := s.instantiate_playback()
		pb.start(length - 0.5)
		var frames: PackedVector2Array = pb.mix_audio(1.0, 44100)
		check(pb.get_loop_count() == 1, "%s went round once" % n)
		var joint := 0.0
		var around := 0.0
		var power := [0.0, 0.0]
		for i in range(18000, 26000):
			var step := (frames[i] - frames[i - 1]).length()
			if absi(i - 22051) <= 5:
				joint = maxf(joint, step)
			else:
				around = maxf(around, step)
			power[int(i > 22051)] += frames[i].length_squared()
		check(joint <= maxf(around * 1.05, 0.001), "%s: no click at the joint (%.4f, around %.4f)" % [n, joint, around])
		check(power[1] > power[0] * 0.02, "%s: no hole after the joint" % n)
