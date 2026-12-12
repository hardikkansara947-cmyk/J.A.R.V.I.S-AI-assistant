import re
import subprocess
import time

from tools.android_wifi import send_android_command


# ============================================================
# JARVIS ACTIONS
# ============================================================

PHONE_APPS = {
    "whatsapp": "com.whatsapp",
    "instagram": "com.instagram.android",
    "youtube": "com.google.android.youtube",
    "chrome": "com.android.chrome",
    "gmail": "com.google.android.gm",
    "maps": "com.google.android.apps.maps",
    "google maps": "com.google.android.apps.maps",
}

SECURE_FOLDER_APPS = {
    "instagram": "com.instagram.android",
    "snapchat": "com.snapchat.android",
    "discord": "com.discord",
    "telegram": "org.telegram.messenger",
}

SECURE_FOLDER_PACKAGE = "com.samsung.knox.securefolder"
SECURE_FOLDER_SWITCHER = (
    "com.samsung.knox.securefolder/"
    ".switcher.SecureFolderShortcutActivity"
)


# ============================================================
# HELPERS
# ============================================================

def run_adb(*args):
    """
    Run an ADB command and return:
        (success, stdout, stderr)
    """
    try:
        result = subprocess.run(
            ["/opt/platform-tools/adb", *args],
            capture_output=True,
            text=True,
            timeout=15,
        )

        return (
            result.returncode == 0,
            result.stdout.strip(),
            result.stderr.strip(),
        )

    except Exception as e:
        return False, "", str(e)


def open_secure_folder():
    """
    Open Samsung Secure Folder through Samsung's exported
    Secure Folder switcher activity.

    Returns:
        (success, message)
    """

    success, stdout, stderr = run_adb(
        "shell",
        "am",
        "start",
        "-n",
        SECURE_FOLDER_SWITCHER,
    )

    if success:
        return True, "Secure Folder opened."

    error = stderr or stdout or "Unknown ADB error."
    return False, f"Could not open Secure Folder: {error}"


def get_current_activity():
    """
    Get the currently resumed Android activity.
    """

    success, stdout, stderr = run_adb(
        "shell",
        "dumpsys",
        "activity",
        "activities",
    )

    if not success:
        return ""

    match = re.search(
        r"(?:topResumedActivity|ResumedActivity)=ActivityRecord\{.*?\s"
        r"(u\d+\s+[^ ]+)",
        stdout,
    )

    if match:
        return match.group(1)

    return ""


def is_secure_folder_app_running(package_name):
    """
    Check whether the requested package is currently running
    inside Secure Folder user 151.
    """

    success, stdout, stderr = run_adb(
        "shell",
        "dumpsys",
        "activity",
        "activities",
    )

    if not success:
        return False

    pattern = rf"u151\s+{re.escape(package_name)}/"

    return re.search(pattern, stdout) is not None


def launch_secure_folder_app(package_name, app_name):
    """
    Launch an app that exists inside Samsung Secure Folder.

    Samsung blocks:
        am start --user 151 ...

    from the ADB shell.

    Therefore we first enter Secure Folder through Samsung's
    exported switcher activity.

    The Secure Folder launcher then owns the app-selection
    context.
    """

    # --------------------------------------------------------
    # Step 1: enter Secure Folder
    # --------------------------------------------------------

    success, message = open_secure_folder()

    if not success:
        return False, message

    # Give Samsung's Secure Folder launcher a moment to become
    # active.
    time.sleep(1.0)

    # --------------------------------------------------------
    # Step 2: try the package normally
    #
    # IMPORTANT:
    # We intentionally do NOT use --user 151 because Samsung
    # blocks the shell from accessing that profile directly.
    # --------------------------------------------------------

    success, stdout, stderr = run_adb(
        "shell",
        "monkey",
        "-p",
        package_name,
        "1",
    )

    if success:
        time.sleep(1.0)

        if is_secure_folder_app_running(package_name):
            return True, f"Opened {app_name} in Secure Folder."

    # --------------------------------------------------------
    # The package may have launched in the normal profile.
    # Don't falsely report success as a Secure Folder launch.
    # --------------------------------------------------------

    if is_secure_folder_app_running(package_name):
        return True, f"Opened {app_name} in Secure Folder."

    error = stderr or stdout or "Samsung did not expose the app to ADB."

    return (
        False,
        f"I opened Secure Folder, but I couldn't launch {app_name} "
        f"inside it. Samsung blocked the app launch: {error}",
    )


# ============================================================
# SECURE FOLDER COMMANDS
# ============================================================

def handle_secure_folder_command(command):
    """
    Handle commands such as:

        open instagram in secure folder
        open snapchat in secure folder
        launch discord in secure folder
        start telegram in secure folder
    """

    normalized = command.lower().strip()

    patterns = [
        r"^open (.+?) in secure folder$",
        r"^open (.+?) inside secure folder$",
        r"^launch (.+?) in secure folder$",
        r"^launch (.+?) inside secure folder$",
        r"^start (.+?) in secure folder$",
        r"^start (.+?) inside secure folder$",
    ]

    app_name = None

    for pattern in patterns:
        match = re.match(pattern, normalized)

        if match:
            app_name = match.group(1).strip()
            break

    if not app_name:
        return False, None

    # Normalize common wording.
    app_name = app_name.replace("the ", "", 1).strip()

    if app_name not in SECURE_FOLDER_APPS:
        return (
            True,
            f"I don't have a Secure Folder action configured for "
            f"{app_name}.",
        )

    package_name = SECURE_FOLDER_APPS[app_name]

    success, response = launch_secure_folder_app(
        package_name,
        app_name.capitalize(),
    )

    return True, response


# ============================================================
# NORMAL PHONE COMMANDS
# ============================================================

def handle_phone_command(command):
    """
    Handle normal phone commands such as:

        open Instagram on my phone
        launch WhatsApp on phone
        start YouTube on my android
    """

    normalized = command.lower().strip()

    patterns = [
        r"^open (.+?) on my phone$",
        r"^open (.+?) on phone$",
        r"^open (.+?) on my android$",
        r"^open (.+?) on android$",
        r"^launch (.+?) on my phone$",
        r"^launch (.+?) on phone$",
        r"^start (.+?) on my phone$",
        r"^start (.+?) on phone$",
    ]

    app_name = None

    for pattern in patterns:
        match = re.match(pattern, normalized)

        if match:
            app_name = match.group(1).strip()
            break

    if not app_name:
        return False, None

    app_name = app_name.replace("the ", "", 1).strip()

    if app_name not in PHONE_APPS:
        return (
            True,
            f"I don't have a phone action configured for {app_name}.",
        )

    package_name = PHONE_APPS[app_name]

    try:
        response = send_android_command(
            "open_app",
            target="android",
            params={
                "app_name": app_name,
                "package": package_name,
            },
        )

        if not response:
            return (
                True,
                f"I couldn't open {app_name} on your phone because there was no response.",
            )

        success = response.get("success", False)
        result = response.get("result", {})

        if success and result.get("success", False):
            message = result.get(
                "message",
                f"Opening {app_name.capitalize()} on your phone."
            )
            return True, message

        message = result.get(
            "message",
            f"I couldn't open {app_name} on your phone."
        )

        return True, message

    except Exception as e:
        return (
            True,
            f"I couldn't open {app_name} on your phone: {e}",
        )


# ============================================================
# SECURE FOLDER ITSELF
# ============================================================

def handle_secure_folder_open_command(command):
    """
    Handle:

        open secure folder
        launch secure folder
        start secure folder
    """

    normalized = command.lower().strip()

    patterns = [
        r"^open secure folder$",
        r"^launch secure folder$",
        r"^start secure folder$",
    ]

    for pattern in patterns:
        if re.match(pattern, normalized):
            success, response = open_secure_folder()

            return True, (
                response
                if success
                else response
            )

    return False, None


# ============================================================
# MAIN ACTION ROUTER
# ============================================================

def handle_command(command):
    """
    Main action router used by voice_jarvis.py.

    Returns:

        (handled, response)

    If handled == True:
        voice_jarvis.py speaks the response.

    If handled == False:
        the command is passed to the local LLM.
    """

    if not command:
        return False, None

    command = command.strip()

    # --------------------------------------------------------
    # 1. Secure Folder app commands
    #
    # MUST come before normal phone commands.
    # --------------------------------------------------------

    handled, response = handle_secure_folder_command(command)

    if handled:
        return True, response

    # --------------------------------------------------------
    # 2. Open Secure Folder itself
    # --------------------------------------------------------

    handled, response = handle_secure_folder_open_command(command)

    if handled:
        return True, response

    # --------------------------------------------------------
    # 3. Normal phone app commands
    # --------------------------------------------------------

    handled, response = handle_phone_command(command)

    if handled:
        return True, response

    # --------------------------------------------------------
    # 4. Nothing matched
    # --------------------------------------------------------

    return False, None
