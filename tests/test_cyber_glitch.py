import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from cyber_glitch import apps, build, looks, palette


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

    def test_build_creates_all_four_themes(self):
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
