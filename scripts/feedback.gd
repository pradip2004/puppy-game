extends RefCounted
## "Send feedback": opens a pre-filled message with the game version, level and device.
##
## Where it goes - fill in ONE of these (WhatsApp wins, then email, otherwise a GitHub issue):
const WHATSAPP_NUMBER := ""      # international format without + or spaces, e.g. "919876543210"
const EMAIL := ""                # e.g. "you@example.com"
const GITHUB_REPO := "pradip2004/puppy-game"


static func message() -> String:
	var device := "%s, %s %s" % [OS.get_model_name(), OS.get_name(), OS.get_version()]
	return ("Puppy Queens v%s - level %d\nDevice: %s\n\n"
		+ "What I liked:\n\n"
		+ "What was confusing or too hard:\n\n"
		+ "Bug (what happened / which level):\n") % [Updater.current_version(), GameState.level, device]


static func open() -> void:
	var title := "Feedback: Puppy Queens v%s" % Updater.current_version()
	var body := message()
	var url := ""
	if WHATSAPP_NUMBER != "":
		url = "https://wa.me/%s?text=%s" % [WHATSAPP_NUMBER, body.uri_encode()]
	elif EMAIL != "":
		url = "mailto:%s?subject=%s&body=%s" % [EMAIL, title.uri_encode(), body.uri_encode()]
	else:
		url = "https://github.com/%s/issues/new?title=%s&body=%s" % [GITHUB_REPO, title.uri_encode(), body.uri_encode()]
	OS.shell_open(url)
