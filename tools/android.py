import subprocess
import shutil


ADB = shutil.which("adb") or "/usr/local/bin/adb"


def run_adb(args, timeout=10):
    try:
        result = subprocess.run(
            [ADB] + args,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )

        if result.returncode != 0:
            return False, result.stderr.strip()

        return True, result.stdout.strip()

    except subprocess.TimeoutExpired:
        return False, "ADB command timed out."

    except Exception as e:
        return False, str(e)


def is_connected():
    ok, output = run_adb(["devices"])

    if not ok:
        return False

    for line in output.splitlines()[1:]:
        parts = line.split()

        if len(parts) >= 2 and parts[1] == "device":
            return True

    return False


def device_info():
    if not is_connected():
        return "Your Android phone is not connected."

    ok, model = run_adb([
        "shell",
        "getprop",
        "ro.product.model",
    ])

    if not ok:
        return "I couldn't identify the Android phone."

    ok, version = run_adb([
        "shell",
        "getprop",
        "ro.build.version.release",
    ])

    if not ok:
        version = "unknown"

    return f"Android phone connected: {model}, Android {version}."


def open_app(package_name):
    if not is_connected():
        return "Your Android phone is not connected."

    ok, output = run_adb([
        "shell",
        "monkey",
        "-p",
        package_name,
        "1",
    ])

    if ok:
        return f"Opening {package_name} on your phone."

    return f"I couldn't open {package_name} on your phone."


def home():
    if not is_connected():
        return "Your Android phone is not connected."

    ok, _ = run_adb([
        "shell",
        "input",
        "keyevent",
        "KEYCODE_HOME",
    ])

    if ok:
        return "Going to your phone's home screen."

    return "I couldn't go to the phone's home screen."


def back():
    if not is_connected():
        return "Your Android phone is not connected."

    ok, _ = run_adb([
        "shell",
        "input",
        "keyevent",
        "KEYCODE_BACK",
    ])

    if ok:
        return "Going back on your phone."

    return "I couldn't go back on your phone."


def recent_apps():
    if not is_connected():
        return "Your Android phone is not connected."

    ok, _ = run_adb([
        "shell",
        "input",
        "keyevent",
        "KEYCODE_APP_SWITCH",
    ])

    if ok:
        return "Opening recent apps on your phone."

    return "I couldn't open recent apps."


def lock():
    if not is_connected():
        return "Your Android phone is not connected."

    ok, _ = run_adb([
        "shell",
        "input",
        "keyevent",
        "KEYCODE_POWER",
    ])

    if ok:
        return "Locking your phone."

    return "I couldn't lock your phone."


def wake():
    if not is_connected():
        return "Your Android phone is not connected."

    ok, _ = run_adb([
        "shell",
        "input",
        "keyevent",
        "KEYCODE_WAKEUP",
    ])

    if ok:
        return "Waking your phone."

    return "I couldn't wake your phone."
