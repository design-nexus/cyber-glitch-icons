"""The four Cyber-Glitch icon looks: Terminal (default), Sharp HUD, Neon Wire, Glass Prism.

Every icon is rendered on a 128x128 canvas and adapts live to the active Omarchy theme
(both dark and light palettes).
"""
from .glyphs import BRAND, G, LANG, label, text_width
from .palette import colour, mix

LOOKS = ["terminal", "hud", "wire", "glass"]
SCALABLE = 96


def _px(size):
    return SCALABLE if size == "scalable" else int(size)


def _w(canvas_width, size, min_px=1.25):
    return max(canvas_width, min_px * 128 / _px(size))


def stroke(d, col, width):
    return (
        f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{width:.3f}" '
        f'stroke-linecap="round" stroke-linejoin="round"/>'
    )


def placed(inner, x, y, s):
    return f'<g transform="translate({x:g} {y:g}) scale({s:g})">{inner}</g>'


def glyph(name, col, x, y, s, canvas_width):
    d = G.get(name) or G.get("file") or "M12 5v14M5 12h14"
    return placed(stroke(d, col, canvas_width / s), x, y, s)


def brand(name, on_light=False):
    if name == "github" and on_light:
        return BRAND[name].replace("#e8e8ea", "#1f2328")
    return BRAND[name]


def mark(m, palette, x, y, s, canvas_width, col, on_light=False):
    if m.startswith("brand:"):
        return placed(brand(m[6:], on_light), x, y, s)
    if m.startswith("lang:"):
        lang_key = m[5:]
        if lang_key in LANG:
            return placed(LANG[lang_key][0](), x, y, s)
    return glyph(m, col, x, y, s, canvas_width)


def svg(body, defs=""):
    d = f"<defs>{defs}</defs>" if defs else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="128" height="128" viewBox="0 0 128 128">{d}{body}</svg>\n'
    )


def _secondary(palette):
    return palette["swatches"].get("pink") or palette["swatches"].get("violet") or palette["accent"]


def spec_colour(spec, palette):
    m = spec.get("mark") or ""
    if m.startswith("brand:") and spec.get("colour") in (None, "brand"):
        return palette["accent"]
    if m.startswith("lang:") and spec.get("colour") is None:
        return LANG.get(m[5:], (None, "accent"))[1] if m[5:] in LANG else palette["accent"]
    col = spec.get("colour")
    return colour(palette, col)


def _plate(look, palette, primary=None, uid="cg", is_app=False):
    """Return (defs, bg_body, fg_tint, content_y_offset)."""
    bg = palette["bg"]
    text = palette["text"]
    accent = primary or palette["accent"]
    sec = _secondary(palette)
    light = palette["light"]
    border = mix(bg, text, 0.22) if light else mix(bg, accent, 0.30)

    if look == "wire":
        return "", "", accent, 0.0

    if look == "terminal":
        tile_bg = mix(bg, "#ffffff", 0.55) if light else mix(bg, "#000000", 0.35)
        scan_op = "0.05" if light else "0.07"
        defs = (
            f'<pattern id="{uid}-scan" width="8" height="8" patternUnits="userSpaceOnUse">'
            f'<rect width="8" height="2" fill="{text}" opacity="{scan_op}"/>'
            f'</pattern>'
        )
        body = (
            f'<rect x="6" y="6" width="116" height="116" rx="10" fill="{tile_bg}" stroke="{border}" stroke-width="3.2"/>'
            f'<rect x="6" y="6" width="116" height="116" rx="10" fill="url(#{uid}-scan)"/>'
            f'<circle cx="22" cy="20" r="3.6" fill="{sec}"/>'
            f'<circle cx="34" cy="20" r="3.6" fill="{accent}"/>'
        )
        return defs, body, accent, 4.0

    if look == "hud":
        tile_bg = mix(bg, "#ffffff", 0.65) if light else mix(bg, "#000000", 0.22)
        body = (
            f'<rect x="6" y="6" width="116" height="116" rx="8" fill="{tile_bg}" stroke="{mix(bg, text, 0.18)}" stroke-width="2.5"/>'
            f'<path d="M6 28V10a4 4 0 014-4h18M100 6h18a4 4 0 014 4v18'
            f'M122 100v18a4 4 0 01-4 4h-18M28 122H10a4 4 0 01-4-4v-18" '
            f'fill="none" stroke="{accent}" stroke-width="3.8" stroke-linecap="square"/>'
        )
        return "", body, accent, 0.0

    # glass
    tile_bg = mix(bg, "#ffffff", 0.55) if light else mix(bg, text, 0.06)
    sheen_col = "#ffffff" if light else text
    defs = (
        f'<linearGradient id="{uid}-rim" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0%" stop-color="{accent}"/>'
        f'<stop offset="100%" stop-color="{sec}"/>'
        f'</linearGradient>'
    )
    body = (
        f'<rect x="6" y="6" width="116" height="116" rx="22" fill="{tile_bg}" fill-opacity="0.82" '
        f'stroke="url(#{uid}-rim)" stroke-width="3.5"/>'
        f'<path d="M28 8h72a20 20 0 0120 20v6L8 76V28A20 20 0 0128 8z" fill="{sheen_col}" opacity="0.07"/>'
    )
    return defs, body, text if not is_app else text, 0.0


def render_app_plate(look, palette, inner_svg="", color=None, embedded_href=None, uid="app"):
    """Render an application icon inside the chosen look's plate."""
    accent = color or palette["accent"]
    sec = _secondary(palette)
    text = palette["text"]
    defs, body, _, y_off = _plate(look, palette, primary=accent, uid=uid, is_app=True)
    if embedded_href:
        pad = 22 if look != "wire" else 14
        span = 128 - pad * 2
        y = pad + (3 if look == "terminal" else 0)
        body += f'<image x="{pad}" y="{y}" width="{span}" height="{span}" preserveAspectRatio="xMidYMid meet" href="{embedded_href}"/>'
    elif inner_svg:
        scale = 3.6 if look == "wire" else 2.85
        gx = (128 - 24 * scale) / 2
        gy = (128 - 24 * scale) / 2 + y_off
        primary_col = accent if look in ("terminal", "hud", "wire") else text
        secondary_col = text if look == "terminal" else (sec if look in ("hud", "wire") else accent)
        content = inner_svg.replace("{C1}", primary_col).replace("{C2}", secondary_col).replace("{BG}", palette["bg"])
        body += placed(content, gx, gy, scale)
    return svg(body, defs)


def _render_folder(look, spec, palette, size):
    col = spec_colour(spec, palette)
    text = palette["text"]
    sec = _secondary(palette)
    sw = _w(3.6 if look == "wire" else 3.2, size, 1.35)
    uid = f"f-{abs(hash(str(spec))) % 99999}"
    defs, body, _, y_off = _plate(look, palette, primary=col, uid=uid)
    scale = 3.55 if look == "wire" else 2.75
    fx = (128 - 24 * scale) / 2
    fy = (128 - 24 * scale) / 2 + y_off
    folder_d = "M3 7.5a1 1 0 011-1h5l2 2h9a1 1 0 011 1V19a1 1 0 01-1 1H4a1 1 0 01-1-1V7.5z"
    fill_attr = f'fill="{col}" fill-opacity="0.14"' if look == "glass" else 'fill="none"'
    inner = f'<path d="{folder_d}" {fill_attr} stroke="{col}" stroke-width="{sw / scale:.3f}" stroke-linejoin="round"/>'
    m = spec.get("mark")
    if m and _px(size) >= 22:
        mark_col = text if not palette["light"] else col
        inner += mark(m, palette, 7.6, 10.2, 0.36, sw, mark_col if not m.startswith("brand:") else sec, on_light=palette["light"])
    body += placed(inner, fx, fy, scale)
    return svg(body, defs)


def _render_file(look, spec, palette, size):
    col = spec_colour(spec, palette)
    text = palette["text"]
    sw = _w(3.5 if look == "wire" else 3.0, size, 1.25)
    uid = f"d-{abs(hash(str(spec))) % 99999}"
    defs, body, _, y_off = _plate(look, palette, primary=col, uid=uid)
    px = _px(size)
    if look == "wire":
        page = "M28 16h44l28 28v68H28V16z"
        fold = "M72 16v28h28"
        ty = 86
        fs = 26
    else:
        page = "M36 22h36l22 22v62H36V22z"
        fold = "M72 22v22h22"
        ty = 82 + y_off
        fs = 21
    body += f'<g transform="translate(0 {y_off if look != "wire" else 0:g})">'
    fill_attr = f'fill="{col}" fill-opacity="0.14"' if look == "glass" else 'fill="none"'
    body += f'<path d="{page}" {fill_attr} stroke="{col}" stroke-width="{sw:.2f}" stroke-linejoin="round"/>'
    body += f'<path d="{fold}" fill="none" stroke="{col}" stroke-width="{sw:.2f}" stroke-linejoin="round"/>'
    body += '</g>'
    lbl = (spec.get("label") or "").upper()[:4]
    m = spec.get("mark")
    if px >= 22:
        if lbl and (not m or not m.startswith("lang:")):
            if look == "terminal":
                lbl = f">{lbl}"
            body += (
                f'<text x="64" y="{ty:.1f}" text-anchor="middle" font-family="JetBrains Mono,monospace" '
                f'font-size="{fs}" font-weight="800" fill="{text if look == "glass" else col}">{lbl}</text>'
            )
        elif m:
            ms = 1.9 if look == "wire" else 1.45
            mx = (128 - 24 * ms) / 2
            my = 58 + y_off
            body += mark(m, palette, mx, my, ms, sw, col if not palette["light"] else text, on_light=palette["light"])
    return svg(body, defs)


def _render_symbol(look, spec, palette, size):
    col = spec_colour(spec, palette)
    sw = _w(3.6 if look == "wire" else 3.2, size, 1.35)
    uid = f"s-{abs(hash(str(spec))) % 99999}"
    defs, body, _, y_off = _plate(look, palette, primary=col, uid=uid)
    m = spec.get("mark") or spec.get("glyph") or "file"
    scale = 3.2 if look == "wire" else 2.55
    gx = (128 - 24 * scale) / 2
    gy = (128 - 24 * scale) / 2 + y_off
    body += mark(m, palette, gx, gy, scale, sw, col, on_light=palette["light"])
    return svg(body, defs)


def render(look, spec, palette, size):
    kind = spec.get("kind")
    if kind == "folder":
        return _render_folder(look, spec, palette, size)
    if kind == "file":
        return _render_file(look, spec, palette, size)
    return _render_symbol(look, spec, palette, size)
