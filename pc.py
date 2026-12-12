import os
import re
import subprocess
import shutil
from pathlib import Path


# ============================================================
# GENERAL HELPERS
# ============================================================

def command_exists(command):
    return shutil.which(command) is not None


def run_command(command, timeout=15):
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False
        )

        return result

    except subprocess.TimeoutExpired:
        return None

    except Exception:
        return None


# ============================================================
# APPLICATION DISCOVERY
# ============================================================

def normalize_name(name):
    name = name.lower().strip()

    name = name.replace(".desktop", "")

    name = re.sub(r"[^a-z0-9]+", " ", name)

    return " ".join(name.split())


def get_desktop_apps():
    apps = {}

    desktop_dirs = [
        Path.home() / ".local/share/applications",
        Path("/usr/share/applications"),
        Path("/usr/local/share/applications"),
    ]

    for directory in desktop_dirs:

        if not directory.exists():
            continue

        for desktop_file in directory.glob("*.desktop"):

            try:
                content = desktop_file.read_text(
                    encoding="utf-8",
                    errors="ignore"
                )

                name = None

                for line in content.splitlines():

                    if line.startswith("Name="):
                        name = line.split("=", 1)[1].strip()
                        break

                if not name:
                    continue

                normalized = normalize_name(name)

                if normalized:
                    apps[normalized] = str(desktop_file)

            except Exception:
                continue

    return apps


def get_flatpak_apps():
    apps = {}

    if not command_exists("flatpak"):
        return apps

    result = run_command(
        ["flatpak", "list", "--app", "--columns=application,name"]
    )

    if not result or result.returncode != 0:
        return apps

    for line in result.stdout.splitlines():

        parts = line.split("\t")

        if len(parts) >= 2:

            package = parts[0].strip()
            name = parts[1].strip()

            if name and package:
                apps[normalize_name(name)] = package

    return apps


def get_snap_apps():
    apps = {}

    if not command_exists("snap"):
        return apps

    result = run_command(
        ["snap", "list"]
    )

    if not result or result.returncode != 0:
        return apps

    lines = result.stdout.splitlines()

    for line in lines[1:]:

        parts = line.split()

        if parts:
            package = parts[0].strip()

            if package:
                apps[normalize_name(package)] = package

    return apps


# ============================================================
# APPLICATION MATCHING
# ============================================================

def find_application(app_name):

    requested = normalize_name(app_name)

    if not requested:
        return None, None, "empty"

    desktop_apps = get_desktop_apps()

    flatpak_apps = get_flatpak_apps()

    snap_apps = get_snap_apps()

    # --------------------------------------------------------
    # Special aliases
    # --------------------------------------------------------

    aliases = {
        "libre": None,
        "libre office": "libreoffice",
        "libreoffice writer": "libreoffice",
        "libreoffice calc": "libreoffice",
        "libreoffice impress": "libreoffice",
        "chromium browser": "chromium",
        "chrome browser": "google chrome",
        "web browser": None,
    }

    if requested in aliases:

        alias = aliases[requested]

        if alias is None:
            return None, None, "ambiguous"

        requested = alias

    # --------------------------------------------------------
    # Exact desktop match
    # --------------------------------------------------------

    if requested in desktop_apps:
        return requested, desktop_apps[requested], "desktop"

    # --------------------------------------------------------
    # Exact Flatpak match
    # --------------------------------------------------------

    if requested in flatpak_apps:
        return requested, flatpak_apps[requested], "flatpak"

    # --------------------------------------------------------
    # Exact Snap match
    # --------------------------------------------------------

    if requested in snap_apps:
        return requested, snap_apps[requested], "snap"

    # --------------------------------------------------------
    # Partial matches
    # --------------------------------------------------------

    matches = []

    for name, value in desktop_apps.items():

        if requested in name or name in requested:
            matches.append(
                (name, value, "desktop")
            )

    for name, value in flatpak_apps.items():

        if requested in name or name in requested:
            matches.append(
                (name, value, "flatpak")
            )

    for name, value in snap_apps.items():

        if requested in name or name in requested:
            matches.append(
                (name, value, "snap")
            )

    # Remove duplicates
    unique = []

    seen = set()

    for match in matches:

        key = (match[0], match[1])

        if key not in seen:
            seen.add(key)
            unique.append(match)

    matches = unique

    if len(matches) == 1:
        return matches[0]

    if len(matches) > 1:
        return matches, None, "multiple"

    return None, None, "not_found"


# ============================================================
# OPEN APPLICATION
# ============================================================

def open_app(app_name):

    result = find_application(app_name)

    if len(result) != 3:
        return f"I couldn't find {app_name}."

    name, target, app_type = result

    # --------------------------------------------------------
    # Ambiguous
    # --------------------------------------------------------

    if app_type == "ambiguous":

        return (
            "I need you to be more specific. "
            "For example, say LibreOffice or LibreWolf."
        )

    # --------------------------------------------------------
    # Multiple matches
    # --------------------------------------------------------

    if app_type == "multiple":

        matches = name

        choices = [
            match[0]
            for match in matches
        ]

        return (
            "I found multiple applications: "
            + ", ".join(choices)
            + "."
        )

    # --------------------------------------------------------
    # Not found
    # --------------------------------------------------------

    if app_type == "not_found":

        return f"I couldn't find an application called {app_name}."

    # --------------------------------------------------------
    # Desktop application
    # --------------------------------------------------------

    if app_type == "desktop":

        try:

            result = subprocess.run(
                [
                    "gtk-launch",
                    Path(target).stem
                ],
                capture_output=True,
                text=True,
                check=False
            )

            if result.returncode == 0:
                return f"Opening {name.title()}."

            # Fallback
            subprocess.Popen(
                [
                    "xdg-open",
                    target
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )

            return f"Opening {name.title()}."

        except Exception as e:

            return (
                f"I couldn't open {app_name}: {e}"
            )

    # --------------------------------------------------------
    # Flatpak
    # --------------------------------------------------------

    if app_type == "flatpak":

        try:

            subprocess.Popen(
                [
                    "flatpak",
                    "run",
                    target
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )

            return f"Opening {name.title()}."

        except Exception as e:

            return (
                f"I couldn't open {app_name}: {e}"
            )

    # --------------------------------------------------------
    # Snap
    # --------------------------------------------------------

    if app_type == "snap":

        try:

            subprocess.Popen(
                [
                    "snap",
                    "run",
                    target
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )

            return f"Opening {name.title()}."

        except Exception as e:

            return (
                f"I couldn't open {app_name}: {e}"
            )

    return f"I couldn't open {app_name}."


# ============================================================
# CLOSE APPLICATION
# ============================================================

def close_app(app_name):

    requested = normalize_name(app_name)

    if not requested:
        return "Please tell me which application to close."

    # Special process aliases
    process_aliases = {
        "chromium browser": "chromium",
        "chrome browser": "chrome",
        "google chrome": "chrome",
        "librewolf": "librewolf",
        "firefox": "firefox",
        "libreoffice": "soffice",
        "telegram": "telegram",
        "discord": "discord",
        "vlc": "vlc",
    }

    process_name = process_aliases.get(
        requested,
        requested.replace(" ", "")
    )

    try:

        result = subprocess.run(
            [
                "pkill",
                "-f",
                process_name
            ],
            capture_output=True,
            text=True,
            check=False
        )

        if result.returncode == 0:
            return f"Closed {app_name.title()}."

        return f"{app_name.title()} does not appear to be running."

    except Exception as e:

        return f"I couldn't close {app_name}: {e}"


# ============================================================
# FILE MANAGER
# ============================================================

def open_files():

    try:

        subprocess.Popen(
            ["xdg-open", str(Path.home())],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )

        return "Opening your files."

    except Exception as e:

        return f"I couldn't open your files: {e}"


# ============================================================
# BROWSER
# ============================================================

def open_browser():

    try:

        subprocess.Popen(
            ["xdg-open", "https://www.google.com"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )

        return "Opening the browser."

    except Exception as e:

        return f"I couldn't open the browser: {e}"


# ============================================================
# VOLUME
# ============================================================

def get_current_volume_number():

    try:

        result = subprocess.run(
            [
                "pactl",
                "get-sink-volume",
                "@DEFAULT_SINK@"
            ],
            capture_output=True,
            text=True,
            check=False
        )

        if result.returncode != 0:
            return None

        match = re.search(
            r"(\d+)%"
            ,
            result.stdout
        )

        if match:
            return int(match.group(1))

    except Exception:
        pass

    return None


def get_volume():

    try:

        volume = get_current_volume_number()

        mute_result = subprocess.run(
            [
                "pactl",
                "get-sink-mute",
                "@DEFAULT_SINK@"
            ],
            capture_output=True,
            text=True,
            check=False
        )

        muted = (
            "yes" in mute_result.stdout.lower()
        )

        if volume is None:
            return "I couldn't read the current volume."

        if muted:
            return f"The volume is {volume}% and the sound is muted."

        return f"The volume is {volume}%."

    except Exception as e:

        return f"I couldn't get the volume: {e}"


def set_volume(level):

    try:

        level = max(
            0,
            min(
                100,
                int(level)
            )
        )

        result = subprocess.run(
            [
                "pactl",
                "set-sink-volume",
                "@DEFAULT_SINK@",
                f"{level}%"
            ],
            capture_output=True,
            text=True,
            check=False
        )

        if result.returncode == 0:
            return f"Volume set to {level}%."

        return "I couldn't change the volume."

    except Exception as e:

        return f"I couldn't set the volume: {e}"


def volume_up():

    try:

        result = subprocess.run(
            [
                "pactl",
                "set-sink-volume",
                "@DEFAULT_SINK@",
                "+5%"
            ],
            capture_output=True,
            text=True,
            check=False
        )

        if result.returncode == 0:
            return "Volume increased."

        return "I couldn't increase the volume."

    except Exception as e:

        return f"I couldn't increase the volume: {e}"


def volume_down():

    try:

        result = subprocess.run(
            [
                "pactl",
                "set-sink-volume",
                "@DEFAULT_SINK@",
                "-5%"
            ],
            capture_output=True,
            text=True,
            check=False
        )

        if result.returncode == 0:
            return "Volume decreased."

        return "I couldn't decrease the volume."

    except Exception as e:

        return f"I couldn't decrease the volume: {e}"


def mute():

    try:

        result = subprocess.run(
            [
                "pactl",
                "set-sink-mute",
                "@DEFAULT_SINK@",
                "1"
            ],
            capture_output=True,
            text=True,
            check=False
        )

        if result.returncode == 0:
            return "Muted."

        return "I couldn't mute the sound."

    except Exception as e:

        return f"I couldn't mute the sound: {e}"


def unmute():

    try:

        result = subprocess.run(
            [
                "pactl",
                "set-sink-mute",
                "@DEFAULT_SINK@",
                "0"
            ],
            capture_output=True,
            text=True,
            check=False
        )

        if result.returncode == 0:
            return "Unmuted."

        return "I couldn't unmute the sound."

    except Exception as e:

        return f"I couldn't unmute the sound: {e}"


# ============================================================
# MEDIA CONTROL
# ============================================================

def media_play_pause():

    try:

        result = subprocess.run(
            ["playerctl", "play-pause"],
            capture_output=True,
            text=True,
            check=False
        )

        if result.returncode == 0:
            return "Playback toggled."

        return "I couldn't control media playback."

    except Exception as e:

        return f"I couldn't control media playback: {e}"


def media_play():

    try:

        result = subprocess.run(
            ["playerctl", "play"],
            capture_output=True,
            text=True,
            check=False
        )

        if result.returncode == 0:
            return "Playback started."

        return "I couldn't start playback."

    except Exception as e:

        return f"I couldn't start playback: {e}"


def media_pause():

    try:

        result = subprocess.run(
            ["playerctl", "pause"],
            capture_output=True,
            text=True,
            check=False
        )

        if result.returncode == 0:
            return "Playback paused."

        return "I couldn't pause playback."

    except Exception as e:

        return f"I couldn't pause playback: {e}"


def media_next():

    try:

        result = subprocess.run(
            ["playerctl", "next"],
            capture_output=True,
            text=True,
            check=False
        )

        if result.returncode == 0:
            return "Next track."

        return "The current media player doesn't support next track."

    except Exception as e:

        return f"I couldn't skip to the next track: {e}"


def media_previous():

    try:

        result = subprocess.run(
            ["playerctl", "previous"],
            capture_output=True,
            text=True,
            check=False
        )

        if result.returncode == 0:
            return "Previous track."

        return "The current media player doesn't support previous track."

    except Exception as e:

        return f"I couldn't go to the previous track: {e}"


def media_stop():

    try:

        result = subprocess.run(
            ["playerctl", "stop"],
            capture_output=True,
            text=True,
            check=False
        )

        if result.returncode == 0:
            return "Media stopped."

        return "I couldn't stop the media."

    except Exception as e:

        return f"I couldn't stop the media: {e}"


# ============================================================
# DESKTOP
# ============================================================

def show_desktop():

    try:

        result = subprocess.run(
            ["wmctrl", "-k", "on"],
            capture_output=True,
            text=True,
            check=False
        )

        if result.returncode == 0:
            return "Showing the desktop."

        return "I couldn't show the desktop."

    except FileNotFoundError:

        return "wmctrl is not installed."

    except Exception as e:

        return f"I couldn't show the desktop: {e}"


# ============================================================
# LOCK PC
# ============================================================

def lock_pc():

    commands = [
        ["loginctl", "lock-session"],
        ["gnome-screensaver-command", "-l"],
    ]

    for command in commands:

        if not command_exists(command[0]):
            continue

        try:

            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                check=False
            )

            if result.returncode == 0:
                return "Locking the computer."

        except Exception:
            continue

    return "I couldn't lock the computer."


# ============================================================
# SCREENSHOT
# ============================================================

def screenshot():

    output = (
        Path.home()
        / "Pictures"
        / "Screenshots"
        / "jarvis_screenshot.png"
    )

    output.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    try:

        if command_exists("gnome-screenshot"):

            result = subprocess.run(
                [
                    "gnome-screenshot",
                    "-f",
                    str(output)
                ],
                capture_output=True,
                text=True,
                check=False
            )

            if result.returncode == 0:
                return f"Screenshot saved to {output}."

        if command_exists("scrot"):

            result = subprocess.run(
                [
                    "scrot",
                    str(output)
                ],
                capture_output=True,
                text=True,
                check=False
            )

            if result.returncode == 0:
                return f"Screenshot saved to {output}."

        return "I couldn't take a screenshot."

    except Exception as e:

        return f"I couldn't take a screenshot: {e}"


# ============================================================
# SYSTEM INFORMATION
# ============================================================

def system_info():

    try:

        hostname = subprocess.run(
            ["hostname"],
            capture_output=True,
            text=True,
            check=False
        ).stdout.strip()

        kernel = subprocess.run(
            ["uname", "-r"],
            capture_output=True,
            text=True,
            check=False
        ).stdout.strip()

        return (
            f"Computer: {hostname}. "
            f"Kernel: {kernel}."
        )

    except Exception as e:

        return f"I couldn't get system information: {e}"


# ============================================================
# WAYDROID / ANDROID
# ============================================================

# IMPORTANT:
# JARVIS runs inside .venv.
# Waydroid itself needs the system Python because its dbus
# module is installed for the system Python.
WAYDROID_COMMAND = [
    "/usr/bin/python3",
    "/usr/bin/waydroid"
]


WAYDROID_APPS = {
    "google": "com.google.android.googlequicksearchbox",
    "files": "com.android.documentsui",
    "messages": "com.google.android.apps.messaging",
    "google play store": "com.android.vending",
    "play store": "com.android.vending",
    "recorder": "org.lineageos.recorder",
    "instagram": "com.instagram.android",
    "gemini": "com.google.android.apps.bard",
    "contacts": "com.google.android.contacts",
    "gallery": "com.android.gallery3d",
    "browser": "org.lineageos.jelly",
    "music": "org.lineageos.eleven",
    "calendar": "org.lineageos.etar",
    "camera": "org.lineageos.aperture",
    "ngl": "com.nglreactnative",
    "settings": "com.android.settings",
    "calculator": "com.android.calculator2",
    "clock": "com.android.deskclock",
    "snapchat": "com.snapchat.android",
}


def waydroid_status():

    try:

        result = subprocess.run(
            WAYDROID_COMMAND + ["status"],
            capture_output=True,
            text=True,
            check=False
        )

        if result.returncode == 0:
            return result.stdout.strip()

        error = result.stderr.strip()

        if error:
            return f"Waydroid error: {error}"

        return "Waydroid is not available."

    except FileNotFoundError:

        return "System Waydroid was not found."

    except Exception as e:

        return f"I couldn't check Waydroid: {e}"


def waydroid_open():

    try:

        result = subprocess.run(
            WAYDROID_COMMAND + ["show-full-ui"],
            capture_output=True,
            text=True,
            check=False
        )

        if result.returncode == 0:
            return "Opening Waydroid."

        error = result.stderr.strip()

        if error:
            return f"I couldn't open Waydroid: {error}"

        return "I couldn't open Waydroid."

    except FileNotFoundError:

        return "System Waydroid was not found."

    except Exception as e:

        return f"I couldn't open Waydroid: {e}"


def waydroid_launch_app(app_name):

    name = app_name.lower().strip()

    package = None

    # Exact name
    if name in WAYDROID_APPS:

        package = WAYDROID_APPS[name]

    # Package name
    elif (
        name.startswith("com.")
        or name.startswith("org.")
    ):

        package = name

    else:

        matches = [
            (app, pkg)
            for app, pkg in WAYDROID_APPS.items()
            if name in app or app in name
        ]

        if len(matches) == 1:

            package = matches[0][1]

        elif len(matches) > 1:

            names = sorted(
                set(
                    app
                    for app, _ in matches
                )
            )

            return (
                "I found multiple Android apps: "
                + ", ".join(names)
                + "."
            )

    if not package:

        return (
            f"I couldn't find an Android app "
            f"called {app_name}."
        )

    try:

        result = subprocess.run(
            WAYDROID_COMMAND
            + [
                "app",
                "launch",
                package
            ],
            capture_output=True,
            text=True,
            check=False
        )

        if result.returncode == 0:

            display_name = next(
                (
                    app.title()
                    for app, pkg in WAYDROID_APPS.items()
                    if pkg == package
                ),
                app_name
            )

            return (
                f"Opening {display_name} "
                f"in Waydroid."
            )

        error = result.stderr.strip()

        if error:

            return (
                f"I couldn't open {app_name}: "
                f"{error}"
            )

        return f"I couldn't open {app_name}."

    except FileNotFoundError:

        return "System Waydroid was not found."

    except Exception as e:

        return (
            f"I couldn't launch "
            f"{app_name}: {e}"
        )


def waydroid_list_apps():

    names = sorted(
        set(
            name.title()
            for name in WAYDROID_APPS.keys()
        )
    )

    return (
        "Android apps available: "
        + ", ".join(names)
        + "."
    )


# ============================================================
# COMMAND LINE TEST MODE
# ============================================================

if __name__ == "__main__":

    print("JARVIS PC TOOLS")
    print("================")
    print()
    print("This module contains JARVIS PC and")
    print("Waydroid control functions.")
    print()
    print("Examples:")
    print('  python3 -m tools.pc')
    print()
