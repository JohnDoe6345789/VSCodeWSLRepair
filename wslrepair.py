#!/usr/bin/env python3
"""
set_vscode_default_terminal_wsl2.py

Configure VS Code (Windows) to use a WSL2 distro as the default
integrated terminal profile.

Usage (PowerShell / CMD):

    python set_vscode_default_terminal_wsl2.py
    # or explicitly:
    python set_vscode_default_terminal_wsl2.py Ubuntu-22.04

What it does:
- Locates %APPDATA%\Code\User\settings.json
- Backs it up to settings.json.bak-YYYYmmdd-HHMMSS
- Injects/updates a "WSL2-<distro>" terminal profile
- Sets terminal.integrated.defaultProfile.windows to that profile
- Removes terminal.integrated.cwd so workspace folder is used
"""

import datetime
import json
import os
from pathlib import Path
import shutil
import sys


def find_settings_path() -> Path:
    appdata = os.environ.get("APPDATA")
    if not appdata:
        raise RuntimeError("%APPDATA% is not set; are you on Windows?")
    # VS Code stable
    return Path(appdata) / "Code" / "User" / "settings.json"


def backup_settings(path: Path) -> None:
    if not path.exists():
        return
    ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_path = path.with_name(f"settings.json.bak-{ts}")
    shutil.copy2(path, backup_path)
    print(f"[INFO] Backed up existing settings to: {backup_path}")


def load_settings(path: Path) -> dict:
    if not path.exists():
        print(f"[INFO] No existing settings.json at {path}, starting fresh.")
        return {}
    try:
        text = path.read_text(encoding="utf-8")
        return json.loads(text or "{}")
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            f"settings.json is not valid JSON (VS Code allows comments, "
            f"but this script does not).\n"
            f"File: {path}\n"
            f"Error: {exc}"
        ) from exc


def save_settings(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, indent=2, sort_keys=True)
    path.write_text(text + "\n", encoding="utf-8")
    print(f"[INFO] Wrote updated settings to: {path}")


def configure_wsl_profile(settings: dict, distro: str) -> dict:
    profile_name = f"WSL2-{distro}"
    profiles_key = "terminal.integrated.profiles.windows"
    default_key = "terminal.integrated.defaultProfile.windows"
    cwd_key = "terminal.integrated.cwd"

    profiles = settings.get(profiles_key, {})
    if not isinstance(profiles, dict):
        profiles = {}

    # Basic WSL2 profile; starts in the distro's home directory.
    profiles[profile_name] = {
        "path": r"C:\Windows\System32\wsl.exe",
        "args": ["-d", distro, "--cd", "~"],
        "icon": "terminal-linux",
    }

    settings[profiles_key] = profiles
    settings[default_key] = profile_name

    # Let VS Code pick the workspace folder as cwd by default
    if cwd_key in settings:
        print(f"[INFO] Removing explicit {cwd_key} override.")
        settings.pop(cwd_key, None)

    print(f"[INFO] Set default terminal profile to: {profile_name}")
    return settings


def main() -> int:
    distro = sys.argv[1] if len(sys.argv) > 1 else "Ubuntu"
    print(f"[INFO] Using WSL2 distro: {distro}")

    try:
        settings_path = find_settings_path()
    except RuntimeError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    backup_settings(settings_path)

    try:
        settings = load_settings(settings_path)
    except RuntimeError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    settings = configure_wsl_profile(settings, distro)
    save_settings(settings_path, settings)

    print("[INFO] Done. Restart VS Code or reopen the terminal to see changes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
