extends Node

# Short, original impact/noise transients. All samples prepared once on launch.
var voices: Array[AudioStreamPlayer] = []
var bank := {}
var cursor := 0
var _recent := {}
var _serial := {}
var _tick := 0
const QUIET = ["click","land","jump","swing"]
const IMPACT = ["hit","guard"]
const LEVELS = {"jab":-10.0, "hit":-8.5, "punish":-8.0, "guard":-8.0,
	"parry":-8.0, "latch":-10.0, "unlatch":-10.0, "bank":-10.0, "unseal":-10.0,
	"flurry":-11.0, "stored":-9.0, "ninth":-8.5, "seal":-9.0,
	"charge":-10.0, "cue":-11.0, "deny":-15.0, "end":-10.0}

const RATE = 24000

func _ready():
	for i in 10:
		var voice := AudioStreamPlayer.new()
		add_child(voice)
		voices.append(voice)
	for key in ["hit","guard","swing","charge","land","cue","end","click","vow","jump"]:
		bank[key] = synth(key)
	# Every layer is cut from the existing procedural bank; no runtime synthesis.
	_layer("jab",140, [["hit",0,1.28,.89], ["click",6,1.24,.18]])
	_layer("punish",260,[["hit",0,.94,.89], ["guard",22,1.11,.49]])
	_layer("parry",215,[["guard",0,.88,.86], ["click",40,1.16,.54]])
	_layer("latch",254,[["guard",0,.7,.65], ["vow",18,1.32,.65]])
	_layer("unlatch",150,[["click",0,.85,.8], ["swing",10,1.28,.8]])
	_layer("bank",175,[["vow",0,1.65,.61], ["click",31,1.1,.8]])
	_layer("unseal",164,[["swing",0,1.2,.9], ["click",58,.83,.66]])
	_layer("seal",248,[["hit",0,1.1,.84], ["click",46,1.1,.75]])
	_layer("flurry",89,[["hit",0,1.38,.84], ["swing",0,1.5,.25]])
	_layer("stored",260,[["hit",0,1.12,.8], ["bank",38,1.0,.91]])
	_layer("ninth",448,[["hit",0,.88,.85], ["end",64,1.06,.62]])
	_layer("deny",98,[["click",0,.64,.95], ["land",4,1.1,.44]])
	_layer("guard",186,[["guard",0,1.0,.96], ["land",10,1.3,.36]])

func synth(key: String) -> AudioStreamWAV:
	var rng := RandomNumberGenerator.new()
	rng.seed = key.hash()
	var length: float = {"hit":0.31,"guard":0.21,"swing":0.145,"charge":0.55,"land":0.13,"cue":0.18,"end":0.74,"click":0.07,"vow":0.34,"jump":0.17}[key]
	var n := int(length*RATE)
	var bytes := PackedByteArray()
	bytes.resize(n*2)
	var low := 0.0
	var mid := 0.0
	for i in n:
		var t := i/float(RATE)
		var u := t/length
		var noise := rng.randf_range(-1.0,1.0)
		low += 0.078*(noise-low)
		mid += 0.38*(noise-mid)
		var out := 0.0
		match key:
			"hit","end":
				var k := t * (0.5 if key == "end" else 1.0)
				out = sin(TAU*(51*k+2.62*(1-exp(-k*58))))*exp(-k*15)*0.93
				out += (noise*0.72*exp(-k*151)+mid*exp(-k*32)+low*exp(-k*12))
				if k > 0.031: out += mid*0.61*exp(-(k-0.031)*67)
			"guard","click":
				out = (sin(5031*t)*0.32+sin(8347*t)*0.22+noise*0.38)*exp(-u*6)
				out += mid*exp(-u*13)
			"swing","jump":
				out = (mid-low)*sin(PI*u)*0.91 + low*sin(PI*u)*1.3
			"land": out = (low*1.61+mid*0.32)*exp(-5*u)
			_: out = (low*1.6+sin(TAU*(78*t+155*t*t))*0.37+noise*0.13)*sin(PI*pow(u,0.39))
		bytes.encode_s16(2*i,int(27000*tanh(out)*minf(1,t*1300)*(1-smoothstep(0.82,1,u))))
	var wav := AudioStreamWAV.new()
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = RATE
	wav.data = bytes
	return wav

func _layer(key: String, ms: int, layers: Array):
	var n := int(RATE*ms/1000.0)
	var mix := PackedFloat32Array()
	mix.resize(n)
	for layer in layers:
		var src: PackedByteArray = bank[layer[0]].data
		var offset := int(layer[1]*RATE/1000.0)
		var rate: float = layer[2]
		var gain: float = layer[3]
		var smooth := 0.0
		for i in range(offset,n):
			var k := (i-offset)*rate
			var j := int(k)
			if j*2+3 >= src.size(): break
			var v := lerpf(src.decode_s16(j*2),src.decode_s16(j*2+2),k-j)
			smooth += .64*(v-smooth)
			mix[i] += gain*smooth
	var bytes := PackedByteArray()
	bytes.resize(n*2)
	for i in n:
		var env := smoothstep(0,20,i)*(1.0-smoothstep(n*.64,n-1,i))
		bytes.encode_s16(i*2,int(clampf(mix[i]*env,-30000,30000)))
	var wav := AudioStreamWAV.new()
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = RATE
	wav.data = bytes
	bank[key] = wav

func _key(e: Dictionary) -> String:
	var action: String = e.get("attack","")
	var move: String = e.get("move","")
	var text: String = e.get("text","")
	match e.kind:
		"hit":
			if action=="ninth" or text=="是故意的！": return "ninth"
			if e.get("punish",false) or text=="惩罚": return "punish"
			if text=="第九击已留": return "stored"
			if action=="seal": return "seal"
			# Duel._continue_super emits no attack field for follow-up hits.
			if (action=="super" and e.power<1.0) or (action=="" and is_equal_approx(e.power,.88)): return "flurry"
			if action=="light": return "jab"
		"guard":
			if move=="counter" or text=="抓到了！": return "parry"
		"vow":
			if move=="bank": return "bank"
			if move=="vow": return "latch"
		"cue":
			if e.has("reason"): return "deny"
			if text.begins_with("反悔"): return "unlatch"
			if move in ["ninth","release"]: return "unseal"
	return e.kind

func _voice(key: String, force: float, trim := 0.0) -> Array:
	if not bank.has(key): return []
	var pitch := clampf(1.21-.22*force,.72,1.25)
	var level: float = LEVELS.get(key,-14.0 if key in QUIET else -9.0)
	if key in ["hit","jab","guard","swing","flurry","click","deny"]:
		var serial: int = _serial.get(key,0)
		var spread: float = [1.0,.953,1.034,.983][serial%4]
		pitch *= spread
		_serial[key] = serial+1
	return [key,pitch,level+trim]

func route(events: Array) -> Array:
	_tick += 1
	var result := []
	var impacts := 0
	var ending := false
	var swings := 0
	for e in events:
		if e.kind in IMPACT: impacts += 1
		if e.kind=="end": ending=true
		if e.kind=="swing": swings+=1
	for e in events:
		var key := _key(e)
		if key=="deny":
			var reason: String = e.reason
			if _tick - int(_recent.get(reason,-100)) < 13:
				result.append([])
				continue
			_recent[reason] = _tick
		var trim := 0.0
		if e.kind=="swing" and (impacts or swings>1): trim -= 5.0
		if e.kind in IMPACT and impacts>1: trim -= 5.0
		if ending and e.kind!="end": trim -= 3.0
		result.append(_voice(key,e.power,trim))
	return result

func _silent() -> bool:
	return AudioServer.is_bus_mute(0) or AudioServer.get_bus_volume_db(0)<=-79.99

func _send(params: Array):
	if params.is_empty() or AudioServer.get_driver_name()=="Dummy" or _silent(): return
	for n in voices.size():
		if not voices[cursor].playing: break
		cursor = (cursor+1)%voices.size()
	var v := voices[cursor]
	cursor = (cursor+1)%voices.size()
	v.stream = bank[params[0]]
	v.pitch_scale = params[1]
	v.volume_db = params[2]
	v.play()

func play(key: String, force := 1.0):
	_send(_voice(key,force))

func play_events(events: Array):
	if events.is_empty():
		_tick += 1
		return
	for params in route(events): _send(params)

func clear_fight(include_menu := false):
	# Keep menu navigation responsive during resets. Never resume old impacts.
	for v in voices:
		if include_menu or v.stream != bank.get("click"): v.stop()
	_recent.clear()
	_serial.clear()
	_tick = 0
