extends RefCounted
## Only explicit saves touch disk. Callers may pass an isolated absolute test path.

const PATH := "user://night_market_options.json"
const VERSION := 1
const MAX_BYTES := 4096
const DEFAULTS := {
	"volume": 100, "muted": false, "fast": true,
	"fullscreen": false, "shake": 100, "reduce_flash": false,
}


static func defaults() -> Dictionary:
	return DEFAULTS.duplicate()


static func sanitize(raw: Dictionary) -> Dictionary:
	var clean := defaults()
	for key in DEFAULTS:
		var v: Variant = raw.get(key)
		if DEFAULTS[key] is bool:
			if v is bool:
				clean[key] = v
		elif (v is int or v is float) and is_finite(float(v)):
			clean[key] = roundi(clampf(float(v), 0.0, 100.0))
	return clean


static func _read(path: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {}
	var file := FileAccess.open(path, FileAccess.READ)
	if not file:
		return {}
	var length := file.get_length()
	if length < 2 or length > MAX_BYTES:
		return {}
	var bytes := file.get_buffer(length)
	file.close()
	# Our schema has only ASCII keys, numbers and booleans. Reject damaged
	# bytes before decoding, so corrupted files don't emit parser warnings.
	for b in bytes:
		if b > 127 or b == 0:
			return {}
	var json := JSON.new()
	if json.parse(bytes.get_string_from_ascii()) != OK or not json.data is Dictionary:
		return {}
	var data: Dictionary = json.data
	var version: Variant = data.get("version")
	if not (version is float or version is int) or version != VERSION:
		return {}
	if not data.get("settings") is Dictionary:
		return {}
	return sanitize(data.settings)


static func read_saved(path := PATH) -> Dictionary:
	var data := _read(path)
	if not data.is_empty():
		return data
	# A failed replacement can leave only the backup. Do not write on load.
	if not FileAccess.file_exists(path):
		data = _read(path + ".bak")
	return data


static func load_settings(path := PATH) -> Dictionary:
	var data := read_saved(path)
	return defaults() if data.is_empty() else data


static func save_settings(values: Dictionary, path := PATH) -> Error:
	var dest := ProjectSettings.globalize_path(path)
	var temp := dest + ".tmp"
	var backup := dest + ".bak"
	var clean := sanitize(values)
	if DirAccess.dir_exists_absolute(dest):
		return ERR_FILE_CANT_WRITE
	var file := FileAccess.open(temp, FileAccess.WRITE)
	if not file:
		return FileAccess.get_open_error()
	var body := JSON.stringify({"version": VERSION, "settings": clean})
	file.store_string(body)
	file.flush()
	var status := file.get_error()
	file.close()
	if status != OK or _read(temp) != clean:
		DirAccess.remove_absolute(temp)
		return ERR_FILE_CANT_WRITE
	var replacing := FileAccess.file_exists(dest)
	if replacing:
		status = DirAccess.rename_absolute(dest, backup)
		if status != OK:
			DirAccess.remove_absolute(temp)
			return status
	status = DirAccess.rename_absolute(temp, dest)
	if status != OK:
		if replacing:
			DirAccess.rename_absolute(backup, dest)
		DirAccess.remove_absolute(temp)
		return status
	if FileAccess.file_exists(backup):
		DirAccess.remove_absolute(backup)
	return OK
