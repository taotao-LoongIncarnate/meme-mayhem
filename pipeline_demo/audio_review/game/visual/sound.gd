extends Node

# Short, original impact/noise transients. All samples prepared once on launch.
var voices: Array[AudioStreamPlayer] = []
var bank := {}
var cursor := 0
const RATE = 24000

func _ready():
	for i in 10:
		var voice := AudioStreamPlayer.new()
		add_child(voice)
		voices.append(voice)
	for key in ["hit","guard","swing","charge","land","cue","end","click","vow","jump"]:
		bank[key] = synth(key)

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

func play(key: String, force := 1.0):
	if AudioServer.get_driver_name() == "Dummy" or not bank.has(key): return
	var v := voices[cursor]
	cursor = (cursor+1)%voices.size()
	v.stream = bank[key]
	v.pitch_scale = clampf(1.21-0.22*force,0.72,1.25)
	v.volume_db = -14 if key in ["click","land","jump","swing"] else -7
	v.play()
