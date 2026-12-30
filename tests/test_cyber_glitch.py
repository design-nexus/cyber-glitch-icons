import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from cyber_glitch import apps, build, cli, looks, palette


class CyberGlitchIconsTest(unittest.TestCase):
    def test_all_looks_render_valid_svg_dark_and_light(self):
        specs = [
            {"kind": "folder", "colour": "accent", "mark": "code"},
            {"kind": "file", "colour": "amber", "label": "RS", "mark": "lang:rust"},
            {"kind": "file", "colour": "red", "label": "PDF"},
            {"kind": "symbol", "colour": "pink", "mark": "shield"},
        ]
        for pal in (palette.NYX_DARK, palette.NYX_LIGHT):
            for look in looks.LOOKS:
                for spec in specs:
                    for size in (16, 24, 48, "scalable"):
                        svg_text = looks.render(look, spec, pal, size)
                        root = ET.fromstring(svg_text)
                        self.assertEqual(root.attrib["viewBox"], "0 0 128 128")

    def test_apps_curated_and_stock_embedding(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            desk = d / "apps"
            out = d / "out"
            desk.mkdir()
            # Curated app
            (desk / "caido.desktop").write_text("[Desktop Entry]\nName=Caido\nIcon=caido-desktop\n")
            # Custom stock SVG app
            stock = d / "custom-tool.svg"
            stock.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><circle cx="12" cy="12" r="8"/></svg>')
            (desk / "custom.desktop").write_text(f"[Desktop Entry]\nName=Custom\nIcon={stock}\n")
            count = apps.generate_app_icons("terminal", palette.NYX_DARK, out, dirs=[desk])
            self.assertEqual(count, 4)
            caido_svg = (out / "caido-desktop.svg").read_text()
            custom_svg = (out / "custom-tool.svg").read_text()
            ET.fromstring(caido_svg)
            ET.fromstring(custom_svg)
            ET.fromstring((out / "dock-apps.svg").read_text())
            ET.fromstring((out / "dock-security.svg").read_text())
            self.assertTrue(
                "data:image/png;base64," in custom_svg or "data:image/svg+xml;base64," in custom_svg
            )

    def test_wireframe_looks_use_64x64_sharp_glyphs(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            desk = d / "apps"
            desk.mkdir()
            (desk / "term.desktop").write_text("[Desktop Entry]\nName=Term\nIcon=omarchy-terminal\n")
            (desk / "settings.desktop").write_text("[Desktop Entry]\nName=Settings\nIcon=nyx-settings\n")
            for look in ("blueprint", "reticle", "pcb", "scope", "stencil", "cad"):
                out = d / f"out-{look}"
                count = apps.generate_app_icons(look, palette.NYX_DARK, out, dirs=[desk])
                self.assertEqual(count, 4)
                for name in ("omarchy-terminal.svg", "nyx-settings.svg", "dock-apps.svg", "dock-security.svg"):
                    svg_text = (out / name).read_text()
                    root = ET.fromstring(svg_text)
                    self.assertEqual(root.attrib["viewBox"], "0 0 64 64")

    def test_manifest_matches_themes(self):
        m = cli.manifest_dict()
        self.assertEqual(m["id"], "Cyber-Glitch")
        self.assertTrue(m["manages_dock"])
        self.assertEqual([lk["id"] for lk in m["looks"]], list(build.THEMES.keys()))
        self.assertEqual([lk["dir"] for lk in m["looks"]], [d for d, _ in build.THEMES.values()])
        self.assertIn("downloads", m["dock_icons"])
        self.assertIn("dock_apps", m["dock_icons"])

    def test_third_party_apps_use_real_logos(self):
        for app in ("firefox", "chromium", "vscode", "zed", "nvim", "claude-desktop", "antigravity", "obsidian", "wireshark", "tailscale"):
            self.assertNotIn(app, apps.APP_GLYPH_MAP)

    def test_build_creates_all_themes(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)
            counts = build.build(palette.NYX_DARK, out, include_apps=False)
            self.assertEqual(set(counts.keys()), set(looks.LOOKS))
            for look, (folder, _) in build.THEMES.items():
                self.assertTrue((out / folder / "index.theme").is_file())
                self.assertTrue((out / folder / "cyber-glitch-icons.json").is_file())
            self.assertTrue((out / "Cyber-Glitch" / "symbolic").is_dir())


if __name__ == "__main__":
    unittest.main()
