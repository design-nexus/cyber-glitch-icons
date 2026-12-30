"""The four Cyber-Glitch icon looks: Terminal (default), Sharp HUD, Neon Wire, Glass Prism.

Every icon is rendered on a 128x128 canvas and adapts live to the active Omarchy theme
(both dark and light palettes).
"""
import re
from .glyphs import BRAND, G, LANG, label, text_width
from .palette import colour, mix

LOOKS = ["terminal", "hud", "wire", "glass", "blueprint", "reticle", "pcb", "scope", "stencil", "cad"]
WIRE_LOOKS = ("wire", "blueprint", "reticle", "pcb", "scope", "stencil", "cad")
GREY_LOOKS = ("reticle", "stencil")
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

    if look == "wire" or look == "cad":
        return "", "", accent, 0.0

    if look == "blueprint":
        body = (
            f'<rect x="18" y="18" width="92" height="92" rx="3" fill="{accent}" fill-opacity="0.13" stroke="{accent}" stroke-width="1.6" stroke-opacity="0.32"/>'
            f'<g fill="none" stroke="{accent}" stroke-width="3.2" stroke-linecap="square" opacity="0.78">'
            f'<path d="M4 20V4h16M108 4h16v16M4 108v16h16M108 124h16v-16"/>'
            f'<line x1="64" y1="2" x2="64" y2="11"/><line x1="64" y1="117" x2="64" y2="126"/>'
            f'</g>'
        )
        return "", body, mix(text, accent, 0.45), 0.0

    if look == "reticle":
        body = (
            f'<g fill="none" stroke="{accent}" stroke-width="2.2" stroke-linecap="square" opacity="0.72">'
            f'<path d="M4 20V4h16M108 4h16v16M4 108v16h16M108 124h16v-16"/>'
            f'</g>'
            f'<circle cx="118" cy="10" r="2.2" fill="{sec}"/>'
        )
        return "", body, mix(bg, text, 0.48), 0.0

    if look == "pcb":
        panel_bg = mix(bg, accent, 0.08) if light else mix(bg, "#000000", 0.35)
        body = (
            f'<polygon points="24,8 104,8 120,24 120,104 104,120 24,120 8,104 8,24" '
            f'fill="{panel_bg}" stroke="{accent}" stroke-width="3.0" stroke-opacity="0.72"/>'
            f'<g stroke="{accent}" stroke-width="1.8" opacity="0.28">'
            f'<line x1="8" y1="64" x2="120" y2="64"/><line x1="64" y1="8" x2="64" y2="120"/>'
            f'</g>'
            f'<g fill="{bg}" stroke="{sec}" stroke-width="2.6">'
            f'<circle cx="24" cy="8" r="5.2"/><circle cx="104" cy="8" r="5.2"/>'
            f'<circle cx="104" cy="120" r="5.2"/><circle cx="24" cy="120" r="5.2"/>'
            f'</g>'
            f'<g fill="{bg}" stroke="{accent}" stroke-width="2.4">'
            f'<circle cx="8" cy="64" r="4.0"/><circle cx="120" cy="64" r="4.0"/>'
            f'</g>'
        )
        return "", body, accent, 0.0

    if look == "scope":
        screen_bg = mix(bg, text, 0.10) if light else "#020508"
        body = (
            f'<polygon points="18,8 110,8 120,18 120,110 110,120 18,120 8,110 8,18" '
            f'fill="{screen_bg}" stroke="{accent}" stroke-width="3.6" stroke-opacity="0.80"/>'
            f'<g stroke="{accent}" stroke-width="1.6" opacity="0.28">'
            f'<line x1="8" y1="40" x2="120" y2="40"/><line x1="8" y1="88" x2="120" y2="88"/>'
            f'<line x1="40" y1="8" x2="40" y2="120"/><line x1="88" y1="8" x2="88" y2="120"/>'
            f'</g>'
            f'<g stroke="{accent}" stroke-width="1.8" opacity="0.42">'
            f'<line x1="8" y1="64" x2="120" y2="64"/><line x1="64" y1="8" x2="64" y2="120"/>'
            f'</g>'
        )
        return "", body, accent, 0.0

    if look == "stencil":
        muted = mix(bg, text, 0.55)
        body = (
            f'<g fill="none" stroke-width="3.0" stroke-linecap="square">'
            f'<line x1="10" y1="8" x2="98" y2="8" stroke="{muted}" opacity="0.68"/>'
            f'<line x1="108" y1="8" x2="118" y2="8" stroke="{sec}"/>'
            f'<line x1="10" y1="120" x2="118" y2="120" stroke="{muted}" opacity="0.68"/>'
            f'</g>'
        )
        return "", body, mix(bg, text, 0.48), 0.0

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


def _app_scale_and_pad(look):
    if look in ("blueprint", "reticle", "cad"):
        return 4.25, 10
    if look == "stencil":
        return 3.95, 12
    if look in ("pcb", "scope"):
        return 3.65, 16
    if look == "wire":
        return 3.6, 14
    return 2.85, 22


def render_wireframe_app(look, palette, g, uid="w"):
    """Render an app icon using the exact sharp 64x64 wireframe glyphs from nyxos-icon-mockups-v2.html.

    Uses pure Python hex colors (no CSS color-mix or feGaussianBlur) so Qt QSvgRenderer
    renders every look crisply at 32px-64px.
    """
    bg = palette["bg"]
    text = palette["text"]
    accent = palette["accent"]
    sec = _secondary(palette)
    light = palette["light"]
    muted = mix(bg, text, 0.45)
    wire_grey = mix(bg, text, 0.48)
    base = 'fill="none" stroke-linecap="square" stroke-linejoin="miter"'

    s_part = g.get("s", "")
    p_part = g.get("p", "")
    f_part = g.get("f", "")
    a_part = g.get("a", "")
    nodes = g.get("n", ())

    if look == "blueprint":
        plane = f'<g fill="{accent}" fill-opacity="0.14" stroke="none">{s_part}</g>' if s_part else ""
        body = (
            f'<g stroke="{muted}" stroke-width="1.1" opacity="0.48" {base}>'
            f'<path d="M2,6 L2,2 L6,2 M58,2 L62,2 L62,6 M2,58 L2,62 L6,62 M58,62 L62,62 L62,58" />'
            f'<line x1="32" y1="1" x2="32" y2="4" /><line x1="32" y1="60" x2="32" y2="63" />'
            f'</g>'
            f'<g transform="translate(32 32) scale(1.06) translate(-32 -32)">'
            f'{plane}'
            f'<g stroke="{accent}" stroke-width="1.75" {base}>{p_part}</g>'
            f'<g stroke="{text}" stroke-width="1.25" opacity="0.82" {base}>{f_part}</g>'
            f'<g stroke="{sec}" stroke-width="1.85" {base}>{a_part}</g>'
            f'</g>'
        )
    elif look == "reticle":
        body = (
            f'<g stroke="{accent}" stroke-width="1.35" opacity="0.78" {base}>'
            f'<polyline points="2,10 2,2 10,2" />'
            f'<polyline points="54,2 62,2 62,10" />'
            f'<polyline points="2,54 2,62 10,62" />'
            f'<polyline points="54,62 62,62 62,54" />'
            f'</g>'
            f'<circle cx="59" cy="5" r="1.2" fill="{sec}" />'
            f'<g transform="translate(32 32) scale(0.98) translate(-32 -32)">'
            f'<g stroke="{wire_grey}" stroke-width="1.75" {base}>{p_part}</g>'
            f'<g stroke="{muted}" stroke-width="1.25" {base}>{f_part}</g>'
            f'<g stroke="{sec}" stroke-width="1.85" {base}>{a_part}</g>'
            f'</g>'
        )
    elif look == "pcb":
        panel_bg = mix(bg, accent, 0.08) if light else mix(bg, "#000000", 0.30)
        pads = "".join(
            f'<circle cx="{x}" cy="{y}" r="2.2" fill="{bg}" stroke="{accent}" stroke-width="1.3" />'
            for x, y in nodes
        )
        body = (
            f'<polygon points="12,3 52,3 61,12 61,52 52,61 12,61 3,52 3,12" '
            f'fill="{panel_bg}" stroke="{accent}" stroke-width="1.1" stroke-opacity="0.55" />'
            f'<g stroke="{muted}" stroke-width="0.75" opacity="0.25">'
            f'<line x1="3" y1="32" x2="61" y2="32" /><line x1="32" y1="3" x2="32" y2="61" />'
            f'</g>'
            f'<g transform="translate(32 32) scale(0.88) translate(-32 -32)">'
            f'<g stroke="{accent}" stroke-width="1.75" {base}>{p_part}</g>'
            f'<g stroke="{text}" stroke-width="1.35" opacity="0.88" {base}>{f_part}</g>'
            f'<g stroke="{sec}" stroke-width="1.85" {base}>{a_part}</g>'
            f'{pads}'
            f'</g>'
        )
    elif look == "scope":
        screen_bg = mix(bg, text, 0.10) if light else "#04070b"
        body = (
            f'<polygon points="9,4 55,4 60,9 60,55 55,60 9,60 4,55 4,9" '
            f'fill="{screen_bg}" stroke="{accent}" stroke-width="1.2" stroke-opacity="0.58" />'
            f'<g stroke="{accent}" stroke-width="0.65" opacity="0.20">'
            f'<line x1="4" y1="20" x2="60" y2="20" /><line x1="4" y1="32" x2="60" y2="32" /><line x1="4" y1="44" x2="60" y2="44" />'
            f'<line x1="20" y1="4" x2="20" y2="60" /><line x1="32" y1="4" x2="32" y2="60" /><line x1="44" y1="4" x2="44" y2="60" />'
            f'</g>'
            f'<g transform="translate(32 32) scale(0.90) translate(-32 -32)">'
            f'<g opacity="0.34" {base}>'
            f'<g stroke="{accent}" stroke-width="3.0">{p_part}</g>'
            f'<g stroke="{accent}" stroke-width="2.4">{f_part}</g>'
            f'<g stroke="{sec}" stroke-width="3.2">{a_part}</g>'
            f'</g>'
            f'<g stroke="{accent}" stroke-width="1.5" {base}>{p_part}</g>'
            f'<g stroke="{accent}" stroke-width="1.15" opacity="0.72" {base}>{f_part}</g>'
            f'<g stroke="{sec}" stroke-width="1.65" {base}>{a_part}</g>'
            f'</g>'
        )
    elif look == "stencil":
        dashed_p = re.sub(r'<(path|rect|circle|ellipse|polygon|polyline|line)\s', r'<\1 stroke-dasharray="14 2.6" ', p_part)
        body = (
            f'<g stroke="{muted}" stroke-width="1.25" opacity="0.65" {base}>'
            f'<line x1="5" y1="4" x2="49" y2="4" />'
            f'<line x1="54" y1="4" x2="59" y2="4" stroke="{sec}" />'
            f'<line x1="5" y1="60" x2="59" y2="60" />'
            f'</g>'
            f'<g transform="translate(32 32) scale(0.95) translate(-32 -32)">'
            f'<g stroke="{wire_grey}" stroke-width="1.85" {base}>{dashed_p}</g>'
            f'<g stroke="{accent}" stroke-width="1.35" {base}>{f_part}</g>'
            f'<g stroke="{sec}" stroke-width="2.0" {base}>{a_part}</g>'
            f'</g>'
        )
    else:  # cad
        body = (
            f'<g transform="translate(32 32) scale(1.02) translate(-32 -32)">'
            f'<g transform="translate(2.8 2.8)" opacity="0.52">'
            f'<g stroke="{sec}" stroke-width="1.15" {base}>{p_part}{f_part}</g>'
            f'</g>'
            f'<g stroke="{accent}" stroke-width="1.65" {base}>{p_part}</g>'
            f'<g stroke="{text}" stroke-width="1.25" opacity="0.90" {base}>{f_part}</g>'
            f'<g stroke="{sec}" stroke-width="1.8" {base}>{a_part}</g>'
            f'</g>'
        )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="128" height="128" viewBox="0 0 64 64">{body}</svg>\n'
    )


def render_app_plate(look, palette, inner_svg="", color=None, embedded_href=None, uid="app"):
    """Render an application icon inside the chosen look's plate."""
    accent = color or palette["accent"]
    sec = _secondary(palette)
    text = palette["text"]
    bg = palette["bg"]
    wire_grey = mix(bg, text, 0.48)
    defs, body, _, y_off = _plate(look, palette, primary=accent, uid=uid, is_app=True)
    scale, pad = _app_scale_and_pad(look)
    if embedded_href:
        span = 128 - pad * 2
        y = pad + (3 if look == "terminal" else 0)
        body += f'<image x="{pad}" y="{y}" width="{span}" height="{span}" preserveAspectRatio="xMidYMid meet" href="{embedded_href}"/>'
    elif inner_svg:
        gx = (128 - 24 * scale) / 2
        gy = (128 - 24 * scale) / 2 + y_off
        if look in GREY_LOOKS:
            primary_col, secondary_col = wire_grey, sec
        elif look == "blueprint":
            primary_col, secondary_col = mix(text, accent, 0.45), sec
        elif look == "scope":
            primary_col, secondary_col = (accent if palette["light"] else mix(accent, "#ffffff", 0.35)), sec
        elif look == "cad":
            primary_col, secondary_col = accent, text
        elif look == "terminal":
            primary_col, secondary_col = accent, text
        elif look in ("hud", "wire", "pcb"):
            primary_col, secondary_col = accent, sec
        else:
            primary_col, secondary_col = text, accent
        content = inner_svg.replace("{C1}", primary_col).replace("{C2}", secondary_col).replace("{BG}", bg)
        if look == "cad":
            ghost = inner_svg.replace("{C1}", sec).replace("{C2}", sec).replace("{BG}", "none")
            body += placed(f'<g transform="translate(2.4 2.4)" opacity="0.68">{ghost}</g>{content}', gx, gy, scale)
        elif look == "scope":
            glow = re.sub(
                r'stroke-width="[0-9.]+"',
                'stroke-width="3.2"',
                inner_svg.replace("{C1}", primary_col).replace("{C2}", secondary_col).replace("{BG}", "none"),
            )
            body += placed(f'<g opacity="0.40">{glow}</g>{content}', gx, gy, scale)
        elif look == "stencil":
            dashed = re.sub(r'<(path|rect|circle|ellipse|polygon)\s', r'<\1 stroke-dasharray="4.5 1.4" ', content)
            body += placed(dashed, gx, gy, scale)
        else:
            body += placed(content, gx, gy, scale)
    return svg(body, defs)


def _folder_scale(look):
    if look in ("blueprint", "reticle", "cad"):
        return 4.15
    if look == "stencil":
        return 3.85
    if look in ("pcb", "scope"):
        return 3.55
    if look == "wire":
        return 3.55
    return 2.75


def _render_folder(look, spec, palette, size):
    col = spec_colour(spec, palette)
    text = palette["text"]
    sec = _secondary(palette)
    bg = palette["bg"]
    wire_grey = mix(bg, text, 0.48)
    stroke_col = wire_grey if look in GREY_LOOKS else col
    sw = _w(3.6 if look in WIRE_LOOKS else 3.2, size, 1.35)
    uid = f"f-{abs(hash(str(spec))) % 99999}"
    defs, body, _, y_off = _plate(look, palette, primary=col, uid=uid)
    scale = _folder_scale(look)
    fx = (128 - 24 * scale) / 2
    fy = (128 - 24 * scale) / 2 + y_off
    folder_d = "M3 7.5a1 1 0 011-1h5l2 2h9a1 1 0 011 1V19a1 1 0 01-1 1H4a1 1 0 01-1-1V7.5z"
    fill_attr = f'fill="{col}" fill-opacity="0.14"' if look == "glass" else (f'fill="{col}" fill-opacity="0.09"' if look == "blueprint" else 'fill="none"')
    dash_attr = ' stroke-dasharray="5 1.1"' if look == "stencil" else ""
    base_path = f'<path d="{folder_d}" {fill_attr} stroke="{stroke_col}" stroke-width="{sw / scale:.3f}" stroke-linejoin="round"{dash_attr}/>'
    inner = ""
    if look == "cad":
        inner += f'<g transform="translate(2.4 2.4)" opacity="0.68"><path d="{folder_d}" fill="none" stroke="{sec}" stroke-width="{sw / scale:.3f}" stroke-linejoin="round"/></g>'
    elif look == "scope":
        inner += f'<g opacity="0.40"><path d="{folder_d}" fill="none" stroke="{stroke_col}" stroke-width="{(sw * 2.2) / scale:.3f}" stroke-linejoin="round"/></g>'
    inner += base_path
    m = spec.get("mark")
    if m and _px(size) >= 22:
        mark_col = sec if look in GREY_LOOKS else (text if not palette["light"] else col)
        inner += mark(m, palette, 7.6, 10.2, 0.36, sw, mark_col if not m.startswith("brand:") else sec, on_light=palette["light"])
    body += placed(inner, fx, fy, scale)
    return svg(body, defs)


def _render_file(look, spec, palette, size):
    col = spec_colour(spec, palette)
    text = palette["text"]
    sec = _secondary(palette)
    bg = palette["bg"]
    wire_grey = mix(bg, text, 0.48)
    stroke_col = wire_grey if look in GREY_LOOKS else col
    sw = _w(3.5 if look in WIRE_LOOKS else 3.0, size, 1.25)
    uid = f"d-{abs(hash(str(spec))) % 99999}"
    defs, body, _, y_off = _plate(look, palette, primary=col, uid=uid)
    px = _px(size)
    if look in WIRE_LOOKS:
        page = "M28 16h44l28 28v68H28V16z"
        fold = "M72 16v28h28"
        ty = 86
        fs = 26
    else:
        page = "M36 22h36l22 22v62H36V22z"
        fold = "M72 22v22h22"
        ty = 82 + y_off
        fs = 21
    body += f'<g transform="translate(0 {y_off if look not in WIRE_LOOKS else 0:g})">'
    fill_attr = f'fill="{col}" fill-opacity="0.14"' if look == "glass" else (f'fill="{col}" fill-opacity="0.09"' if look == "blueprint" else 'fill="none"')
    dash_attr = ' stroke-dasharray="10 2.5"' if look == "stencil" else ""
    if look == "cad":
        body += f'<g transform="translate(10 10)" opacity="0.68"><path d="{page}" fill="none" stroke="{sec}" stroke-width="{sw:.2f}" stroke-linejoin="round"/><path d="{fold}" fill="none" stroke="{sec}" stroke-width="{sw:.2f}" stroke-linejoin="round"/></g>'
    elif look == "scope":
        body += f'<g opacity="0.40"><path d="{page}" fill="none" stroke="{stroke_col}" stroke-width="{sw * 2.2:.2f}" stroke-linejoin="round"/><path d="{fold}" fill="none" stroke="{stroke_col}" stroke-width="{sw * 2.2:.2f}" stroke-linejoin="round"/></g>'
    body += f'<path d="{page}" {fill_attr} stroke="{stroke_col}" stroke-width="{sw:.2f}" stroke-linejoin="round"{dash_attr}/>'
    body += f'<path d="{fold}" fill="none" stroke="{stroke_col}" stroke-width="{sw:.2f}" stroke-linejoin="round"/>'
    body += '</g>'
    lbl = (spec.get("label") or "").upper()[:4]
    m = spec.get("mark")
    if px >= 22:
        if lbl and (not m or not m.startswith("lang:")):
            if look == "terminal":
                lbl = f">{lbl}"
            body += (
                f'<text x="64" y="{ty:.1f}" text-anchor="middle" font-family="JetBrains Mono,monospace" '
                f'font-size="{fs}" font-weight="800" fill="{sec if look in GREY_LOOKS else (text if look == "glass" else col)}">{lbl}</text>'
            )
        elif m:
            ms = 1.9 if look in WIRE_LOOKS else 1.45
            mx = (128 - 24 * ms) / 2
            my = 58 + y_off
            body += mark(m, palette, mx, my, ms, sw, sec if look in GREY_LOOKS else (col if not palette["light"] else text), on_light=palette["light"])
    return svg(body, defs)


def _render_symbol(look, spec, palette, size):
    col = spec_colour(spec, palette)
    text = palette["text"]
    sec = _secondary(palette)
    bg = palette["bg"]
    stroke_col = mix(bg, text, 0.48) if look in GREY_LOOKS else col
    sw = _w(3.6 if look in WIRE_LOOKS else 3.2, size, 1.35)
    uid = f"s-{abs(hash(str(spec))) % 99999}"
    defs, body, _, y_off = _plate(look, palette, primary=col, uid=uid)
    m = spec.get("mark") or spec.get("glyph") or "file"
    scale = 3.55 if look in ("blueprint", "reticle", "cad") else (3.2 if look in WIRE_LOOKS else 2.55)
    gx = (128 - 24 * scale) / 2
    gy = (128 - 24 * scale) / 2 + y_off
    if look == "cad":
        body += mark(m, palette, gx + 10.0, gy + 10.0, scale, sw, sec, on_light=palette["light"]).replace('<g ', '<g opacity="0.68" ', 1)
    elif look == "scope":
        body += mark(m, palette, gx, gy, scale, sw * 2.2, stroke_col, on_light=palette["light"]).replace('<g ', '<g opacity="0.40" ', 1)
    body += mark(m, palette, gx, gy, scale, sw, stroke_col, on_light=palette["light"])
    return svg(body, defs)


def render(look, spec, palette, size):
    kind = spec.get("kind")
    if kind == "folder":
        return _render_folder(look, spec, palette, size)
    if kind == "file":
        return _render_file(look, spec, palette, size)
    return _render_symbol(look, spec, palette, size)
