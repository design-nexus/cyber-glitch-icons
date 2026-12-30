"""Build the Cyber-Glitch icon themes (Terminal default, Sharp HUD, Neon Wire, Glass Prism)."""
import json
import os
import shutil
import subprocess
from pathlib import Path

from . import apps, catalog, looks

ROOT = Path(__file__).resolve().parent.parent
SYMBOLIC = ROOT / "symbolic"

THEMES = {
    "terminal": ("Cyber-Glitch", "Cyber Glitch"),
    "hud": ("Cyber-Glitch-HUD", "Cyber Glitch HUD"),
    "wire": ("Cyber-Glitch-Wire", "Cyber Glitch Wire"),
    "glass": ("Cyber-Glitch-Glass", "Cyber Glitch Glass"),
    "blueprint": ("Cyber-Glitch-Blueprint", "Cyber Glitch Blueprint"),
    "reticle": ("Cyber-Glitch-Reticle", "Cyber Glitch Reticle"),
    "pcb": ("Cyber-Glitch-PCB", "Cyber Glitch PCB"),
    "scope": ("Cyber-Glitch-Scope", "Cyber Glitch Scope"),
    "stencil": ("Cyber-Glitch-Stencil", "Cyber Glitch Stencil"),
    "cad": ("Cyber-Glitch-CAD", "Cyber Glitch CAD"),
}
LOOK_LABELS = {
    "terminal": "Terminal",
    "hud": "Sharp HUD",
    "wire": "Neon Wire",
    "glass": "Glass Prism",
    "blueprint": "Naked Blueprint",
    "reticle": "Tactical Reticle",
    "pcb": "PCB Silkscreen",
    "scope": "Oscilloscope",
    "stencil": "Chassis Stencil",
    "cad": "Wire-CAD",
}
SYMBOLIC_LOOK = "terminal"
FIXED = [16, 22, 24, 32, 48]
CONTEXTS = {"places": "Places", "mimetypes": "MimeTypes", "devices": "Devices", "status": "Status", "apps": "Applications"}
SYMBOLIC_CONTEXTS = {
    "actions": "Actions",
    "places": "Places",
    "mimetypes": "MimeTypes",
    "devices": "Devices",
    "status": "Status",
    "apps": "Applications",
    "categories": "Categories",
    "emblems": "Emblems",
}
COMMENT = "Theme-reactive Cyber Glitch icons with automatic app icon generation"


def theme_dir(look):
    return THEMES[look][0]


def _index(look, has_symbolic):
    dirs, sections = [], []
    for size in FIXED:
        for ctx, name in CONTEXTS.items():
            d = f"{size}x{size}/{ctx}"
            dirs.append(d)
            sections.append(f"[{d}]\nSize={size}\nContext={name}\nType=Fixed\n")
    for ctx, name in CONTEXTS.items():
        d = f"scalable/{ctx}"
        dirs.append(d)
        sections.append(f"[{d}]\nSize=64\nMinSize=48\nMaxSize=512\nContext={name}\nType=Scalable\n")
    if has_symbolic:
        for ctx, name in SYMBOLIC_CONTEXTS.items():
            d = f"symbolic/{ctx}"
            dirs.append(d)
            sections.append(f"[{d}]\nSize=16\nMinSize=8\nMaxSize=512\nContext={name}\nType=Scalable\n")
    holder = theme_dir(SYMBOLIC_LOOK)
    inherits = "Adwaita,hicolor" if look == SYMBOLIC_LOOK else f"{holder},Adwaita,hicolor"
    head = (
        f"[Icon Theme]\nName={THEMES[look][1]}\nComment={COMMENT}\nInherits={inherits}\n"
        f"Example=folder\nDirectories={','.join(dirs)}\n"
    )
    return head + "\n" + "\n".join(sections)


def _write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text)
    tmp.replace(path)


def _link(path, target):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink() or path.exists():
        path.unlink()
    path.symlink_to(target)


def cache(theme):
    if shutil.which("gtk-update-icon-cache"):
        subprocess.run(
            ["gtk-update-icon-cache", "-f", "-q", "-t", str(theme)],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )


def build_look(look, palette, out, include_apps=True):
    base = Path(out) / theme_dir(look)
    tmp = base.with_name(base.name + ".building")
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    count = 0
    for context, names, spec in catalog.full_colour():
        for size in FIXED + ["scalable"]:
            d = tmp / ("scalable" if size == "scalable" else f"{size}x{size}") / context
            first = d / f"{names[0]}.svg"
            _write(first, looks.render(look, spec, palette, size))
            for alias in names[1:]:
                _link(d / f"{alias}.svg", first.name)
        count += len(names)
    if include_apps:
        count += apps.generate_app_icons(look, palette, tmp / "scalable/apps")
    has_symbolic = look == SYMBOLIC_LOOK and SYMBOLIC.is_dir()
    if has_symbolic:
        for src in SYMBOLIC.rglob("*.svg"):
            dest = tmp / "symbolic" / src.relative_to(SYMBOLIC)
            dest.parent.mkdir(parents=True, exist_ok=True)
            if src.is_symlink():
                _link(dest, os.readlink(src))
            else:
                shutil.copyfile(src, dest)
            count += 1
    _write(tmp / "index.theme", _index(look, has_symbolic))
    _write(tmp / "cyber-glitch-icons.json", json.dumps({"look": look, "palette": palette}, indent=2) + "\n")
    old = base.with_name(base.name + ".old")
    if old.exists():
        shutil.rmtree(old)
    if base.exists():
        base.rename(old)
    tmp.rename(base)
    if old.exists():
        shutil.rmtree(old)
    cache(base)
    return count


def build(palette, out, which=None, include_apps=True):
    return {look: build_look(look, palette, out, include_apps=include_apps) for look in (which or THEMES)}


def rebuild_apps_only(palette, out):
    counts = {}
    for look in THEMES:
        base = Path(out) / theme_dir(look)
        if not base.is_dir():
            continue
        counts[look] = apps.generate_app_icons(look, palette, base / "scalable/apps")
        cache(base)
    return counts
