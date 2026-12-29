extends RefCounted

# Same neutral duel, static rail position, full HUD, no fixed FPS or AI.
# Ignore warm-up frames after every switch. Compare both orders.
var passes := [false,true,true,false]
var id := 0
var count := 0
var prev := 0
var sample := [[],[]]
var fast_scale := 1.0
var test_scale := 0.0

func start(host):
	host.training = true
	host._start()
	host.stage.set_process(false)
	host.duel.fighters[0].x = -1.37
	host.duel.fighters[1].x = 1.37
	host._camera(0,true)
	host._sync()
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	print("BENCH ",OS.get_processor_name()," / ",RenderingServer.get_video_adapter_name()," / ",RenderingServer.get_video_adapter_api_version()," size=",DisplayServer.window_get_size()," vsync=",DisplayServer.window_get_vsync_mode())
	if test_scale>0: fast_scale = test_scale
	host.set_fast(passes[0],fast_scale)

func sample_frame(host):
	var now := Time.get_ticks_usec()
	var fast: bool = passes[id]
	count += 1
	if count>40: sample[int(fast)].append(float(now-prev)*0.001)
	prev = now
	if count<190: return
	print("PASS ",id," fast=",fast," scale=",host.get_viewport().scaling_3d_scale," msaa=",host.get_viewport().msaa_3d," shadow=",host.stage.get_node("Sun").shadow_enabled)
	count = 0
	id += 1
	if id<passes.size():
		host.set_fast(passes[id],fast_scale)
		return
	for i in 2:
		var data: Array = sample[i]
		data.sort()
		var total := 0.0
		var slow := 0
		for x in data:
			total += x
			if x>16.667: slow += 1
		print("SUMMARY fast=%s n=%d avg=%.3fms median=%.3fms p95=%.3fms fps=%.2f over16.67=%d" % [i==1,data.size(),total/data.size(),data[150],data[284],1000*data.size()/total,slow])
	host.get_tree().quit()
