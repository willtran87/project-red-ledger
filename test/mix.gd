extends Node
## Listens to the live mix: effects step back under a voice, music follows the fight, and nothing clips.
## godot --headless --path . res://test/mix.tscn

const FrameBudget := preload("res://test/frame_budget.gd")

var bad := 0


func _ready() -> void:
	Game.bot = true
	Sfx.volumes(Game.DEFAULTS)
	var p := AudioStreamPlayer.new()
	p.stream = Sfx.stream("beam_loop")
	p.bus = "Effects"
	add_child(p)
	p.play()
	await _wait(0.6)
	var alone := await _level("Effects", 1.0)
	Sfx.say("i_301")
	await _wait(0.9)
	var under := await _level("Effects", 1.5)
	var voice := await _level("Voice", 1.0)
	_same("effects drop %.1f dB under a voice (voice %.1f dB)" % [alone - under, voice], alone - under > 2.5 and alone - under < 9.0)
	await _wait(8.0)
	var after := await _level("Effects", 1.0)
	_same("and come back (%.1f dB before, %.1f after)" % [alone, after], absf(after - alone) < 1.5)
	p.stop()
	Sfx.music("ch1")
	Sfx.heat_target = 0.0
	await _wait(1.5)
	_same("calm music alone at first", Sfx._music.calm.volume_db > -3.0 and Sfx._music.fight.volume_db < -30.0)
	Sfx.heat_target = 1.0
	var low := 0.0
	for i in 40:
		await _wait(0.05)
		low = minf(low, linear_to_db(sqrt(pow(db_to_linear(Sfx._music.calm.volume_db), 2) + pow(db_to_linear(Sfx._music.fight.volume_db), 2))))
	_same("fight music within two seconds, never dipping more than %.1f dB on the way" % -low, Sfx._music.fight.volume_db > -3.0 and Sfx._music.calm.volume_db < -20.0 and low > -8.0)
	_same("both halves in step (%.0f ms apart)" % (absf(Sfx._music.calm.get_playback_position() - Sfx._music.fight.get_playback_position()) * 1000.0), absf(Sfx._music.calm.get_playback_position() - Sfx._music.fight.get_playback_position()) < 0.03)
	# The worst case: everything at once.
	for i in 24:
		Sfx.play(["explosion", "riveter_fire", "launcher_fire", "copier_fire"][i % 4], 4.0)
	var top := -100.0
	for i in 30:
		await get_tree().process_frame
		top = maxf(top, AudioServer.get_bus_peak_volume_left_db(0, 0))
	_same("two dozen blasts at once peak at %.1f dB" % top, top <= 0.0)
	print("MIX %s" % ("ok" if bad == 0 else "%d wrong" % bad))
	await FrameBudget.finish_audio(get_tree())
	get_tree().quit(bad)


func _level(bus: String, secs: float) -> float:
	var i := AudioServer.get_bus_index(bus)
	var sum := 0.0
	var n := 0
	var end := Time.get_ticks_msec() + int(secs * 1000)
	while Time.get_ticks_msec() < end:
		await get_tree().process_frame
		sum += db_to_linear(AudioServer.get_bus_peak_volume_left_db(i, 0))
		n += 1
	return linear_to_db(sum / n)


func _wait(s: float) -> void:
	await get_tree().create_timer(s, true, false, true).timeout


func _same(what: String, ok: bool) -> void:
	print("%s  %s" % ["ok   " if ok else "WRONG", what])
	if not ok:
		bad += 1
