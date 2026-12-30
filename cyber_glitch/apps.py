"""Automatic app icon generator for Cyber-Glitch icons.

Scans installed .desktop files. Known core & security apps get crisp dual-tone vector
glyphs; any newly installed app has its stock SVG/PNG icon embedded cleanly inside the
active Cyber-Glitch look's plate so it matches the desktop automatically.
"""
import base64
import colorsys
import os
import re
import shutil
import subprocess
from pathlib import Path

from . import looks, wire_glyphs

SAFE_NAME = re.compile(r"^[A-Za-z0-9._+-]+$")
_GTK_THEME = None
_GTK_TRIED = False

# Curated 24x24 dual-tone vector glyphs: {C1} primary, {C2} secondary, {BG} bg
CURATED = {
    "terminal": (
        '<rect x="3" y="4" width="18" height="16" rx="1.5" fill="none" stroke="{C1}" stroke-width="1.6"/>'
        '<path d="M7 9l3.5 3L7 15" fill="none" stroke="{C2}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M12.5 15H17" fill="none" stroke="{C1}" stroke-width="1.8" stroke-linecap="round"/>'
    ),
    "tern": (
        '<rect x="3" y="4" width="18" height="16" rx="1.5" fill="none" stroke="{C1}" stroke-width="1.6"/>'
        '<path d="M12 4v16M12 12h9" fill="none" stroke="{C2}" stroke-width="1.5"/>'
        '<path d="M6.2 9.5l2.3 2-2.3 2" fill="none" stroke="{C2}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M14.5 16h3.5" fill="none" stroke="{C1}" stroke-width="1.6" stroke-linecap="round"/>'
    ),
    "browser": (
        '<circle cx="12" cy="12" r="8" fill="none" stroke="{C1}" stroke-width="1.6"/>'
        '<ellipse cx="12" cy="12" rx="3.6" ry="8" fill="none" stroke="{C2}" stroke-width="1.4"/>'
        '<path d="M4.5 9.5h15M4.5 14.5h15" fill="none" stroke="{C1}" stroke-width="1.3"/>'
    ),
    "caido": (
        '<path d="M12 3.5l7 2.9v5.4c0 4.4-3 7.4-7 8.7-4-1.3-7-4.3-7-8.7V6.4L12 3.5z" fill="none" stroke="{C1}" stroke-width="1.6" stroke-linejoin="round"/>'
        '<path d="M8.5 11.5h7M12 8v7.8" fill="none" stroke="{C2}" stroke-width="1.5" stroke-linecap="round"/>'
        '<circle cx="12" cy="11.5" r="1.7" fill="{C2}"/>'
    ),
    "ghidra": (
        '<path d="M12 4.5c2.4 0 4.2 1.8 4.2 4V14c0 2.8-1.9 5.2-4.2 5.2S7.8 16.8 7.8 14V8.5c0-2.2 1.8-4 4.2-4z" fill="none" stroke="{C1}" stroke-width="1.6"/>'
        '<path d="M8 10H4.5M16 10h3.5M8 14l-3.2 2M16 14l3.2 2" fill="none" stroke="{C2}" stroke-width="1.5" stroke-linecap="round"/>'
        '<path d="M10 4.5L8.6 2.6M14 4.5l1.4-1.9" fill="none" stroke="{C2}" stroke-width="1.4" stroke-linecap="round"/>'
    ),
    "mail": (
        '<rect x="3" y="5.5" width="18" height="13" rx="1.5" fill="none" stroke="{C1}" stroke-width="1.6"/>'
        '<path d="M3.5 6.5L12 13l8.5-6.5" fill="none" stroke="{C1}" stroke-width="1.5" stroke-linejoin="round"/>'
        '<circle cx="18" cy="16" r="2.8" fill="{C2}"/>'
    ),
    "calendar": (
        '<rect x="3.5" y="5.5" width="17" height="14.5" rx="1.5" fill="none" stroke="{C1}" stroke-width="1.6"/>'
        '<path d="M3.5 10h17" fill="none" stroke="{C1}" stroke-width="1.4"/>'
        '<path d="M8 3.5v3.5M16 3.5v3.5" fill="none" stroke="{C2}" stroke-width="1.8" stroke-linecap="round"/>'
        '<rect x="7.5" y="13" width="3.5" height="3.5" rx="0.4" fill="{C2}"/>'
    ),
    "settings": (
        '<path d="M5 7.5h14M5 12h14M5 16.5h14" fill="none" stroke="{C1}" stroke-width="1.6" stroke-linecap="round"/>'
        '<circle cx="9" cy="7.5" r="2.2" fill="{BG}" stroke="{C2}" stroke-width="1.6"/>'
        '<circle cx="15" cy="12" r="2.2" fill="{BG}" stroke="{C1}" stroke-width="1.6"/>'
        '<circle cx="10" cy="16.5" r="2.2" fill="{BG}" stroke="{C2}" stroke-width="1.6"/>'
    ),
    "search": (
        '<circle cx="10.8" cy="10.8" r="5.8" fill="none" stroke="{C1}" stroke-width="1.7"/>'
        '<path d="M15.2 15.2L19.8 19.8" fill="none" stroke="{C2}" stroke-width="2" stroke-linecap="round"/>'
        '<path d="M10.8 8.2v5.2M8.2 10.8h5.2" fill="none" stroke="{C2}" stroke-width="1.35" stroke-linecap="round"/>'
    ),
    "clipboard": (
        '<rect x="5" y="5" width="14" height="15.5" rx="1.5" fill="none" stroke="{C1}" stroke-width="1.6"/>'
        '<rect x="9" y="3" width="6" height="3.2" rx="0.8" fill="{BG}" stroke="{C2}" stroke-width="1.5"/>'
        '<path d="M8.5 11h7M8.5 14.5h5" fill="none" stroke="{C2}" stroke-width="1.5" stroke-linecap="round"/>'
    ),
    "code": (
        '<path d="M8.5 7.5L4 12l4.5 4.5M15.5 7.5L20 12l-4.5 4.5" fill="none" stroke="{C1}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M13.5 5.5l-3 13" fill="none" stroke="{C2}" stroke-width="1.6" stroke-linecap="round"/>'
    ),
    "calc": (
        '<rect x="5" y="3.5" width="14" height="17" rx="1.5" fill="none" stroke="{C1}" stroke-width="1.6"/>'
        '<rect x="7.5" y="6" width="9" height="4" rx="0.6" fill="none" stroke="{C2}" stroke-width="1.4"/>'
        '<circle cx="8.5" cy="13.2" r="1" fill="{C1}"/><circle cx="12" cy="13.2" r="1" fill="{C1}"/><circle cx="15.5" cy="13.2" r="1" fill="{C2}"/>'
        '<circle cx="8.5" cy="16.8" r="1" fill="{C1}"/><circle cx="12" cy="16.8" r="1" fill="{C1}"/><circle cx="15.5" cy="16.8" r="1" fill="{C2}"/>'
    ),
    "folder": (
        '<path d="M3 7.5a1 1 0 011-1h5l2 2h9a1 1 0 011 1V19a1 1 0 01-1 1H4a1 1 0 01-1-1V7.5z" fill="none" stroke="{C1}" stroke-width="1.6" stroke-linejoin="round"/>'
        '<path d="M8 14h8" fill="none" stroke="{C2}" stroke-width="1.5" stroke-linecap="round"/>'
    ),
    "network": (
        '<path d="M3 13h4l2-5 3 9 2.5-6 1.5 2H21" fill="none" stroke="{C1}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>'
        '<circle cx="12" cy="17" r="1.4" fill="{C2}"/>'
    ),
    "shield": (
        '<path d="M12 3.5l7 2.9v5.4c0 4.4-3 7.4-7 8.7-4-1.3-7-4.3-7-8.7V6.4L12 3.5z" fill="none" stroke="{C1}" stroke-width="1.6" stroke-linejoin="round"/>'
        '<path d="M9 12l2 2 4-4.5" fill="none" stroke="{C2}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    "chat": (
        '<path d="M4 6a1.5 1.5 0 011.5-1.5h13A1.5 1.5 0 0120 6v9a1.5 1.5 0 01-1.5 1.5H9L4 20V6z" fill="none" stroke="{C1}" stroke-width="1.6" stroke-linejoin="round"/>'
        '<path d="M8 9.5h8M8 12.5h5" fill="none" stroke="{C2}" stroke-width="1.5" stroke-linecap="round"/>'
    ),
    "music": (
        '<path d="M9 17.5V6.5l10-2v11" fill="none" stroke="{C1}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>'
        '<circle cx="7" cy="17.5" r="2.2" fill="none" stroke="{C2}" stroke-width="1.6"/>'
        '<circle cx="17" cy="15.5" r="2.2" fill="none" stroke="{C2}" stroke-width="1.6"/>'
    ),
    "media": (
        '<rect x="3" y="5" width="18" height="14" rx="1.5" fill="none" stroke="{C1}" stroke-width="1.6"/>'
        '<polygon points="10,8.5 16.5,12 10,15.5" fill="{C2}"/>'
    ),
    "agent": (
        '<path d="M12 3.5l2.2 5.3 5.3 2.2-5.3 2.2L12 18.5l-2.2-5.3L4.5 11l5.3-2.2L12 3.5z" fill="none" stroke="{C1}" stroke-width="1.6" stroke-linejoin="round"/>'
        '<circle cx="18.2" cy="18.2" r="1.8" fill="{C2}"/>'
        '<circle cx="5.8" cy="5.8" r="1.3" fill="{C2}"/>'
    ),
    "write": (
        '<path d="M6 3.5h8.5L19 8v12.5H6V3.5z" fill="none" stroke="{C1}" stroke-width="1.6" stroke-linejoin="round"/>'
        '<path d="M14.5 3.5V8H19" fill="none" stroke="{C1}" stroke-width="1.4" stroke-linejoin="round"/>'
        '<path d="M9 12.5h7M9 16h5" fill="none" stroke="{C2}" stroke-width="1.6" stroke-linecap="round"/>'
    ),
    "gamepad": (
        '<rect x="3" y="7" width="18" height="10" rx="3.2" fill="none" stroke="{C1}" stroke-width="1.6"/>'
        '<path d="M8 10v4M6 12h4" fill="none" stroke="{C2}" stroke-width="1.6" stroke-linecap="round"/>'
        '<circle cx="15.2" cy="11.2" r="1" fill="{C2}"/><circle cx="17.5" cy="12.8" r="1" fill="{C2}"/>'
    ),
    "pulse": (
        '<rect x="3.5" y="4.5" width="17" height="15" rx="1.5" fill="none" stroke="{C1}" stroke-width="1.6"/>'
        '<path d="M5.5 12.5h3l2-4.5 2.5 8 2-3.5h3.5" fill="none" stroke="{C2}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    "grid": (
        '<rect x="4" y="4" width="4" height="4" rx="0.6" fill="{C1}"/>'
        '<rect x="10" y="4" width="4" height="4" rx="0.6" fill="{C2}"/>'
        '<rect x="16" y="4" width="4" height="4" rx="0.6" fill="{C1}"/>'
        '<rect x="4" y="10" width="4" height="4" rx="0.6" fill="{C2}"/>'
        '<rect x="10" y="10" width="4" height="4" rx="0.6" fill="{C1}"/>'
        '<rect x="16" y="10" width="4" height="4" rx="0.6" fill="{C2}"/>'
        '<rect x="4" y="16" width="4" height="4" rx="0.6" fill="{C1}"/>'
        '<rect x="10" y="16" width="4" height="4" rx="0.6" fill="{C2}"/>'
        '<rect x="16" y="16" width="4" height="4" rx="0.6" fill="{C1}"/>'
    ),
}

APP_GLYPH_MAP = {
    "so.stencil.tern": "tern",
    "tern": "tern",
    "omarchy-terminal": "terminal",
    "omarchy-browser": "browser",
    "caido": "caido",
    "caido-desktop": "caido",
    "ghidra": "ghidra",
    "sealwax": "mail",
    "io.github.pixdevsapps.sealwax": "mail",
    "omacal": "calendar",
    "omacalc": "calc",
    "nyx-settings": "settings",
    "io.github.design_nexus.nyx.settings": "settings",
    "nyx-glimpse": "search",
    "io.github.design_nexus.nyx.glimpse": "search",
    "nyx-clipboard": "clipboard",
    "io.github.design_nexus.nyx.clipboard": "clipboard",
    "folio": "folder",
    "omarchy-agent": "agent",
    "omawrite": "write",
    "cliamp": "music",
    "omarchy-game-vibes": "gamepad",
    "dock-apps": "grid",
    "dock-security": "shield",
}


def desktop_dirs():
    home = Path.home()
    data = Path(os.environ.get("XDG_DATA_HOME", home / ".local/share"))
    dirs = [data / "applications"]
    for d in os.environ.get("XDG_DATA_DIRS", "/usr/local/share:/usr/share").split(":"):
        if d:
            dirs.append(Path(d) / "applications")
    return [d for d in dirs if d.is_dir()]


def icon_search_roots():
    home = Path.home()
    data = Path(os.environ.get("XDG_DATA_HOME", home / ".local/share"))
    roots = [
        data / "icons/hicolor",
        home / ".icons/hicolor",
        data / "flatpak/exports/share/icons/hicolor",
        Path("/var/lib/flatpak/exports/share/icons/hicolor"),
        Path("/usr/share/icons/hicolor"),
        Path("/usr/share/icons/Adwaita"),
        Path("/usr/share/icons/breeze"),
    ]
    return [r for r in roots if r.is_dir()]


def _gtk_lookup_icon(name):
    global _GTK_THEME, _GTK_TRIED
    if not _GTK_TRIED:
        _GTK_TRIED = True
        try:
            os.environ.setdefault("NO_AT_BRIDGE", "1")
            import gi

            gi.require_version("Gtk", "3.0")
            from gi.repository import Gtk

            theme = Gtk.IconTheme.new()
            theme.set_custom_theme("hicolor")
            _GTK_THEME = theme
        except Exception:
            _GTK_THEME = None
    if _GTK_THEME is None:
        return None
    try:
        info = _GTK_THEME.lookup_icon(name, 128, 0)
        if info and info.get_filename():
            cand = Path(info.get_filename())
            # Never recursively pull our own generated themes or Umbra/Vellum.
            low = str(cand).lower()
            if cand.is_file() and not any(t in low for t in ("cyber-glitch", "/umbra", "/vellum")):
                return cand
    except Exception:
        return None
    return None


def _pixbuf_to_png_uri_and_hue(path):
    try:
        os.environ.setdefault("NO_AT_BRIDGE", "1")
        import gi

        gi.require_version("GdkPixbuf", "2.0")
        from gi.repository import GdkPixbuf

        image = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(path), 128, 128, True)
        pixels, channels, stride = image.get_pixels(), image.get_n_channels(), image.get_rowstride()
        accents = []
        for y in range(0, image.get_height(), 3):
            for x in range(0, image.get_width(), 3):
                i = y * stride + x * channels
                if channels == 4 and pixels[i + 3] < 160:
                    continue
                rgb = (pixels[i] / 255.0, pixels[i + 1] / 255.0, pixels[i + 2] / 255.0)
                h, s, v = colorsys.rgb_to_hsv(*rgb)
                if s > 0.25 and v > 0.30:
                    accents.append((s * v, h))
        hue_hex = None
        if accents:
            hue = sorted(accents)[len(accents) // 2][1]
            hue_hex = "#" + "".join(f"{round(c * 255):02x}" for c in colorsys.hsv_to_rgb(hue, 0.65, 0.85))
        ok, png = image.save_to_bufferv("png", [], [])
        if ok and png:
            b64 = base64.b64encode(png).decode("ascii")
            return f"data:image/png;base64,{b64}", hue_hex
    except Exception:
        pass
    return None, None


def parse_desktop_icon(path):
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return None
    in_entry = False
    icon = None
    no_display = False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("["):
            in_entry = s == "[Desktop Entry]"
            continue
        if not in_entry or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        k, v = k.strip(), v.strip()
        if k == "Icon" and v:
            icon = v
        elif k == "NoDisplay" and v.lower() == "true":
            no_display = True
    if no_display or not icon:
        return None
    return icon


def resolve_stock_icon(name):
    p = Path(name)
    if p.is_absolute() and p.is_file() and p.suffix.lower() in (".svg", ".png", ".xpm"):
        return p
    gtk_hit = _gtk_lookup_icon(name)
    if gtk_hit is not None:
        return gtk_hit
    for root in icon_search_roots():
        for sub in ("scalable/apps", "scalable/places", "scalable/categories"):
            svg_path = root / sub / f"{name}.svg"
            if svg_path.is_file() and not svg_path.is_symlink():
                return svg_path
        for sz in ("512x512", "256x256", "128x128", "64x64", "48x48"):
            png_path = root / sz / "apps" / f"{name}.png"
            if png_path.is_file():
                return png_path
    for pix in (Path("/usr/share/pixmaps"),):
        for ext in (".svg", ".png", ".xpm"):
            cand = pix / f"{name}{ext}"
            if cand.is_file():
                return cand
    return None


def data_uri_and_hue(path):
    uri, hue = _pixbuf_to_png_uri_and_hue(path)
    if uri:
        return uri, hue
    return data_uri(path), None


def data_uri(path):
    ext = path.suffix.lower()
    if ext == ".svg" and shutil.which("rsvg-convert"):
        r = subprocess.run(
            ["rsvg-convert", "-w", "96", "-h", "96", "--keep-aspect-ratio", str(path)],
            capture_output=True,
        )
        if r.returncode == 0 and r.stdout:
            b64 = base64.b64encode(r.stdout).decode("ascii")
            return f"data:image/png;base64,{b64}"
    mime = "image/svg+xml" if ext == ".svg" else "image/png"
    raw = path.read_bytes()
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:{mime};base64,{b64}"


def discover_app_icons(dirs=None):
    seen = {}
    for d in (dirs if dirs is not None else desktop_dirs()):
        for f in sorted(d.glob("*.desktop")):
            icon = parse_desktop_icon(f)
            if not icon:
                continue
            stem = Path(icon).stem if Path(icon).is_absolute() else icon
            if SAFE_NAME.match(stem) and stem not in seen:
                seen[stem] = icon
    return seen


def render_app_icon(look, palette, icon_name, stock_path=None, uid="app"):
    key = icon_name.lower()
    glyph_key = APP_GLYPH_MAP.get(key)
    if glyph_key and look in wire_glyphs.WIRE_LOOKS and glyph_key in wire_glyphs.WIRE_GLYPHS:
        return looks.render_wireframe_app(look, palette, wire_glyphs.WIRE_GLYPHS[glyph_key], uid=uid)
    if glyph_key and glyph_key in CURATED:
        return looks.render_app_plate(look, palette, inner_svg=CURATED[glyph_key], uid=uid)
    if stock_path and stock_path.is_file():
        uri, hue = data_uri_and_hue(stock_path)
        return looks.render_app_plate(look, palette, color=hue or palette["accent"], embedded_href=uri, uid=uid)
    return None


def generate_app_icons(look, palette, out_dir, dirs=None):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    count = 0
    for idx, (stem, raw_icon) in enumerate(sorted(discover_app_icons(dirs).items())):
        stock = None
        if stem.lower() not in APP_GLYPH_MAP:
            stock = resolve_stock_icon(raw_icon)
        rendered = render_app_icon(look, palette, stem, stock_path=stock, uid=f"app-{idx}")
        if rendered:
            target = out_dir / f"{stem}.svg"
            tmp = target.with_name(target.name + ".tmp")
            tmp.write_text(rendered)
            tmp.replace(target)
            count += 1
    for special in ("dock-apps", "dock-security"):
        rendered = render_app_icon(look, palette, special, uid=f"special-{special}")
        if rendered:
            target = out_dir / f"{special}.svg"
            tmp = target.with_name(target.name + ".tmp")
            tmp.write_text(rendered)
            tmp.replace(target)
            count += 1
    return count
