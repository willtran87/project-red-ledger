extends RefCounted
## Wall time between rendered frames. GPU time overlaps CPU work and is diagnostic.
const FRAME_MS := 16.67
const P99_MS := 25.0
const STALL_MS := 50.0
const MIN_FRAMES := 300


## Nearest rank. Both callers sort once, after the capture.
static func percentile(sorted_ms: Array[float], percent: int) -> float:
	return sorted_ms[ceili(sorted_ms.size() * percent / 100.0) - 1]


static func mean_ms(samples: Array[float]) -> float:
	var total_usec := 0
	for ms in samples:
		total_usec += roundi(ms * 1000.0)
	return total_usec / (1000.0 * samples.size())


static func failures(sorted_ms: Array[float]) -> Array[String]:
	var issues: Array[String] = []
	if sorted_ms.size() < MIN_FRAMES:
		issues.append("only %d frames, need at least %d" % [sorted_ms.size(), MIN_FRAMES])
		return issues
	var mean := mean_ms(sorted_ms)
	var p95 := percentile(sorted_ms, 95)
	var p99 := percentile(sorted_ms, 99)
	if mean > FRAME_MS:
		issues.append("mean %.3f > %.2f ms" % [mean, FRAME_MS])
	if p95 > FRAME_MS:
		issues.append("p95 %.3f > %.2f ms" % [p95, FRAME_MS])
	if p99 > P99_MS:
		issues.append("p99 %.3f > %.2f ms" % [p99, P99_MS])
	if sorted_ms[-1] > STALL_MS:
		issues.append("worst %.3f > %.2f ms" % [sorted_ms[-1], STALL_MS])
	return issues


## Stop the test after the audio mixer has released its last active streams.
## This runs after measurement and level teardown, outside the timed window.
static func finish_audio(tree: SceneTree) -> void:
	Sfx.quiet()
	for player in Sfx.get_children():
		if player is AudioStreamPlayer or player is AudioStreamPlayer3D:
			player.stop()
	# Fixed-step headless tests may simulate 200 ms before the audio thread
	# has mixed even one buffer. Give it real time while pumping the tree.
	var deadline := Time.get_ticks_msec() + 200
	while Time.get_ticks_msec() < deadline:
		await tree.process_frame
