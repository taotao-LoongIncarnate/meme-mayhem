extends RefCounted
## One BO3, indexed by the receiver's seat. Never retain fighters or event arrays.
const NAMES := {
	"throw":"近投", "sweep":"扫腿", "air":"跳攻", "light":"轻击",
	"heavy":"重击", "upper":"上挑", "rush":"突进", "break":"推掌",
	"slide":"滑盘", "recall":"撤盘", "rise":"蒸汽", "evade":"闪反",
	"counter":"防反", "seal":"存招快击", "release":"揭盖", "ninth":"第九击",
	"super":"大招",
}
var counts := [{}, {}]
var recoveries := [0, 0]

func reset() -> void:
	for i in 2:
		counts[i].clear()
		recoveries[i] = 0

func observe(event: Dictionary) -> void:
	# Only the first impact of a super has an attack ID. Block, tech, chip
	# and automatic follow-up hits cannot create another observation.
	if event.get("kind") != "hit": return
	var attack = event.get("attack")
	var seat = event.get("i")
	if seat not in [0, 1] or not NAMES.has(attack): return
	var hits: Dictionary = counts[seat]
	hits[attack] = hits.get(attack, 0) + 1
	if event.get("punish", false): recoveries[seat] += 1

func advice(winner: int, cpu: bool, seats: Array) -> Array:
	if winner not in [0, 1] or (cpu and winner == 0): return []
	var seat := 1 - winner
	var hits: Dictionary = counts[seat]
	var total := 0
	var peak := 0
	var focus := ""
	for attack in hits:
		var n: int = hits[attack]
		total += n
		if n > peak:
			peak = n
			focus = attack
		elif n == peak:
			focus = ""
	# Recovery is a separate, overlapping fact. It doesn't imply a blocked move.
	if recoveries[seat] > peak:
		peak = recoveries[seat]
		focus = "recovery"
	if focus == "" or peak < 2 or peak * 3 < total: return []
	var fact := "收招时被打中" if focus == "recovery" else "被%s命中" % NAMES[focus]
	var title := "%dP  ·  本场%s %d 次" % [seat + 1, fact, peak]
	var pad: bool = seats.size() > seat and seats[seat] >= 0
	var guard := "I" if seat == 0 else "5"
	var low := "S＋I" if seat == 0 else "↓＋5"
	var jump := "W" if seat == 0 else "↑"
	var light := "J" if seat == 0 else "1"
	if pad:
		guard += "（手柄 B）"
		low += "（手柄 ↓＋B）"
		jump += "（手柄 ↑）"
		light += "（手柄 A）"
	var tip := "对手出招前按住 %s 防御" % guard
	match focus:
		"throw": tip = "对手贴身时按 %s 提前跳开" % jump
		"sweep": tip = "按住 %s 蹲防扫腿" % low
		"air": tip = "松开方向，按住 %s 站防跳攻" % guard
		"recovery": tip = "用 %s 轻击试探，被挡就停" % light
		"slide", "recall": tip = "按住 %s 防御，回盘时别松" % guard
		"ninth": tip = "看到 8/9，按住 %s 防第九击" % guard
		"light", "heavy", "upper", "seal": tip = "对手靠近时按住 %s 防御" % guard
	return [title, tip]
