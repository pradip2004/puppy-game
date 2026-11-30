"""One-command release: bump version -> run tests -> build signed APK -> commit, tag, push -> GitHub Release.

  python tools/release.py 1.1.0 --notes "New levels and a dancing pup!"
  python tools/release.py 1.1.0 --notes-file notes.md
  python tools/release.py 1.1.0 --dry-run          # everything except commit/push/release

Players' games check https://github.com/pradip2004/puppy-game/releases/latest on start-up and
offer the new APK (see scripts/updater.gd).

Signing: every release MUST be signed with the same key or Android refuses the update.
The key is read from env vars (never committed):
  PUPPY_KEYSTORE        default: %APPDATA%/Godot/keystores/debug.keystore
  PUPPY_KEYSTORE_USER   default: androiddebugkey
  PUPPY_KEYSTORE_PASS   default: android
"""
import argparse
import glob
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
GODOT = os.environ.get("GODOT", r"C:\Users\pradi\Documents\Godot_v4.7.2-stable_win64.exe\Godot_v4.7.2-stable_win64_console.exe")
GH = shutil.which("gh") or r"C:\Program Files\GitHub CLI\gh.exe"
SDK = os.environ.get("ANDROID_HOME", os.path.join(os.environ["LOCALAPPDATA"], "Android", "Sdk"))
APK = os.path.join(ROOT, "build", "PuppyQueens.apk")
SAVE = os.path.join(os.environ["APPDATA"], "Godot", "app_userdata", "Puppy Queens", "save.cfg")


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def tag_exists(tag):
    return subprocess.run(["git", "tag", "-l", tag], cwd=ROOT, capture_output=True, text=True).stdout.strip() != ""


def run(cmd, **kw):
    print("  $", " ".join(cmd) if isinstance(cmd, list) else cmd)
    return subprocess.run(cmd, cwd=ROOT, check=True, **kw)


def current_version():
    s = open(os.path.join(ROOT, "project.godot"), encoding="utf-8").read()
    return re.search(r'config/version="([^"]+)"', s).group(1)


def vtuple(v):
    p = [int(x) for x in v.split(".")]
    return tuple(p + [0] * (3 - len(p)))


def set_version(v):
    major, minor, patch = vtuple(v)
    code = major * 10000 + minor * 100 + patch
    p = os.path.join(ROOT, "project.godot")
    s = open(p, encoding="utf-8").read()
    s = re.sub(r'config/version="[^"]*"', 'config/version="%s"' % v, s)
    open(p, "w", encoding="utf-8").write(s)
    p = os.path.join(ROOT, "export_presets.cfg")
    s = open(p, encoding="utf-8").read()
    s = re.sub(r"version/code=\d+", "version/code=%d" % code, s)
    s = re.sub(r'version/name="[^"]*"', 'version/name="%s"' % v, s)
    open(p, "w", encoding="utf-8").write(s)
    return code


def run_tests():
    backup = SAVE + ".release-bak"
    if os.path.exists(SAVE):
        shutil.copy2(SAVE, backup)
    try:
        out = subprocess.run([GODOT, "--headless", "--path", ROOT, "--", "--test"], cwd=ROOT,
                             capture_output=True, text=True, timeout=300).stdout
    finally:
        if os.path.exists(backup):
            shutil.move(backup, SAVE)
    for line in out.splitlines():
        if line.startswith(("TEST", "level ", "power", "lose", "starter")):
            print("   ", line)
    if "TEST PASS" not in out:
        sys.exit("Tests failed - release aborted.")


def build_apk():
    env = dict(os.environ)
    env["GODOT_ANDROID_KEYSTORE_RELEASE_PATH"] = os.environ.get(
        "PUPPY_KEYSTORE", os.path.join(os.environ["APPDATA"], "Godot", "keystores", "debug.keystore"))
    env["GODOT_ANDROID_KEYSTORE_RELEASE_USER"] = os.environ.get("PUPPY_KEYSTORE_USER", "androiddebugkey")
    env["GODOT_ANDROID_KEYSTORE_RELEASE_PASSWORD"] = os.environ.get("PUPPY_KEYSTORE_PASS", "android")
    os.makedirs(os.path.dirname(APK), exist_ok=True)
    if os.path.exists(APK):
        os.remove(APK)
    subprocess.run([GODOT, "--headless", "--path", ROOT, "--import"], cwd=ROOT, capture_output=True)
    r = subprocess.run([GODOT, "--headless", "--path", ROOT, "--export-release", "Android", APK],
                       cwd=ROOT, env=env, capture_output=True, text=True)
    if not os.path.exists(APK):
        print(r.stdout[-3000:], r.stderr[-3000:])
        sys.exit("APK export failed (check Editor Settings > Export > Android: Java SDK path).")
    tools = sorted(glob.glob(os.path.join(SDK, "build-tools", "*")))
    signer = os.path.join(tools[-1], "apksigner.bat")
    subprocess.run([signer, "verify", APK], check=True)
    print("   APK ok: %.1f MB, signature verified" % (os.path.getsize(APK) / 1e6))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("version", help="new version, e.g. 1.1.0")
    ap.add_argument("--notes", default="")
    ap.add_argument("--notes-file")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    old = current_version()
    if not re.fullmatch(r"\d+\.\d+\.\d+", a.version):
        sys.exit("version must look like 1.2.3")
    tag = "v" + a.version
    # the same version is allowed for a dry run, or to finish a release that failed before tagging
    if vtuple(a.version) < vtuple(old) or (a.version == old and not a.dry_run and tag_exists(tag)):
        sys.exit("new version %s must be higher than current %s" % (a.version, old))
    notes = open(a.notes_file, encoding="utf-8").read() if a.notes_file else a.notes

    print("1/4 version %s -> %s" % (old, a.version))
    code = set_version(a.version)
    print("    versionCode %d" % code)
    print("2/4 tests")
    run_tests()
    print("3/4 build signed APK")
    build_apk()
    if a.dry_run:
        print("dry run: skipping commit/push/release")
        return
    print("4/4 commit, tag, push, GitHub Release")
    run(["git", "add", "-A"])
    msg = "Release %s\n\n%s\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" % (tag, notes.strip())
    run(["git", "commit", "-m", msg])
    run(["git", "tag", "-a", tag, "-m", "Puppy Queens %s" % tag])
    run(["git", "push", "origin", "HEAD", "--follow-tags"])
    run([GH, "release", "create", tag, APK, "--title", "Puppy Queens %s" % tag,
         "--notes", notes or "Update %s" % tag, "--latest"])
    print("Released %s - players will be offered it next time they open the game." % tag)


if __name__ == "__main__":
    main()
