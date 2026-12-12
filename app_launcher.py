import os
import subprocess
import configparser
import difflib

APP_DIRS = [
    "/usr/share/applications",
    os.path.expanduser("~/.local/share/applications")
]


def get_apps():
    apps = {}

    for directory in APP_DIRS:
        if not os.path.isdir(directory):
            continue

        for filename in os.listdir(directory):

            if not filename.endswith(".desktop"):
                continue

            path = os.path.join(directory, filename)

            config = configparser.ConfigParser(
                interpolation=None,
                strict=False
            )

            try:
                config.read(path, encoding="utf-8")
            except Exception:
                continue

            if not config.has_section("Desktop Entry"):
                continue

            entry = config["Desktop Entry"]

            name = entry.get("Name", "").strip()
            exec_command = entry.get("Exec", "").strip()

            if not name or not exec_command:
                continue

            if entry.get("NoDisplay", "false").lower() == "true":
                continue

            if entry.get("Hidden", "false").lower() == "true":
                continue

            apps[name.lower()] = {
                "name": name,
                "desktop_file": path
            }

    return apps


def find_app(query, apps):

    query = query.lower().strip()

    # Exact match
    if query in apps:
        return apps[query]

    # Fuzzy match
    names = list(apps.keys())

    matches = difflib.get_close_matches(
        query,
        names,
        n=1,
        cutoff=0.55
    )

    if matches:
        return apps[matches[0]]

    # Partial match
    for name in names:
        if query in name:
            return apps[name]

    return None


def launch_app(app):

    subprocess.Popen(
        ["gtk-launch", os.path.basename(app["desktop_file"])[:-8]]
    )


if __name__ == "__main__":

    apps = get_apps()

    print(f"Found {len(apps)} applications.\n")

    while True:

        query = input("Enter app name (or 'quit'): ").strip()

        if query.lower() == "quit":
            break

        app = find_app(query, apps)

        if not app:
            print("❌ App not found.")
            continue

        print(f"🚀 Opening: {app['name']}")

        try:
            launch_app(app)
        except Exception as e:
            print(f"❌ Could not launch app: {e}")
