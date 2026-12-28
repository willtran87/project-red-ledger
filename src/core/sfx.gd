extends Node
## All sound: one-shots, loops, music that follows the fight, and voices with captions.

const DIR := "res://assets/audio/"
const VOICES_3D := 40
const VOICES_2D := 20

## Gentle per-family trims, in decibels.
const TRIM := {"step": -13.0, "impact": -9.0, "debris": -10.0, "ui": -7.0, "recover": -9.0, "clock": -12.0, "land": -8.0, "jump": -12.0, "weapon": -10.0, "rivet": -10.0}

var _bank := {}  ## name -> [streams]
var _last := {}
var _p3: Array[AudioStreamPlayer3D] = []
var _p2: Array[AudioStreamPlayer] = []
var _i3 := 0
var _i2 := 0
var _pellet_hits: Dictionary[String, PackedVector3Array] = {}
var _group_impacts := false
var _music := {}  ## calm, fight -> player
var _music_id := ""
var _heat := 0.0  ## 0 calm, 1 fight
var heat_target := 0.0
var _amb: AudioStreamPlayer
var _voice: AudioStreamPlayer
var _queue: Array = []
var _lines := {}
var _duck := 0.0
var _busy_until := 0.0
var _now := 0.0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for b: String in ["Music", "Effects", "Voice", "Ambience", "UI"]:
		AudioServer.add_bus()
		var i := AudioServer.bus_count - 1
		AudioServer.set_bus_name(i, b)
		AudioServer.set_bus_send(i, "Master")
	var lim := AudioEffectHardLimiter.new()
	lim.ceiling_db = -0.6
	AudioServer.add_bus_effect(0, lim)
	var rev := AudioEffectReverb.new()
	rev.room_size = 0.45
	rev.damping = 0.6
	rev.wet = 0.10
	rev.dry = 1.0
	rev.hipass = 0.15
	AudioServer.add_bus_effect(AudioServer.get_bus_index("Effects"), rev)
	# Gunfire is as loud as talking, so it steps back a little while somebody speaks.
	for b: String in ["Effects", "Ambience"]:
		var c := AudioEffectCompressor.new()
		c.sidechain = "Voice"
		c.threshold = -34.0
		c.ratio = 1.2
		c.attack_us = 20000.0
		c.release_ms = 350.0
		AudioServer.add_bus_effect(AudioServer.get_bus_index(b), c)
	var low := AudioEffectLowPassFilter.new()
	low.cutoff_hz = 20000
	AudioServer.add_bus_effect(AudioServer.get_bus_index("Music"), low)
	for i in VOICES_3D:
		var p := AudioStreamPlayer3D.new()
		p.bus = "Effects"
		p.unit_size = 7.0
		p.max_distance = 70.0
		p.attenuation_filter_cutoff_hz = 9000.0
		p.panning_strength = 1.1
		p.process_mode = Node.PROCESS_MODE_PAUSABLE
		add_child(p)
		_p3.append(p)
	for i in VOICES_2D:
		var p := AudioStreamPlayer.new()
		p.bus = "Effects"
		add_child(p)
		_p2.append(p)
	for k: String in ["calm", "fight"]:
		var p := AudioStreamPlayer.new()
		p.bus = "Music"
		add_child(p)
		_music[k] = p
	_amb = AudioStreamPlayer.new()
	_amb.bus = "Ambience"
	add_child(_amb)
	_voice = AudioStreamPlayer.new()
	_voice.bus = "Voice"
	add_child(_voice)
	_index()
	_lines = JSON.parse_string(FileAccess.get_file_as_string("res://src/story/lines.json"))


func _index() -> void:
	for f in ResourceLoader.list_directory(DIR + "sfx/"):
		var n := f.get_basename()
		var tail := n.get_slice("_", n.get_slice_count("_") - 1)
		var key := n.substr(0, n.length() - tail.length() - 1) if tail.is_valid_int() else n
		if not _bank.has(key):
			_bank[key] = []
		_bank[key].append(DIR + "sfx/" + f)


func has(name: String) -> bool:
	return _bank.has(name)


func stream(name: String) -> AudioStream:
	if not _bank.has(name):
		return null
	var set: Array = _bank[name]
	var i := randi() % set.size()
	if set.size() > 1 and _last.get(name, -1) == i:
		i = (i + 1) % set.size()
	_last[name] = i
	return _open(name, i)


func _open(name: String, i: int) -> AudioStream:
	var set: Array = _bank[name]
	if set[i] is String:
		var path: String = set[i]
		if not ResourceLoader.exists(path):
			return null
		set[i] = load(path)
		if set[i] is AudioStreamWAV and name.ends_with("_loop"):
			set[i].loop_mode = AudioStreamWAV.LOOP_FORWARD
			set[i].loop_end = int(set[i].get_length() * set[i].mix_rate)
	return set[i]


var _fetched := false
var _fetching := false
var _voice_cache := {}


## Read every effect in from disk now, not in the middle of the first fight. Voices are left until they speak.
func fetch() -> void:
	if _fetched:
		return
	for name: String in _bank:
		for i in _bank[name].size():
			_open(name, i)
	_fetched = true


## Time-sliced audio preload so single-threaded Web builds never stall on startup.
func fetch_async(budget_ms := 3.0) -> void:
	if _fetched or _fetching:
		return
	_fetching = true
	var t0 := Time.get_ticks_msec()
	for name: String in _bank:
		for i in _bank[name].size():
			_open(name, i)
			if Time.get_ticks_msec() - t0 >= budget_ms:
				if not is_inside_tree():
					_fetching = false
					return
				await get_tree().process_frame
				if not is_inside_tree():
					_fetching = false
					return
				t0 = Time.get_ticks_msec()
	_fetched = true
	_fetching = false


## Loading a WAV does not decode its Web Audio sample. Prepare common combat
## sounds in small batches before control returns, without advancing the RNG.
func prepare_web_combat(level: Level) -> void:
	var families := {"impact": true, "step": true, "riveter": true, "repeater": true,
		"staple": true, "launcher": true, "explosion": true, "weapon": true,
		"hurt": true, "pa": true, "phone": true, "debris": true}
	if Game.chapter == 2:
		# These can all start in the same tick as a hit, execution or pickup.
		# Opening the WAV alone still leaves a synchronous decode on first play.
		for family in ["glass", "door", "switch", "ui", "stamp", "rivet", "recover",
				"falter", "pickup", "dash", "jump", "land", "settle", "dry", "spawn"]:
			families[family] = true
	for enemy in level.enemies:
		families[enemy.kind] = true
	var start := Time.get_ticks_usec()
	for key: String in _bank:
		if not families.has(key.get_slice("_", 0)) or key.ends_with("_loop"):
			continue
		for i in _bank[key].size():
			_prepare_sample(_open(key, i))
			if Time.get_ticks_usec() - start >= 4000:
				await get_tree().process_frame
				start = Time.get_ticks_usec()


func _prepare_sample(stream_: AudioStream) -> void:
	if stream_ and not AudioServer.is_stream_registered_as_sample(stream_):
		AudioServer.register_stream_as_sample(stream_)


## Preload voice clips for the active chapter, 1 file per frame.
func preload_chapter_voices(ch: int) -> void:
	if DisplayServer.get_name() == "headless":
		return
	var prefix := str(ch + 1)
	for f in ResourceLoader.list_directory(DIR + "voice/"):
		if not f.ends_with(".wav"):
			continue
		var base := f.get_basename()
		var tail := base.get_slice("_", base.get_slice_count("_") - 1)
		if not tail.begins_with(prefix) and not (ch == 4 and base == "c_601"):
			continue
		var path := DIR + "voice/" + f
		if _voice_cache.has(path) or not ResourceLoader.exists(path):
			continue
		_voice_cache[path] = load(path)
		_prepare_sample(_voice_cache[path])
		if not is_inside_tree():
			return
		await get_tree().process_frame
		if not is_inside_tree():
			return


func _trim(name: String) -> float:
	return TRIM.get(name.get_slice("_", 0), 0.0)


## A sound in your head: weapons, pickups, the interface.
func play(name: String, db := 0.0, pitch := 1.0, wobble := 0.04, bus := "Effects") -> void:
	var s := stream(name)
	if s == null:
		return
	var p := _p2[_i2]
	_i2 = (_i2 + 1) % VOICES_2D
	p.stream = s
	p.bus = bus
	p.volume_db = db + _trim(name)
	p.pitch_scale = pitch * randf_range(1.0 - wobble, 1.0 + wobble)
	p.play()


## A single riveter shot can start twelve positional Web Audio voices on
## the same target. Keep a voice per material and distinct impact location.
func group_impacts(enabled: bool) -> void:
	_group_impacts = enabled
	_pellet_hits.clear()


func _heard_impact(name: String, pos: Vector3) -> bool:
	var hits := _pellet_hits.get(name, PackedVector3Array()) as PackedVector3Array
	for hit in hits:
		if hit.distance_squared_to(pos) < 1.0:
			return true
	hits.append(pos)
	_pellet_hits[name] = hits
	return false


## A sound in the world.
func at(name: String, pos: Vector3, db := 0.0, pitch := 1.0, reach := 1.0, wobble := 0.05) -> void:
	var s := stream(name)
	if s == null or not is_inside_tree():
		return
	var cam := get_viewport().get_camera_3d()
	if cam and cam.global_position.distance_to(pos) > 70.0 * reach:
		return
	# Roll stream and pitch even for a duplicate. Pellet spread uses the same RNG.
	var rate := pitch * randf_range(1.0 - wobble, 1.0 + wobble)
	if _group_impacts and name.begins_with("impact_") and _heard_impact(name, pos):
		return
	var p := _p3[_i3]
	_i3 = (_i3 + 1) % VOICES_3D
	p.stream = s
	# A single shot can otherwise construct several Web Audio graphs in
	# the physics tick. Mix impacts together through the existing Effects bus.
	# These players are shared across chapters and sound families.
	if Game.is_web():
		var mix_impact := Game.chapter == 2 and name.begins_with("impact_")
		p.playback_type = AudioServer.PLAYBACK_TYPE_STREAM if mix_impact else AudioServer.PLAYBACK_TYPE_DEFAULT
	p.volume_db = db + _trim(name)
	p.unit_size = 7.0 * reach
	p.max_distance = 70.0 * reach
	p.pitch_scale = rate
	p.global_position = pos
	p.reset_physics_interpolation()
	p.play()


## A loop played for a while, then let go. For interface and story moments.
func burst(name: String, secs: float, db := 0.0, pos := Vector3.INF, reach := 1.0) -> void:
	var s := stream(name)
	if s == null:
		return
	var p: Node
	if pos.is_finite():
		p = AudioStreamPlayer3D.new()
		p.unit_size = 7.0 * reach
		p.max_distance = 70.0 * reach
	else:
		p = AudioStreamPlayer.new()
	p.set("bus", "Effects")
	p.set("stream", s)
	p.set("volume_db", db)
	add_child(p)
	if pos.is_finite():
		(p as Node3D).global_position = pos
	p.call("play")
	var tw := p.create_tween()
	tw.tween_interval(secs)
	tw.tween_property(p, "volume_db", -50.0, 0.5)
	tw.tween_callback(p.queue_free)


## A loop that lives on something. Free it to stop it.
func loop(name: String, parent: Node3D, db := 0.0, reach := 1.0, pitch := 1.0) -> AudioStreamPlayer3D:
	var p := AudioStreamPlayer3D.new()
	p.bus = "Effects"
	p.stream = stream(name)
	p.volume_db = db
	p.unit_size = 5.0 * reach
	p.max_distance = 45.0 * reach
	p.pitch_scale = pitch
	p.attenuation_filter_cutoff_hz = 8000.0
	parent.add_child(p)
	if p.stream:
		p.play(randf() * p.stream.get_length())
	return p


## The Web audio driver decodes a whole sample on first play. Keep the
## pending loops on the level so they can be released on chapter changes.
func prepare_web_loops(level: Node, paths: Array[String]) -> void:
	if not Game.is_web():
		return
	var loops: Array[AudioStream] = []
	for path in paths:
		var stream := load(DIR + path + ".ogg") as AudioStreamOggVorbis
		if stream == null:
			continue
		stream.loop = true
		if not AudioServer.is_stream_registered_as_sample(stream):
			AudioServer.register_stream_as_sample(stream)
		loops.append(stream)
	level.set_meta("audio_loops", loops)


func music(id: String, fade := 1.5) -> void:
	if id == _music_id:
		return
	_music_id = id
	var old := [_music.calm, _music.fight]
	for p: AudioStreamPlayer in old:
		if p.playing:
			var t := create_tween()
			t.tween_property(p, "volume_db", -60.0, fade)
			t.tween_callback(p.queue_free)
		else:
			p.queue_free()
	for k: String in ["calm", "fight"]:
		var p := AudioStreamPlayer.new()
		p.bus = "Music"
		p.volume_db = -60.0
		add_child(p)
		_music[k] = p
	if id == "":
		return
	var pair := ResourceLoader.exists(DIR + "music/%s_calm.ogg" % id)
	for k: String in ["calm", "fight"]:
		var path := DIR + "music/%s%s.ogg" % [id, "_" + k if pair else ""]
		if not ResourceLoader.exists(path) or (not pair and k == "fight"):
			continue
		var s: AudioStreamOggVorbis = load(path)
		s.loop = true
		_music[k].stream = s
	_music.calm.play()
	if pair:
		_music.fight.play()
	_music.calm.set_meta("solo", not pair)


func ambience(id: String, db := -8.0) -> void:
	var path := DIR + "amb/%s.ogg" % id
	if not ResourceLoader.exists(path):
		return
	var s: AudioStreamOggVorbis = load(path)
	s.loop = true
	if _amb.stream == s and _amb.playing:
		return
	_amb.stream = s
	_amb.volume_db = db
	_amb.play()


func quiet() -> void:
	_queue.clear()
	_voice.stop()
	_busy_until = 0.0
	heat_target = 0.0
	_amb.stop()


## Queue a line of dialogue. Captions follow the voice.
func say(id: String, gap := 0.25) -> void:
	if _lines.has(id):
		_queue.append([id, gap])


func talking() -> bool:
	return not _queue.is_empty() or _now < _busy_until


func _process(dt: float) -> void:
	if get_tree().paused and Game.level:
		if _voice.playing:
			_voice.stream_paused = true
		return
	if _voice.stream_paused:
		_voice.stream_paused = false
	_now += dt
	if not _queue.is_empty() and _now >= _busy_until:
		var q: Array = _queue.pop_front()
		_speak(q[0], q[1])
	_duck = move_toward(_duck, 1.0 if _now < _busy_until else 0.0, dt * 3.0)
	_heat = move_toward(_heat, heat_target, dt * (1.4 if heat_target > _heat else 0.28))
	var solo: bool = _music.calm.get_meta("solo", false)
	var trim := -7.0 * _duck
	_blend(_music.calm, 1.0 if solo else cos(_heat * PI * 0.5), trim, dt)
	_blend(_music.fight, sin(_heat * PI * 0.5), trim, dt)


func _blend(p: AudioStreamPlayer, k: float, trim: float, dt: float) -> void:
	if is_instance_valid(p) and p.playing:
		var want := linear_to_db(maxf(k, 0.001)) + trim
		var current := p.volume_db
		var next := lerpf(current, maxf(want, -60.0), minf(1.0, dt * 6.0))
		# AudioStreamPlayer stores a float32. Once the fade settles, avoid
		# resending the same volume to the browser's mixer on every frame.
		if not Game.is_web() or Vector2(next, 0).x != current:
			p.volume_db = next


var _last_pa := -100.0

func _speak(id: String, gap: float) -> void:
	var l: Dictionary = _lines[id]
	# The speakers clear their throat first, if they have been quiet for a while.
	if l.who == "model" and _now - _last_pa > 30.0:
		_last_pa = _now
		play("pa_chime", -7.0, 1.0, 0.0, "Voice")
		_queue.push_front([id, gap])
		_busy_until = _now + 1.1
		return
	if l.who == "model":
		_last_pa = _now
	var path := DIR + "voice/%s.wav" % id
	var secs: float = 1.2 + l.text.length() * 0.058
	if _voice_cache.has(path):
		_voice.stream = _voice_cache[path]
		secs = maxf(_voice.stream.get_length(), 1.0)
		_voice.volume_db = 0.0
		_voice.play()
	elif ResourceLoader.exists(path):
		var vs: AudioStream = load(path)
		_voice_cache[path] = vs
		_voice.stream = vs
		secs = maxf(_voice.stream.get_length(), 1.0)
		_voice.volume_db = 0.0
		_voice.play()
	_busy_until = _now + secs + gap
	Game.said.emit(l.who, l.text, secs + 0.5)


func volumes(s: Dictionary) -> void:
	AudioServer.set_bus_volume_db(0, linear_to_db(maxf(s.master, 0.0001)))
	for b: Array in [["Music", s.music * 0.8], ["Effects", s.effects], ["UI", s.effects], ["Ambience", s.effects], ["Voice", s.voice]]:
		var i := AudioServer.get_bus_index(b[0])
		if i >= 0:
			AudioServer.set_bus_volume_db(i, linear_to_db(maxf(b[1], 0.0001)))


## Muffles the music, for pauses and for dying.
func muffle(on: bool) -> void:
	var e: AudioEffectLowPassFilter = AudioServer.get_bus_effect(AudioServer.get_bus_index("Music"), 0)
	create_tween().tween_property(e, "cutoff_hz", 500.0 if on else 20000.0, 0.35)
