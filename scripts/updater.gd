extends Node
## Autoload "Updater": on start-up asks GitHub for the latest release of the game and, if it is
## newer than this build, emits update_available. The home screen then offers "Update now",
## which opens the new APK download; Android then asks the player to install it over the old one
## (same signing key = progress is kept).
##
## Releases are created by tools/release.py (tag vX.Y.Z with PuppyQueens.apk attached).

signal update_available(version: String, apk_url: String, notes: String)

const REPO := "pradip2004/puppy-game"
const API := "https://api.github.com/repos/%s/releases/latest" % REPO

var latest_version := ""
var apk_url := ""
var notes := ""
var dismissed := false
var _http: HTTPRequest


func current_version() -> String:
	return str(ProjectSettings.get_setting("application/config/version", "0.0.0"))


func _ready() -> void:
	# Only phones install APKs; on PC you can force a check with `-- --check-updates`.
	if OS.has_feature("android") or "--check-updates" in OS.get_cmdline_user_args():
		check()


func check() -> void:
	if _http:
		return
	_http = HTTPRequest.new()
	_http.timeout = 10.0
	add_child(_http)
	_http.request_completed.connect(_on_done)
	var headers := PackedStringArray(["Accept: application/vnd.github+json", "User-Agent: PuppyQueens-Updater"])
	if _http.request(API, headers) != OK:
		_cleanup()


func _on_done(result: int, code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	_cleanup()
	if result != HTTPRequest.RESULT_SUCCESS or code != 200:
		print("Updater: no release info (result %d, http %d)" % [result, code])
		return
	var data = JSON.parse_string(body.get_string_from_utf8())
	if not (data is Dictionary):
		return
	var tag := str(data.get("tag_name", ""))
	var url := ""
	for a in data.get("assets", []):
		if str(a.get("name", "")).ends_with(".apk"):
			url = str(a.get("browser_download_url", ""))
			break
	print("Updater: installed %s, latest %s" % [current_version(), tag])
	if url == "" or not is_newer(tag, current_version()):
		return
	latest_version = tag.trim_prefix("v")
	apk_url = url
	notes = str(data.get("body", "")).strip_edges()
	update_available.emit(latest_version, apk_url, notes)


func _cleanup() -> void:
	if _http:
		_http.queue_free()
		_http = null


func has_update() -> bool:
	return apk_url != "" and not dismissed


func open_download() -> void:
	if apk_url != "":
		OS.shell_open(apk_url)


static func parse(v: String) -> Array:
	var parts: Array = []
	for p in v.strip_edges().trim_prefix("v").split("."):
		parts.append(int(p))
	while parts.size() < 3:
		parts.append(0)
	return parts


static func is_newer(a: String, b: String) -> bool:
	var pa := parse(a)
	var pb := parse(b)
	for i in 3:
		if pa[i] != pb[i]:
			return pa[i] > pb[i]
	return false
