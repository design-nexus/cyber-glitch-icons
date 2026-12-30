"""CLI for cyber-glitch-icons."""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from . import build, catalog, looks, palette as pal

HOME = Path.home()
DATA = Path(os.environ.get("XDG_DATA_HOME", HOME / ".local/share"))
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME", HOME / ".config"))
STATE = Path(os.environ.get("XDG_STATE_HOME", HOME / ".local/state"))
ICONS = DATA / "icons"
OMARCHY_ICONS = STATE / "omarchy/current/icons"
OMARCHY_ICONS_REV = STATE / "omarchy/current/icons.revision"
OMARCHY_MANIFEST = STATE / "omarchy/current/.cyber-glitch-icons.manifest"
QTENGINE_CONFIG = CONFIG / "qtengine/config.json"
SETTINGS_FILE = CONFIG / "cyber-glitch-icons" / "settings.json"
MANIFEST_FILE = DATA / "nyx-icon-sets" / "cyber-glitch-icons.json"
HOOK_FILE = CONFIG / "omarchy/hooks/theme-set.d/50-cyber-glitch-icons"
HOOK_MARK = "# Installed by cyber-glitch-icons follow on"
GSCHEMA = "org.gnome.desktop.interface"
DEFAULT_LOOK = "terminal"


def owns(theme):
    return any(theme == d for d, _ in build.THEMES.values())


def settings():
    try:
        return json.loads(SETTINGS_FILE.read_text())
    except (OSError, ValueError):
        return {}


def manifest_dict():
    return {
        "id": "Cyber-Glitch",
        "command": "cyber-glitch-icons",
        "config": "cyber-glitch-icons",
        "manages_dock": True,
        "about": "Cyber-Glitch icons with automatic app icon generation and switchable wireframe looks.",
        "dock_icons": {
            "downloads": "scalable/places/folder-download.svg",
            "trash_empty": "scalable/places/user-trash.svg",
            "trash_full": "scalable/places/user-trash-full.svg",
            "dock_apps": "scalable/apps/dock-apps.svg",
            "dock_security": "scalable/apps/dock-security.svg",
        },
        "looks": [
            {"id": look_id, "label": build.LOOK_LABELS.get(look_id, look_id.title()), "dir": theme_dir}
            for look_id, (theme_dir, _) in build.THEMES.items()
        ],
    }


def write_manifest():
    MANIFEST_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = MANIFEST_FILE.with_name(MANIFEST_FILE.name + ".tmp")
    tmp.write_text(json.dumps(manifest_dict(), indent=2) + "\n")
    tmp.replace(MANIFEST_FILE)


def save_settings(data):
    SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
    SETTINGS_FILE.write_text(json.dumps(data, indent=2) + "\n")


def current_icon_theme():
    if not shutil.which("gsettings"):
        return None
    r = subprocess.run(["gsettings", "get", GSCHEMA, "icon-theme"], capture_output=True, text=True)
    return r.stdout.strip().strip("'") or None if r.returncode == 0 else None


def set_qt_icon_theme(name):
    data = {"theme": {}, "misc": {}}
    src = QTENGINE_CONFIG if QTENGINE_CONFIG.is_file() else Path("/usr/share/omarchy/config/qtengine/config.json")
    if src.is_file():
        try:
            loaded = json.loads(src.read_text())
            if isinstance(loaded, dict):
                data = loaded
        except (OSError, ValueError):
            pass
    data.setdefault("theme", {})["iconTheme"] = name
    QTENGINE_CONFIG.parent.mkdir(parents=True, exist_ok=True)
    tmp = QTENGINE_CONFIG.with_name(QTENGINE_CONFIG.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n")
    tmp.replace(QTENGINE_CONFIG)


def _bump_icons_revision(tag):
    OMARCHY_ICONS_REV.parent.mkdir(parents=True, exist_ok=True)
    # Write in-place (preserving inode) so Quickshell's WatchedFile inotify watcher keeps firing.
    with open(OMARCHY_ICONS_REV, "w", encoding="utf-8") as f:
        f.write(f"{tag}-{int(time.time() * 1000)}\n")


def sync_omarchy_dock_icons(theme_name):
    if not owns(theme_name):
        return
    src_dir = ICONS / theme_name / "scalable/apps"
    if not src_dir.is_dir():
        return
    OMARCHY_ICONS.mkdir(parents=True, exist_ok=True)
    synced = []
    for svg_file in src_dir.glob("*.svg"):
        dest = OMARCHY_ICONS / svg_file.name
        tmp = dest.with_name(dest.name + ".tmp")
        shutil.copyfile(svg_file, tmp)
        tmp.replace(dest)
        synced.append(svg_file.name)
    m_tmp = OMARCHY_MANIFEST.with_name(OMARCHY_MANIFEST.name + ".tmp")
    m_tmp.write_text("\n".join(sorted(synced)) + ("\n" if synced else ""))
    m_tmp.replace(OMARCHY_MANIFEST)
    _bump_icons_revision(theme_name)


def clear_omarchy_dock_icons():
    if not OMARCHY_MANIFEST.is_file():
        return
    try:
        names = [line.strip() for line in OMARCHY_MANIFEST.read_text().splitlines() if line.strip()]
    except OSError:
        names = []
    for name in names:
        p = OMARCHY_ICONS / name
        if p.exists() or p.is_symlink():
            try:
                p.unlink()
            except OSError:
                pass
    try:
        OMARCHY_MANIFEST.unlink()
    except OSError:
        pass
    _bump_icons_revision("cleared")


def set_icon_theme(name):
    if shutil.which("gsettings"):
        subprocess.run(["gsettings", "set", GSCHEMA, "icon-theme", name], check=False)
    set_qt_icon_theme(name)
    sync_omarchy_dock_icons(name)
    for version in ("gtk-3.0", "gtk-4.0"):
        ini = CONFIG / version / "settings.ini"
        if not ini.is_file():
            continue
        lines = ini.read_text().splitlines()
        out, found = [], False
        for line in lines:
            if line.strip().startswith("gtk-icon-theme-name"):
                out.append(f"gtk-icon-theme-name={name}")
                found = True
            else:
                out.append(line)
        if not found:
            out.append(f"gtk-icon-theme-name={name}")
        ini.write_text("\n".join(out) + "\n")


def resolve_palette(arg=None):
    if arg in ("nyx-dark", "nyx-light"):
        return pal.resolve(source=arg)
    if arg:
        return pal.resolve(path=arg)
    saved = settings().get("palette_file")
    if saved and Path(saved).is_file():
        return pal.resolve(path=saved)
    return pal.resolve()


def follow(on, exe):
    if on:
        HOOK_FILE.parent.mkdir(parents=True, exist_ok=True)
        HOOK_FILE.write_text(f'#!/bin/sh\n{HOOK_MARK}\n"{exe}" refresh --quiet >/dev/null 2>&1 &\n')
        HOOK_FILE.chmod(0o755)
    elif HOOK_FILE.is_file() and HOOK_MARK in HOOK_FILE.read_text():
        HOOK_FILE.unlink()
    data = settings()
    data["follow"] = on
    save_settings(data)


def use_look(look):
    if look not in build.THEMES:
        sys.exit(f"cyber-glitch-icons: unknown look '{look}' (choose {', '.join(looks.LOOKS)})")
    data = settings()
    cur = current_icon_theme()
    if cur and not owns(cur) and "previous" not in data:
        data["previous"] = cur
    data["look"] = look
    data["last_look"] = look
    save_settings(data)
    set_icon_theme(build.theme_dir(look))


def xdg_dirs():
    roles = {
        "DESKTOP": "user-desktop",
        "DOCUMENTS": "folder-documents",
        "DOWNLOAD": "folder-download",
        "MUSIC": "folder-music",
        "PICTURES": "folder-pictures",
        "VIDEOS": "folder-videos",
        "TEMPLATES": "folder-templates",
        "PUBLICSHARE": "folder-publicshare",
    }
    out = {}
    f = CONFIG / "user-dirs.dirs"
    if f.is_file():
        for line in f.read_text().splitlines():
            if line.startswith("XDG_") and "=" in line:
                key, val = line.split("=", 1)
                role = key[4:-4]
                path = Path(os.path.expandvars(val.strip().strip('"')))
                if role in roles and path != HOME:
                    out[path] = roles[role]
    return out


def folders(reset=False, quiet=False):
    if not shutil.which("gio"):
        if not quiet:
            print("cyber-glitch-icons: gio not found; skipping folder icons")
        return
    xdg = xdg_dirs()
    for child in sorted(HOME.iterdir()):
        if not child.is_dir() or child.name.startswith(".") or child in xdg:
            continue
        icon = catalog.FOLDER_NAMES.get(child.name.lower())
        if not icon or icon == "folder":
            continue
        if reset:
            subprocess.run(["gio", "set", "-t", "unset", str(child), "metadata::custom-icon-name"], check=False)
        else:
            subprocess.run(["gio", "set", str(child), "metadata::custom-icon-name", icon], check=False)


def main(argv=None):
    exe = os.environ.get("CYBER_GLITCH_ICONS_BIN", str(HOME / ".local/bin/cyber-glitch-icons"))
    parser = argparse.ArgumentParser(prog="cyber-glitch-icons")
    sub = parser.add_subparsers(dest="cmd")

    p_inst = sub.add_parser("install")
    p_inst.add_argument("--look", default=DEFAULT_LOOK, choices=looks.LOOKS)
    p_inst.add_argument("--palette")

    p_ref = sub.add_parser("refresh")
    p_ref.add_argument("--palette")
    p_ref.add_argument("--quiet", action="store_true")

    p_apps = sub.add_parser("apps")
    p_apps.add_argument("--palette")
    p_apps.add_argument("--quiet", action="store_true")

    p_look = sub.add_parser("look")
    p_look.add_argument("name", nargs="?", choices=looks.LOOKS + ["off"])

    p_fol = sub.add_parser("folders")
    p_fol.add_argument("--reset", action="store_true")

    p_follow = sub.add_parser("follow")
    p_follow.add_argument("state", choices=["on", "off"])

    p_build = sub.add_parser("build")
    p_build.add_argument("--out", required=True)
    p_build.add_argument("--palette")
    p_build.add_argument("--no-apps", action="store_true")

    sub.add_parser("status")
    sub.add_parser("remove")

    args = parser.parse_args(argv)
    if args.cmd == "install":
        p = resolve_palette(args.palette)
        counts = build.build(p, ICONS)
        write_manifest()
        use_look(args.look)
        follow(True, exe)
        folders()
        names = ", ".join(f"{build.THEMES[k][1]} ({v})" for k, v in counts.items())
        print(f"Installed {names} in {p['name']} colours (look: {args.look})")
    elif args.cmd == "refresh":
        p = resolve_palette(args.palette)
        counts = build.build(p, ICONS)
        write_manifest()
        active_look = settings().get("look")
        if active_look in build.THEMES:
            set_icon_theme(build.theme_dir(active_look))
        if not args.quiet:
            names = ", ".join(f"{build.THEMES[k][1]} ({v})" for k, v in counts.items())
            print(f"Refreshed {names} in {p['name']} colours")
    elif args.cmd == "apps":
        p = resolve_palette(args.palette)
        counts = build.rebuild_apps_only(p, ICONS)
        active_look = settings().get("look")
        if active_look in build.THEMES:
            sync_omarchy_dock_icons(build.theme_dir(active_look))
        if not args.quiet:
            print(f"Regenerated app icons: {counts}")
    elif args.cmd == "look":
        if not args.name:
            print(settings().get("look", "off"))
        elif args.name == "off":
            data = settings()
            prev = data.pop("previous", None)
            data.pop("look", None)
            save_settings(data)
            follow(False, exe)
            clear_omarchy_dock_icons()
            target = prev if (prev and not owns(prev)) else "Adwaita"
            set_icon_theme(target)
        else:
            p = resolve_palette()
            if not (ICONS / build.theme_dir(args.name)).is_dir():
                build.build_look(args.name, p, ICONS)
            write_manifest()
            use_look(args.name)
            follow(True, exe)
    elif args.cmd == "folders":
        folders(reset=args.reset)
    elif args.cmd == "follow":
        follow(args.state == "on", exe)
    elif args.cmd == "build":
        p = resolve_palette(args.palette)
        counts = build.build(p, Path(args.out), include_apps=not args.no_apps)
        print(json.dumps(counts, indent=2))
    elif args.cmd == "status":
        data = settings()
        print(
            json.dumps(
                {
                    "active": current_icon_theme(),
                    "look": data.get("look"),
                    "follow": HOOK_FILE.is_file(),
                    "themes": [d for d, _ in build.THEMES.values() if (ICONS / d).is_dir()],
                },
                indent=2,
            )
        )
    elif args.cmd == "remove":
        data = settings()
        prev = data.get("previous")
        follow(False, exe)
        folders(reset=True, quiet=True)
        for d, _ in build.THEMES.values():
            target = ICONS / d
            if target.is_dir():
                shutil.rmtree(target)
        if prev:
            set_icon_theme(prev)
        if SETTINGS_FILE.is_file():
            SETTINGS_FILE.unlink()
        if MANIFEST_FILE.is_file():
            MANIFEST_FILE.unlink()
        print("Removed cyber-glitch-icons")
    else:
        parser.print_help()
