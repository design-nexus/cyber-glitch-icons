# Cyber-Glitch Icons

Theme-reactive Linux icon generator for **NyxOS** and **Omarchy**, with four switchable looks and automatic app icon generation.

## Looks

| Look | Theme Folder | Style |
| --- | --- | --- |
| `terminal` *(default)* | `Cyber-Glitch` | Scanline Terminal: pitch-black CRT tile, scanlines, top-left status pips, phosphor glyph |
| `hud` | `Cyber-Glitch-HUD` | Sharp HUD: matte dark tile, micro corner brackets, dual-tone glyph |
| `wire` | `Cyber-Glitch-Wire` | Neon Wire: bare dual-tone geometric line glyphs (no background box) |
| `glass` | `Cyber-Glitch-Glass` | Glass Prism: frosted squircle, diagonal sheen, gradient rim |

## Features

- **Theme-reactive:** rebuilds automatically from Omarchy's active `colors.toml` on every theme change (dark and light themes supported).
- **Automatic app icons:** curated vector glyphs for core/security apps (Tern, Browser, Caido, Ghidra, Sealwax, OmaCal, Settings, Glimpse, VS Code, Wireshark, etc.) and automatic plate-wrapping for any newly installed app's `.desktop` icon.
- **Complete coverage:** folders, 50+ code/file types, devices, status, and ~460 symbolic UI icons inherited from `Cyber-Glitch`.
- **Settings integration:** switch looks directly inside **Settings → Appearance → Icons → Cyber-Glitch**.

## Commands

```sh
cyber-glitch-icons install [--look terminal|hud|wire|glass]
cyber-glitch-icons look terminal|hud|wire|glass|off
cyber-glitch-icons refresh [--palette FILE] [--quiet]
cyber-glitch-icons apps [--quiet]
cyber-glitch-icons follow on|off
cyber-glitch-icons folders [--reset]
cyber-glitch-icons build --out DIR [--no-apps]
cyber-glitch-icons status
cyber-glitch-icons remove
```

## Tests

```sh
python3 -m unittest discover -s tests
```
