class_name Look
## The camera's idea of the place: tone, fog, occlusion, bounce.


static func environment(o := {}) -> WorldEnvironment:
	var compat := RenderingServer.get_current_rendering_method() == "gl_compatibility"
	var we := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = o.get("sky", Color("05070a"))
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = o.get("ambient", Color("9fb0c4"))
	e.ambient_light_energy = o.get("ambient_energy", 0.16) * (2.2 if compat else 1.0)
	e.reflected_light_source = Environment.REFLECTION_SOURCE_BG
	e.tonemap_mode = Environment.TONE_MAPPER_AGX
	e.tonemap_exposure = o.get("exposure", 1.15)
	e.tonemap_agx_contrast = o.get("contrast", 1.35)
	if not compat:
		e.ssao_enabled = true
		e.ssao_radius = 1.2
		e.ssao_intensity = 2.4
		e.ssao_power = 1.6
		e.ssao_light_affect = 0.15
		e.ssil_enabled = true
		e.ssil_radius = 6.0
		e.ssil_intensity = 1.3
		e.ssr_enabled = true
		e.ssr_max_steps = 72
		e.ssr_fade_in = 0.15
		e.ssr_fade_out = 2.0
		e.sdfgi_enabled = o.get("gi", true)
		e.sdfgi_use_occlusion = true
		e.sdfgi_read_sky_light = false
		e.sdfgi_bounce_feedback = 0.45
		e.sdfgi_cascades = 4
		e.sdfgi_min_cell_size = 0.15
		e.sdfgi_energy = o.get("gi_energy", 1.5)
		e.sdfgi_y_scale = Environment.SDFGI_Y_SCALE_75_PERCENT
		e.volumetric_fog_enabled = true
		e.volumetric_fog_density = o.get("fog", 0.012)
		e.volumetric_fog_albedo = o.get("fog_color", Color("cfd6de"))
		e.volumetric_fog_length = o.get("fog_length", 48.0)
		e.volumetric_fog_anisotropy = 0.35
		e.volumetric_fog_gi_inject = 0.5
	else:
		e.fog_enabled = true
		e.fog_mode = Environment.FOG_MODE_EXPONENTIAL
		e.fog_light_color = o.get("fog_color", Color("cfd6de")) * 0.25
		e.fog_density = o.get("fog", 0.012) * 0.6
	e.glow_enabled = (Game.settings.quality >= 2) if compat else true
	e.glow_normalized = false
	e.glow_intensity = 0.55
	e.glow_strength = 0.95
	e.glow_bloom = 0.03
	e.glow_hdr_threshold = 1.1
	e.glow_blend_mode = Environment.GLOW_BLEND_MODE_SCREEN
	e.adjustment_enabled = true
	e.adjustment_saturation = o.get("saturation", 1.06)
	e.adjustment_contrast = 1.03
	we.environment = e
	return we
