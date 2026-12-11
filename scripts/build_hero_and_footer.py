#!/usr/bin/env python3
"""Deterministic generator for Naman MP's 8-bit arcade GitHub Profile SVGs.

Generates 6 repo-hosted SVGs (dark + light pairs) with strict monochrome warm
Pitch Black + Heavy Cream / Warm Beige styling, zero chromatic color accents,
zero pulsing status LEDs, zero blinking cursors, zero <foreignObject>/<script>,
and full `@media (prefers-reduced-motion: reduce)` still-frame support:

  1. assets/hero-arcade-{dark,light}.svg      (viewBox="0 0 900 250")
  2. assets/console-card-{dark,light}.svg     (viewBox="0 0 900 285")
  3. assets/runtime-footer-{dark,light}.svg   (viewBox="0 0 900 145")
"""

from __future__ import annotations

import os
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Iterable, List, Sequence, Tuple
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"

MONO_FONT = (
    "ui-monospace, 'SFMono-Regular', 'Cascadia Code', Menlo, Consolas, "
    "'Liberation Mono', monospace"
)

# ---------------------------------------------------------------------------
# Strict Shared Color Palettes (ZERO chromatic accents)
# ---------------------------------------------------------------------------
PALETTES: Dict[str, Dict[str, str]] = {
    "dark": {
        "plate": "#000000",
        "panel": "#0D0C0A",
        "track": "#1A1815",
        "track_alt": "#13110E",
        "bevel": "#26231E",
        "border_dim": "#3B362E",
        "mid": "#5E5648",
        "muted": "#A69B87",
        "secondary": "#D8CCB2",
        "ink": "#F5EFE0",
        "bright": "#FFFDF5",
        # Focal warm cream-to-beige linearGradient stops
        "grad_0": "#FFFDF5",
        "grad_1": "#EDE2C6",
        "grad_2": "#C4B392",
        # Shimmer highlight sweep
        "shimmer": "#FFFDF5",
        # Inverted text on focal gradient badge
        "badge_text": "#000000",
        # Sprite palette tokens (dark mode)
        "sp_O": "#000000",  # deepest cavity / visor
        "sp_D": "#1A1815",  # visor glass / deep shadow
        "sp_M": "#5E5648",  # mid shadow / metal accent
        "sp_S": "#A69B87",  # muted trim / wheels
        "sp_b": "#D8CCB2",  # warm beige main armor/body
        "sp_I": "#F5EFE0",  # crisp heavy cream outline/rim
        "sp_H": "#FFFDF5",  # bright cream visor eyes
        "sp_G": "url(#focal-grad)",  # focal gradient emblem
    },
    "light": {
        "plate": "#F5EFE0",
        "panel": "#EDE4CE",
        "track": "#DFD4BA",
        "track_alt": "#E7DEC8",
        "bevel": "#CFC2A5",
        "border_dim": "#B5A78C",
        "mid": "#7D7362",
        "muted": "#4D463B",
        "secondary": "#24211C",
        "ink": "#000000",
        "bright": "#000000",
        # Focal pitch-black-to-charcoal linearGradient stops
        "grad_0": "#000000",
        "grad_1": "#2E2921",
        "grad_2": "#5E5443",
        # Shimmer highlight sweep
        "shimmer": "#F5EFE0",
        # Inverted text on focal gradient badge
        "badge_text": "#F5EFE0",
        # Sprite palette tokens (light mode — Game Boy Pocket ink on cream)
        "sp_O": "#000000",  # deep black visor cavity
        "sp_D": "#24211C",  # dark charcoal visor glass / boots
        "sp_M": "#4D463B",  # rich espresso mid-tone
        "sp_S": "#7D7362",  # warm taupe trim / wheels
        "sp_b": "#D5C8AC",  # warm parchment armor fill
        "sp_I": "#000000",  # crisp pitch-black ink silhouette
        "sp_H": "#FFFDF5",  # bright cream eyes inside pitch-black visor
        "sp_G": "url(#focal-grad)",  # focal gradient emblem
    },
}

# Allowed hex codes across both themes (strict monochrome verification)
ALLOWED_HEX = {
    v.upper()
    for pal in PALETTES.values()
    for v in pal.values()
    if v.startswith("#")
}

# ---------------------------------------------------------------------------
# Custom Mathematical 7x9 / 9x9 Chunky Arcade Pixel-Bitmap Font
# ---------------------------------------------------------------------------
BITMAP_FONT_9: Dict[str, List[str]] = {
    "N": [
        "1100011",
        "1110011",
        "1111011",
        "1101111",
        "1100111",
        "1100011",
        "1100011",
        "1100011",
        "1100011",
    ],
    "A": [
        "0011100",
        "0111110",
        "1100011",
        "1100011",
        "1111111",
        "1111111",
        "1100011",
        "1100011",
        "1100011",
    ],
    "M": [
        "110000011",
        "111000111",
        "111101111",
        "110111011",
        "110010011",
        "110000011",
        "110000011",
        "110000011",
        "110000011",
    ],
    "P": [
        "1111110",
        "1111111",
        "1100011",
        "1100011",
        "1111111",
        "1111110",
        "1100000",
        "1100000",
        "1100000",
    ],
    " ": [
        "00000",
        "00000",
        "00000",
        "00000",
        "00000",
        "00000",
        "00000",
        "00000",
        "00000",
    ],
}


# ---------------------------------------------------------------------------
# Original 8-Bit Pixel Art Sprite Grids (ASCII art -> crisp RLE SVG paths)
# ---------------------------------------------------------------------------
# Hero Left: Floating Autonomous Agent Bot (18x18)
SPRITE_HERO_AGENT: List[str] = [
    "......M....M......",
    ".......I..I.......",
    "....IIIIIIIIII....",
    "...IbbbbbbbbbbI...",
    "..IbOOOOOOOOOObI..",
    "..IbOODDDDDDOObI..",
    "..IbODHHDDHHDObI..",
    "..IbODHHDDHHDObI..",
    "..IbOODDDDDDOObI..",
    "..IbOOOOOOOOOObI..",
    "...IbbbbbbbbbbI...",
    "....IIIIIIIIII....",
    ".II..IbbGGbbI..II.",
    ".IS..IbGGGGbI..SI.",
    ".II..IbbGGbbI..II.",
    ".....IIIIIIII.....",
    "......II..II......",
    "......M....M......",
]

# Hero Right: Micro-Rover / Robotics Sensor Bot (18x16, facing left toward center)
SPRITE_HERO_ROVER: List[str] = [
    "..............M...",
    "....IIII......I...",
    "...IbOObI.....I...",
    "...IbHObI.....I...",
    "....IIII......I...",
    ".....II.......I...",
    "..IIIIIIIIIIIIII..",
    ".IbbbbbbbbbbbbbbI.",
    ".IbMMbbGGGGbbOObI.",
    ".IbMMbbGGGGbbHObI.",
    ".IbbbbbbbbbbbbbbI.",
    "..IIIIIIIIIIIIII..",
    "..II....II....II..",
    ".IMMI..IMMI..IMMI.",
    ".IMbI..IMbI..IMbI.",
    "..II....II....II..",
]

# Console Card Left: Detailed Original 8-Bit Mecha-Agent / Robotics Builder (24x26)
SPRITE_MECHA_BUILDER: List[str] = [
    "................M.......",
    "................I.......",
    ".......IIIIIIIIII.......",
    "......IbbbbbbbbbbI......",
    ".....IbOOOOOOOOOObI.....",
    "....IIbODDDDDDDDObII....",
    "....ISbODHHDDHHDObSI....",
    "....IIbODHHDDHHDObII....",
    ".....IbOOOOOOOOOObI.....",
    "......IbbbbbbbbbbI......",
    ".II.II..IIIIIIII........",
    ".IbbbI.ISSSSSSSSI.......",
    "..IbI..IbbbbbbbbI.......",
    "...I..IbbbGGGGbbbI......",
    "...I..IbbbGGGGbbbI..II..",
    "..III.IbbbGGGGbbbI.IbbI.",
    "..IbIIIbbbbbbbbbbIIbbI..",
    "..III..IMMMMMMMMI..II...",
    ".......IbbISSIbbI.......",
    ".......IbbbbbbbbI.......",
    ".......IbbbIIbbbI.......",
    ".......IbbI..IbbI.......",
    ".......IbbI..IbbI.......",
    "......IMMMI..IMMMI......",
    "......IMMMI..IMMMI......",
    "......IIIII..IIIII......",
]

# Floating 4x4 neural cube hovering above Mecha-Builder's right hand (at grid offset x=19, y=9)
SPRITE_NEURAL_CUBE: List[str] = [
    ".II.",
    "IGGI",
    "IGGI",
    ".II.",
]

# Runtime Footer Track: Patrolling 8-Bit Micro-Rover facing RIGHT (18x10, p=2 -> 36x20px)
SPRITE_PATROL_ROVER: List[str] = [
    "..M...............",
    "..I.....IIII......",
    "..I....IbbbbI.....",
    "..I...IbOOHbI.....",
    ".IIIIIIIIIIIIIII..",
    "IbbGGGGGGGGGGbbbI.",
    "IbbbbbbbbbbbbbbbI.",
    ".IIIIIIIIIIIIIII..",
    "..IbbI.IbbI.IbbI..",
    "...II...II...II...",
]


# ---------------------------------------------------------------------------
# Geometry & Pixel Craft Helpers
# ---------------------------------------------------------------------------
def stepped_chamfer_polygon(x: int, y: int, w: int, h: int, step: int = 4) -> str:
    """Return SVG polygon points for an octagon-stepped 8-bit notched rectangle."""
    x0, y0 = x, y
    x1, y1 = x + w, y + h
    s = step
    pts = [
        (x0 + s, y0),
        (x1 - s, y0),
        (x1 - s, y0 + s),
        (x1, y0 + s),
        (x1, y1 - s),
        (x1 - s, y1 - s),
        (x1 - s, y1),
        (x0 + s, y1),
        (x0 + s, y1 - s),
        (x0, y1 - s),
        (x0, y0 + s),
        (x0 + s, y0 + s),
    ]
    return " ".join(f"{px},{py}" for px, py in pts)


def stepped_frame_paths(
    x: int,
    y: int,
    w: int,
    h: int,
    border: int = 4,
    fill: str | None = None,
    stroke: str = "#F5EFE0",
    inner_notches: bool = True,
) -> str:
    """Draw a crisp stepped 8-bit pixel frame (zero rounded rx corners).

    Uses pure axis-aligned pixel rectangles/polygons with shape-rendering='crispEdges'
    so corners have crisp 4px stepped cutouts like Undertale/Pokémon RPG boxes.
    """
    b = border
    parts: List[str] = []
    if fill is not None:
        pts = stepped_chamfer_polygon(x, y, w, h, step=b)
        parts.append(
            f'<polygon points="{pts}" fill="{fill}" shape-rendering="crispEdges"/>'
        )
    # 4 outer edges (shortened by `b` at each corner) + 4 inner corner step pixels
    d_segs = [
        f"M{x + b} {y}h{w - 2 * b}v{b}h-{w - 2 * b}z",  # top bar
        f"M{x + b} {y + h - b}h{w - 2 * b}v{b}h-{w - 2 * b}z",  # bottom bar
        f"M{x} {y + b}h{b}v{h - 2 * b}h-{b}z",  # left bar
        f"M{x + w - b} {y + b}h{b}v{h - 2 * b}h-{b}z",  # right bar
    ]
    if inner_notches:
        d_segs.extend(
            [
                f"M{x + b} {y + b}h{b}v{b}h-{b}z",  # top-left notch
                f"M{x + w - 2 * b} {y + b}h{b}v{b}h-{b}z",  # top-right notch
                f"M{x + b} {y + h - 2 * b}h{b}v{b}h-{b}z",  # bottom-left notch
                f"M{x + w - 2 * b} {y + h - 2 * b}h{b}v{b}h-{b}z",  # bottom-right notch
            ]
        )
    parts.append(
        f'<path d="{"".join(d_segs)}" fill="{stroke}" shape-rendering="crispEdges"/>'
    )
    return "\n  ".join(parts)


def rle_grid_paths(
    grid: Sequence[str],
    x0: int,
    y0: int,
    pixel_size: int,
    color_map: Dict[str, str],
) -> str:
    """Convert an ASCII pixel grid into compact RLE-merged <path> elements by color."""
    if not grid:
        return ""
    width = len(grid[0])
    for idx, row in enumerate(grid):
        if len(row) != width:
            raise ValueError(
                f"Sprite row {idx} has length {len(row)}, expected {width}"
            )

    by_color: Dict[str, List[str]] = {}
    p = pixel_size
    for ry, row in enumerate(grid):
        cx = 0
        while cx < width:
            ch = row[cx]
            if ch == "." or ch == " " or ch not in color_map:
                cx += 1
                continue
            end = cx + 1
            while end < width and row[end] == ch:
                end += 1
            fill = color_map[ch]
            px = x0 + cx * p
            py = y0 + ry * p
            pw = (end - cx) * p
            by_color.setdefault(fill, []).append(f"M{px} {py}h{pw}v{p}h-{pw}z")
            cx = end

    elems = []
    for fill, segs in by_color.items():
        elems.append(
            f'<path d="{"".join(segs)}" fill="{fill}" shape-rendering="crispEdges"/>'
        )
    return "\n    ".join(elems)


def bitmap_wordmark_path(
    text: str,
    x0: int,
    y0: int,
    pixel_size: int,
    gap: int = 2,
) -> Tuple[str, int, int]:
    """Build a single unified SVG path string for custom 7x9/9x9 bitmap text.

    Returns (path_d, total_px_width, total_px_height).
    """
    p = pixel_size
    segs: List[str] = []
    cursor_col = 0
    height_rows = 9
    for idx, ch in enumerate(text):
        glyph = BITMAP_FONT_9[ch]
        gw = len(glyph[0])
        for ry, row in enumerate(glyph):
            cx = 0
            while cx < gw:
                if row[cx] != "1":
                    cx += 1
                    continue
                end = cx + 1
                while end < gw and row[end] == "1":
                    end += 1
                px = x0 + (cursor_col + cx) * p
                py = y0 + ry * p
                pw = (end - cx) * p
                segs.append(f"M{px} {py}h{pw}v{p}h-{pw}z")
                cx = end
        cursor_col += gw
        if idx < len(text) - 1:
            if ch != " " and text[idx + 1] != " ":
                cursor_col += gap
    return "".join(segs), cursor_col * p, height_rows * p


def sprite_color_map(pal: Dict[str, str]) -> Dict[str, str]:
    return {
        "O": pal["sp_O"],
        "D": pal["sp_D"],
        "M": pal["sp_M"],
        "S": pal["sp_S"],
        "b": pal["sp_b"],
        "I": pal["sp_I"],
        "H": pal["sp_H"],
        "G": pal["sp_G"],
    }


def pixel_star(cx: int, cy: int, color: str, dim_color: str, delay_s: float) -> str:
    """Create an 8-bit 4-point pixel star with 2-frame stepped twinkle."""
    # Base 4x4 center pixel (always visible in reduced-motion still frame)
    # Plus outer 4 cardinal arms (4x4 each) that twinkle via steps(2, end)
    arm_d = (
        f"M{cx - 2} {cy - 6}h4v4h-4z"
        f"M{cx - 2} {cy + 2}h4v4h-4z"
        f"M{cx - 6} {cy - 2}h4v4h-4z"
        f"M{cx + 2} {cy - 2}h4v4h-4z"
    )
    return (
        f'<g shape-rendering="crispEdges">'
        f'<rect x="{cx - 2}" y="{cy - 2}" width="4" height="4" fill="{color}"/>'
        f'<path class="star-arms" style="animation-delay:{delay_s:.2f}s" '
        f'd="{arm_d}" fill="{dim_color}"/>'
        f"</g>"
    )


def stepped_shadow(cx: int, cy: int, w: int, color: str, bob_class: str = "") -> str:
    """Crisp 2-tier 8-bit pixel shadow on floor below a bobbing sprite."""
    hw = w // 2
    iw = max(8, w - 16)
    ihw = iw // 2
    cls = f' class="{bob_class}"' if bob_class else ""
    d = (
        f"M{cx - hw} {cy}h{w}v4h-{w}z"
        f"M{cx - ihw} {cy - 2}h{iw}v8h-{iw}z"
    )
    return f'<path{cls} d="{d}" fill="{color}" shape-rendering="crispEdges"/>'


def focal_defs(pal: Dict[str, str], include_trail: bool = False) -> str:
    """Shared linearGradient defs for focal warm-cream/charcoal accent."""
    extra = ""
    if include_trail:
        extra = f"""
    <linearGradient id="trail-grad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{pal['grad_2']}" stop-opacity="0"/>
      <stop offset="45%" stop-color="{pal['grad_1']}" stop-opacity="0.35"/>
      <stop offset="85%" stop-color="{pal['grad_0']}" stop-opacity="0.72"/>
      <stop offset="100%" stop-color="{pal['grad_0']}" stop-opacity="0.92"/>
    </linearGradient>"""
    return f"""  <defs>
    <linearGradient id="focal-grad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{pal['grad_0']}"/>
      <stop offset="52%" stop-color="{pal['grad_1']}"/>
      <stop offset="100%" stop-color="{pal['grad_2']}"/>
    </linearGradient>
    <linearGradient id="focal-grad-h" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{pal['grad_0']}"/>
      <stop offset="52%" stop-color="{pal['grad_1']}"/>
      <stop offset="100%" stop-color="{pal['grad_2']}"/>
    </linearGradient>
    <linearGradient id="shimmer-grad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{pal['shimmer']}" stop-opacity="0"/>
      <stop offset="42%" stop-color="{pal['shimmer']}" stop-opacity="0.32"/>
      <stop offset="50%" stop-color="{pal['shimmer']}" stop-opacity="0.62"/>
      <stop offset="58%" stop-color="{pal['shimmer']}" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="{pal['shimmer']}" stop-opacity="0"/>
    </linearGradient>{extra}
  </defs>"""


# ---------------------------------------------------------------------------
# 1. Hero Arcade Banner (viewBox="0 0 900 250")
# ---------------------------------------------------------------------------
def build_hero_svg(theme: str) -> str:
    pal = PALETTES[theme]
    cmap = sprite_color_map(pal)

    # Calculate centered wordmark path
    wm_probe, wm_w, wm_h = bitmap_wordmark_path("NAMAN MP", 0, 0, pixel_size=6, gap=2)
    wm_x = (900 - wm_w) // 2
    wm_y = 54
    wm_path, _, _ = bitmap_wordmark_path("NAMAN MP", wm_x, wm_y, pixel_size=6, gap=2)
    wm_shadow_path, _, _ = bitmap_wordmark_path(
        "NAMAN MP", wm_x + 4, wm_y + 4, pixel_size=6, gap=2
    )
    wm_shadow2_path, _, _ = bitmap_wordmark_path(
        "NAMAN MP", wm_x + 8, wm_y + 8, pixel_size=6, gap=2
    )

    # Build Sonic-style 8-bit checkered/circuit horizon tile (period = 48px, width = 960px)
    # Two adjacent copies (total 960px + 48px seamless scroll) clipped to inner floor
    tile_w = 48
    tiles_count = 20  # 20 * 48 = 960px (> 868px floor width + 48px shift!)
    floor_y = 200
    checker_dark_segs: List[str] = []
    checker_via_segs: List[str] = []
    rim_dash_segs: List[str] = []

    for i in range(tiles_count):
        tx = 16 + i * tile_w
        # Top horizon rim pixel dashes
        rim_dash_segs.append(f"M{tx} {floor_y}h32v4h-32z")
        rim_dash_segs.append(f"M{tx + 36} {floor_y}h8v4h-8z")
        # 2 rows of 16px-tall x 24px-wide checkered Sonic blocks
        # Row 0 (y=204..220): [tx..tx+24] shaded, [tx+24..tx+48] alt
        checker_dark_segs.append(f"M{tx} {floor_y + 4}h24v16h-24z")
        # Row 1 (y=220..236): [tx+24..tx+48] shaded, [tx..tx+24] alt
        checker_dark_segs.append(f"M{tx + 24} {floor_y + 20}h24v16h-24z")
        # Tiny PCB circuit vias & traces inside alternating squares
        checker_via_segs.append(f"M{tx + 8} {floor_y + 10}h8v4h-8z")
        checker_via_segs.append(f"M{tx + 32} {floor_y + 26}h8v4h-8z")
        checker_via_segs.append(f"M{tx + 34} {floor_y + 10}h4v4h-4z")
        checker_via_segs.append(f"M{tx + 10} {floor_y + 26}h4v4h-4z")

    # Background subtle static pixel star dots (sky texture)
    bg_dots = [
        (46, 56), (206, 44), (222, 114), (674, 44), (694, 112), (848, 56),
        (170, 148), (728, 146), (318, 42), (582, 42), (450, 38),
    ]
    bg_dots_d = "".join(f"M{x} {y}h4v4h-4z" for x, y in bg_dots)

    # 6 twinkling 4-point pixel stars in open sky regions
    stars_svg = "\n  ".join(
        [
            pixel_star(194, 62, pal["ink"], pal["muted"], 0.0),
            pixel_star(706, 62, pal["ink"], pal["muted"], 0.7),
            pixel_star(48, 118, pal["secondary"], pal["border_dim"], 1.3),
            pixel_star(852, 118, pal["secondary"], pal["border_dim"], 0.4),
            pixel_star(210, 166, pal["secondary"], pal["border_dim"], 1.0),
            pixel_star(690, 166, pal["secondary"], pal["border_dim"], 1.6),
        ]
    )

    # Hero Left Sprite (18x18 at p=4 -> 72x72) centered at x=106 (70..142), y=72..144
    left_sprite_svg = rle_grid_paths(SPRITE_HERO_AGENT, 74, 74, 4, cmap)
    # Hero Right Sprite (18x16 at p=4 -> 72x64) centered at x=790 (754..826), y=80..144
    right_sprite_svg = rle_grid_paths(SPRITE_HERO_ROVER, 754, 82, 4, cmap)

    # Subtitle ribbon bounds: x=192..708 (516px wide), y=126..158 (32px tall)
    ribbon_frame = stepped_frame_paths(
        192, 126, 516, 32, border=4, fill=pal["panel"], stroke=pal["border_dim"], inner_notches=False
    )

    # Decorative outer corner studs inside Undertale double-frame
    studs_d = (
        "M24 24h4v4h-4zM872 24h4v4h-4z"
        "M24 192h4v4h-4zM872 192h4v4h-4z"
    )

    outer_plate_pts = stepped_chamfer_polygon(0, 0, 900, 250, step=4)
    outer_border = stepped_frame_paths(
        0, 0, 900, 250, border=4, fill=None, stroke=pal["border_dim"], inner_notches=True
    )
    inner_rpg_frame = stepped_frame_paths(
        12, 12, 876, 226, border=4, fill=None, stroke=pal["ink"], inner_notches=True
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 250" width="900" height="250" role="img" aria-labelledby="hero-title hero-desc">
  <title id="hero-title">Naman MP — AI Agents, ROS 2 Robotics, Backend Systems</title>
  <desc id="hero-desc">8-bit retro arcade hero banner for Naman MP, B.Tech Applied AI student at Polaris School of Technology, Bengaluru (Class of 2030).</desc>
{focal_defs(pal)}
  <defs>
    <clipPath id="wordmark-clip">
      <path d="{wm_path}" shape-rendering="crispEdges"/>
    </clipPath>
    <clipPath id="floor-clip">
      <rect x="16" y="200" width="868" height="34"/>
    </clipPath>
  </defs>
  <style><![CDATA[
    .hud-txt {{
      font-family: {MONO_FONT};
      font-size: 10px;
      font-weight: 700;
      letter-spacing: 1.2px;
      fill: {pal['muted']};
    }}
    .ribbon-txt {{
      font-family: {MONO_FONT};
      font-size: 12.5px;
      font-weight: 700;
      letter-spacing: 1.4px;
      fill: {pal['ink']};
    }}
    .sub-txt {{
      font-family: {MONO_FONT};
      font-size: 10.5px;
      font-weight: 600;
      letter-spacing: 1.2px;
      fill: {pal['secondary']};
    }}
    @keyframes sprite-bob-a {{
      0%, 100% {{ transform: translateY(0px); }}
      50% {{ transform: translateY(-4px); }}
    }}
    @keyframes sprite-bob-b {{
      0%, 100% {{ transform: translateY(-4px); }}
      50% {{ transform: translateY(0px); }}
    }}
    @keyframes shadow-step {{
      0%, 100% {{ opacity: 0.72; }}
      50% {{ opacity: 0.38; }}
    }}
    @keyframes star-twinkle {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0.15; }}
    }}
    @keyframes horizon-scroll {{
      0% {{ transform: translateX(0px); }}
      100% {{ transform: translateX(-48px); }}
    }}
    @keyframes shimmer-sweep {{
      0%, 62% {{ transform: translateX(-160px); opacity: 0; }}
      70% {{ opacity: 1; }}
      92% {{ transform: translateX(580px); opacity: 1; }}
      100% {{ transform: translateX(580px); opacity: 0; }}
    }}
    .bob-left {{ animation: sprite-bob-a 1.2s steps(2, end) infinite; }}
    .bob-right {{ animation: sprite-bob-b 1.2s steps(2, end) infinite; }}
    .shadow-a {{ animation: shadow-step 1.2s steps(2, end) infinite; }}
    .shadow-b {{ animation: shadow-step 1.2s steps(2, end) 0.6s infinite; }}
    .star-arms {{ animation: star-twinkle 2.2s steps(2, end) infinite; }}
    .floor-strip {{ animation: horizon-scroll 1.6s steps(12, end) infinite; }}
    .wm-shimmer {{ transform: translateX(-160px); opacity: 0; animation: shimmer-sweep 6.4s linear infinite; }}
    @media (prefers-reduced-motion: reduce) {{
      *, *::before, *::after {{
        animation: none !important;
        transition: none !important;
      }}
    }}
  ]]></style>

  <!-- Opaque Stepped Plate & Double Undertale RPG Border -->
  <polygon points="{outer_plate_pts}" fill="{pal['plate']}" shape-rendering="crispEdges"/>
  {outer_border}
  <rect x="16" y="16" width="868" height="184" fill="{pal['plate']}" shape-rendering="crispEdges"/>
  <path d="{bg_dots_d}" fill="{pal['track']}" shape-rendering="crispEdges"/>
  <path d="{studs_d}" fill="{pal['border_dim']}" shape-rendering="crispEdges"/>

  <!-- Top Arcade HUD Header -->
  <text x="36" y="34" class="hud-txt">STAGE 01 // APPLIED AI &amp; ROBOTICS</text>
  <text x="864" y="34" text-anchor="end" class="hud-txt">BLR · NODE /NAMAN_MP</text>

  <!-- Twinkling 4-Point 8-Bit Pixel Stars -->
  {stars_svg}

  <!-- Left Sprite: Original 8-Bit Floating Autonomous Agent Bot -->
  {stepped_shadow(110, 162, 56, pal['track'], 'shadow-a')}
  <g class="bob-left">
    {left_sprite_svg}
  </g>

  <!-- Right Sprite: Original 8-Bit Micro-Rover / Robotics Sensor Bot -->
  {stepped_shadow(790, 162, 60, pal['track'], 'shadow-b')}
  <g class="bob-right">
    {right_sprite_svg}
  </g>

  <!-- Focal Pixel-Bitmap Wordmark: NAMAN MP -->
  <g shape-rendering="crispEdges">
    <path d="{wm_shadow2_path}" fill="{pal['track']}"/>
    <path d="{wm_shadow_path}" fill="{pal['border_dim']}"/>
    <path d="{wm_path}" fill="url(#focal-grad)"/>
    <g clip-path="url(#wordmark-clip)">
      <rect class="wm-shimmer" x="{wm_x}" y="{wm_y - 4}" width="112" height="{wm_h + 8}" fill="url(#shimmer-grad)"/>
    </g>
  </g>

  <!-- Crisp Subtitle Pixel Ribbon -->
  {ribbon_frame}
  <text x="450" y="147" text-anchor="middle" class="ribbon-txt">AI AGENTS&#160;&#160;·&#160;&#160;ROS 2 ROBOTICS&#160;&#160;·&#160;&#160;BACKEND SYSTEMS</text>
  <text x="450" y="182" text-anchor="middle" class="sub-txt">POLARIS SCHOOL OF TECHNOLOGY&#160;·&#160;BENGALURU&#160;·&#160;CLASS OF '30</text>

  <!-- Bottom Scrolling 8-Bit Sonic-Style Checkered Circuit Horizon -->
  <g clip-path="url(#floor-clip)">
    <rect x="16" y="200" width="868" height="34" fill="{pal['panel']}" shape-rendering="crispEdges"/>
    <g class="floor-strip" shape-rendering="crispEdges">
      <path d="{"".join(checker_dark_segs)}" fill="{pal['track']}"/>
      <path d="{"".join(checker_via_segs)}" fill="{pal['border_dim']}"/>
      <path d="{"".join(rim_dash_segs)}" fill="{pal['secondary']}"/>
    </g>
  </g>

  <!-- Crisp Inner Undertale Double Frame Drawn On Top -->
  {inner_rpg_frame}
</svg>
"""


# ---------------------------------------------------------------------------
# 2. ROS 2 x RPG Character Console Card (viewBox="0 0 900 285")
# ---------------------------------------------------------------------------
def build_console_card_svg(theme: str) -> str:
    pal = PALETTES[theme]
    cmap = sprite_color_map(pal)

    outer_plate_pts = stepped_chamfer_polygon(0, 0, 900, 285, step=4)
    outer_border = stepped_frame_paths(
        0, 0, 900, 285, border=4, fill=None, stroke=pal["border_dim"], inner_notches=True
    )
    inner_rpg_frame = stepped_frame_paths(
        12, 12, 876, 261, border=4, fill=None, stroke=pal["ink"], inner_notches=True
    )

    # Left Sprite Chamber: x=24..274 (250px wide), y=24..226 (202px tall)
    chamber_frame = stepped_frame_paths(
        24, 24, 250, 202, border=4, fill=pal["panel"], stroke=pal["border_dim"], inner_notches=False
    )

    # Subtle 12px retro battle-stage pixel grid behind Mecha-Builder sprite
    grid_segs: List[str] = []
    for gx in range(44, 260, 24):
        grid_segs.append(f"M{gx} 48v116h2v-116z")
    for gy in range(60, 164, 24):
        grid_segs.append(f"M36 {gy}h226v2h-226z")

    # Mecha-Builder sprite (24x26 at p=4 -> 96x104) centered at x=97, y=54
    builder_svg = rle_grid_paths(SPRITE_MECHA_BUILDER, 97, 54, 4, cmap)
    # Floating neural cube levitating cleanly above right palm (x=185, y=84) with clear air from helmet ear
    cube_svg = (
        rle_grid_paths(SPRITE_NEURAL_CUBE, 185, 84, 4, cmap)
        + f'\n    <path d="M189 103h2v2h-2zM197 101h2v2h-2z" fill="{pal["muted"]}" shape-rendering="crispEdges"/>'
    )

    # Right Readout Panel: x=286..876 (590px wide), y=24..226 (202px tall)
    right_frame = stepped_frame_paths(
        286, 24, 590, 202, border=4, fill=pal["panel"], stroke=pal["border_dim"], inner_notches=False
    )

    # Progress bar for ACTIVE QUEST: 22 discrete stepped pixel segments
    # Track box: x=422..766 (344px wide), y=111..125 (14px tall)
    # Segments: 22 segments x 12px wide + 3px gap = 327px (starting x=429, y=114, h=8)
    seg_x0 = 429
    seg_y = 114
    seg_w = 12
    seg_h = 8
    seg_step = 15
    total_segs = 22
    filled_static = 16  # 72% complete in default/reduced-motion still frame!

    # Background empty track slots (all 22)
    empty_seg_d = "".join(
        f"M{seg_x0 + i * seg_step} {seg_y}h{seg_w}v{seg_h}h-{seg_w}z"
        for i in range(total_segs)
    )
    # Default statically filled 16 segments (unified path for seamless focal gradient!)
    filled_seg_d = "".join(
        f"M{seg_x0 + i * seg_step} {seg_y}h{seg_w}v{seg_h}h-{seg_w}z"
        for i in range(filled_static)
    )
    # Two extra animated "actively building" stepped segments (indices 16 and 17)
    anim_seg_17_x = seg_x0 + 16 * seg_step
    anim_seg_18_x = seg_x0 + 17 * seg_step

    # Dotted pixel row dividers inside Right Panel (y=85, 134, 162, 190)
    row_div_segs: List[str] = []
    for dy in (85, 134, 162, 190):
        for dx in range(298, 864, 8):
            row_div_segs.append(f"M{dx} {dy}h4v2h-4z")

    # Bottom Undertale-Style Dialogue Strip: x=24..876 (852px wide), y=234..265 (31px tall)
    dialogue_frame = stepped_frame_paths(
        24, 234, 852, 31, border=4, fill=pal["plate"], stroke=pal["ink"], inner_notches=False
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 285" width="900" height="285" role="img" aria-labelledby="console-title console-desc">
  <title id="console-title">ROS 2 Node Info and 8-Bit RPG Character Sheet — /naman_mp</title>
  <desc id="console-desc">Hybrid ROS 2 node info and retro RPG character profile for Naman MP showing current quest Autonomous Business-Builder Agent, ROS 2 subscriptions, publications, and availability.</desc>
{focal_defs(pal)}
  <defs>
    <clipPath id="prog-clip">
      <path d="{filled_seg_d}" shape-rendering="crispEdges"/>
    </clipPath>
  </defs>
  <style><![CDATA[
    .ch-hdr {{
      font-family: {MONO_FONT};
      font-size: 9.5px;
      font-weight: 700;
      letter-spacing: 1.2px;
      fill: {pal['muted']};
    }}
    .badge-pri {{
      font-family: {MONO_FONT};
      font-size: 11px;
      font-weight: 800;
      letter-spacing: 1.1px;
      fill: {pal['badge_text']};
    }}
    .badge-sec {{
      font-family: {MONO_FONT};
      font-size: 10px;
      font-weight: 700;
      letter-spacing: 1.4px;
      fill: {pal['secondary']};
    }}
    .cmd-hdr {{
      font-family: {MONO_FONT};
      font-size: 12.5px;
      font-weight: 700;
      letter-spacing: 0.4px;
      fill: {pal['ink']};
    }}
    .cmd-tag {{
      font-family: {MONO_FONT};
      font-size: 9.5px;
      font-weight: 700;
      letter-spacing: 1px;
      fill: {pal['muted']};
    }}
    .lbl {{
      font-family: {MONO_FONT};
      font-size: 10.5px;
      font-weight: 700;
      letter-spacing: 0.8px;
      fill: {pal['muted']};
    }}
    .val {{
      font-family: {MONO_FONT};
      font-size: 10.5px;
      font-weight: 600;
      fill: {pal['ink']};
    }}
    .val-sub {{
      font-family: {MONO_FONT};
      font-size: 10.5px;
      font-weight: 600;
      fill: {pal['secondary']};
    }}
    .pill-txt {{
      font-family: {MONO_FONT};
      font-size: 9.5px;
      font-weight: 800;
      letter-spacing: 0.6px;
      fill: {pal['badge_text']};
    }}
    .pct-txt {{
      font-family: {MONO_FONT};
      font-size: 10px;
      font-weight: 700;
      letter-spacing: 0.8px;
      fill: {pal['secondary']};
    }}
    .dlg-txt {{
      font-family: {MONO_FONT};
      font-size: 11.5px;
      font-weight: 600;
      fill: {pal['ink']};
    }}
    .btn-a {{
      font-family: {MONO_FONT};
      font-size: 9.5px;
      font-weight: 800;
      fill: {pal['muted']};
    }}
    @keyframes hero-bob {{
      0%, 100% {{ transform: translateY(0px); }}
      50% {{ transform: translateY(-4px); }}
    }}
    @keyframes cube-hover {{
      0%, 100% {{ transform: translateY(-4px); }}
      50% {{ transform: translateY(0px); }}
    }}
    @keyframes shadow-step {{
      0%, 100% {{ opacity: 0.78; }}
      50% {{ opacity: 0.42; }}
    }}
    @keyframes seg-build-1 {{
      0%, 24% {{ opacity: 0; }}
      25%, 84% {{ opacity: 1; }}
      85%, 100% {{ opacity: 0; }}
    }}
    @keyframes seg-build-2 {{
      0%, 49% {{ opacity: 0; }}
      50%, 84% {{ opacity: 1; }}
      85%, 100% {{ opacity: 0; }}
    }}
    @keyframes bar-sweep {{
      0% {{ transform: translateX(-70px); opacity: 0; }}
      15% {{ opacity: 1; }}
      85% {{ opacity: 1; }}
      100% {{ transform: translateX(280px); opacity: 0; }}
    }}
    .mecha-bob {{ animation: hero-bob 1.1s steps(2, end) infinite; }}
    .cube-bob {{ animation: cube-hover 1.1s steps(2, end) infinite; }}
    .mecha-shadow {{ animation: shadow-step 1.1s steps(2, end) infinite; }}
    .seg-17 {{ opacity: 0; animation: seg-build-1 2.4s steps(1, end) infinite; }}
    .seg-18 {{ opacity: 0; animation: seg-build-2 2.4s steps(1, end) infinite; }}
    .bar-sheen {{ transform: translateX(-70px); opacity: 0; animation: bar-sweep 3.2s steps(16, end) infinite; }}
    @media (prefers-reduced-motion: reduce) {{
      *, *::before, *::after {{
        animation: none !important;
        transition: none !important;
      }}
    }}
  ]]></style>

  <!-- Opaque Stepped Plate & Double Undertale RPG Border -->
  <polygon points="{outer_plate_pts}" fill="{pal['plate']}" shape-rendering="crispEdges"/>
  {outer_border}

  <!-- Left Sprite Chamber (~250px wide) -->
  {chamber_frame}
  <rect x="28" y="28" width="242" height="20" fill="{pal['track']}" shape-rendering="crispEdges"/>
  <rect x="28" y="48" width="242" height="2" fill="{pal['border_dim']}" shape-rendering="crispEdges"/>
  <text x="149" y="42" text-anchor="middle" class="ch-hdr">UNIT // MECHA-AGENT 01</text>

  <!-- Subtle Pixel Battle-Stage Grid -->
  <path d="{"".join(grid_segs)}" fill="{pal['track']}" opacity="0.65" shape-rendering="crispEdges"/>

  <!-- Floor Shadow + 2-Frame Stepped Mecha-Agent Sprite -->
  {stepped_shadow(145, 160, 76, pal['track'], 'mecha-shadow')}
  <g class="mecha-bob">
    {builder_svg}
  </g>
  <g class="cube-bob">
    {cube_svg}
  </g>

  <!-- Pixel Level & Class Badges -->
  <polygon points="{stepped_chamfer_polygon(38, 174, 222, 20, step=2)}" fill="url(#focal-grad-h)" shape-rendering="crispEdges"/>
  <text x="149" y="188" text-anchor="middle" class="badge-pri">LV.01&#160;&#160;APPLIED AI</text>
  <rect x="38" y="198" width="222" height="18" fill="{pal['track']}" shape-rendering="crispEdges"/>
  <path d="M38 198h222v2h-222zM38 214h222v2h-222zM38 198h2v18h-2zM258 198h2v18h-2z" fill="{pal['border_dim']}" shape-rendering="crispEdges"/>
  <text x="149" y="211" text-anchor="middle" class="badge-sec">CLASS OF 2030</text>

  <!-- Right Terminal / RPG Readout (~590px wide) -->
  {right_frame}
  <!-- Header Bar -->
  <rect x="290" y="28" width="582" height="28" fill="{pal['track']}" shape-rendering="crispEdges"/>
  <rect x="290" y="56" width="582" height="2" fill="{pal['border_dim']}" shape-rendering="crispEdges"/>
  <text x="304" y="46" class="cmd-hdr">$ ros2 node info /naman_mp</text>
  <text x="860" y="46" text-anchor="end" class="cmd-tag">[RPG · NODE]</text>

  <!-- Subtle Dotted Pixel Row Dividers -->
  <path d="{"".join(row_div_segs)}" fill="{pal['border_dim']}" opacity="0.55" shape-rendering="crispEdges"/>

  <!-- Row 1: BASE -->
  <text x="302" y="76" class="lbl">BASE</text>
  <path d="M408 69h2v6h-2zM410 71h2v2h-2z" fill="{pal['muted']}" shape-rendering="crispEdges"/>
  <text x="422" y="76" class="val">Polaris School of Tech, Bengaluru (B.Tech Applied AI '30)</text>

  <!-- Row 2: ACTIVE QUEST + Stepped 8-Bit Pixel Progress Bar -->
  <text x="302" y="103" class="lbl">ACTIVE QUEST</text>
  <path d="M408 96h2v6h-2zM410 98h2v2h-2z" fill="{pal['ink']}" shape-rendering="crispEdges"/>
  <text x="422" y="103" class="val">Autonomous Business-Builder Agent</text>
  <polygon points="{stepped_chamfer_polygon(744, 90, 118, 17, step=2)}" fill="url(#focal-grad-h)" shape-rendering="crispEdges"/>
  <text x="803" y="102" text-anchor="middle" class="pill-txt">[BUILDING NOW]</text>

  <!-- Stepped Progress Bar Frame & Segments -->
  <rect x="422" y="110" width="342" height="16" fill="{pal['plate']}" shape-rendering="crispEdges"/>
  <path d="M424 110h338v2h-338zM424 124h338v2h-338zM422 112h2v12h-2zM762 112h2v12h-2z" fill="{pal['border_dim']}" shape-rendering="crispEdges"/>
  <path d="{empty_seg_d}" fill="{pal['track']}" shape-rendering="crispEdges"/>
  <path d="{filled_seg_d}" fill="url(#focal-grad-h)" shape-rendering="crispEdges"/>
  <g clip-path="url(#prog-clip)">
    <rect class="bar-sheen" x="{seg_x0}" y="{seg_y}" width="54" height="{seg_h}" fill="url(#shimmer-grad)"/>
  </g>
  <rect class="seg-17" x="{anim_seg_17_x}" y="{seg_y}" width="{seg_w}" height="{seg_h}" fill="url(#focal-grad-h)" shape-rendering="crispEdges"/>
  <rect class="seg-18" x="{anim_seg_18_x}" y="{seg_y}" width="{seg_w}" height="{seg_h}" fill="url(#focal-grad-h)" shape-rendering="crispEdges"/>
  <text x="862" y="122" text-anchor="end" class="pct-txt">SPRINT 72%</text>

  <!-- Row 3: SUBSCRIBES -->
  <text x="302" y="152" class="lbl">SUBSCRIBES</text>
  <path d="M408 145h2v6h-2zM410 147h2v2h-2z" fill="{pal['muted']}" shape-rendering="crispEdges"/>
  <text x="422" y="152" class="val-sub">LangGraph · RAG · Agent Memory · ROS 2 · ESP32</text>

  <!-- Row 4: PUBLISHES -->
  <text x="302" y="180" class="lbl">PUBLISHES</text>
  <path d="M408 173h2v6h-2zM410 175h2v2h-2z" fill="{pal['muted']}" shape-rendering="crispEdges"/>
  <text x="422" y="180" class="val-sub">Autonomous Agents · Voice AI · Embedded Systems</text>

  <!-- Row 5: PARTY STATUS -->
  <text x="302" y="210" class="lbl">PARTY STATUS</text>
  <path d="M408 203h2v6h-2zM410 205h2v2h-2z" fill="{pal['ink']}" shape-rendering="crispEdges"/>
  <text x="422" y="210" class="val">Open to Internships · Research · OSS Collabs</text>

  <!-- Bottom Undertale-Style Pixel Dialogue Strip -->
  {dialogue_frame}
  <text x="40" y="254" class="dlg-txt">* Convinced this build will take two hours. Spoiler: it never does.</text>
  <text x="860" y="253" text-anchor="end" class="btn-a">[A]</text>

  <!-- Crisp Inner Undertale Double Frame -->
  {inner_rpg_frame}
</svg>
"""


# ---------------------------------------------------------------------------
# 3. Runtime Loop Footer (viewBox="0 0 900 145")
# ---------------------------------------------------------------------------
def build_runtime_footer_svg(theme: str) -> str:
    pal = PALETTES[theme]
    cmap = sprite_color_map(pal)

    outer_plate_pts = stepped_chamfer_polygon(0, 0, 900, 145, step=4)
    outer_border = stepped_frame_paths(
        0, 0, 900, 145, border=4, fill=None, stroke=pal["border_dim"], inner_notches=True
    )
    inner_rpg_frame = stepped_frame_paths(
        12, 10, 876, 125, border=4, fill=None, stroke=pal["ink"], inner_notches=True
    )

    # Code Dialogue Panel: x=24..876 (852px wide), y=20..90 (70px tall)
    code_frame = stepped_frame_paths(
        24, 20, 852, 70, border=4, fill=pal["panel"], stroke=pal["border_dim"], inner_notches=False
    )

    # Subtle decorative 8-bit infinity-loop / PCB emblem on far right of code box (x=760..856, y=50..74)
    # Drawn purely as crisp monochrome pixel geometry (static, balanced visual weight)
    loop_motif_d = (
        # Left loop square
        "M776 52h24v4h-24zM776 68h24v4h-24zM772 56h4v12h-4zM800 56h4v12h-4z"
        # Bridge & right loop square
        "M804 60h12v4h-12z"
        "M820 52h24v4h-24zM820 68h24v4h-24zM816 56h4v12h-4zM844 56h4v12h-4z"
        # Tiny PCB via dots
        "M786 60h4v4h-4zM830 60h4v4h-4z"
    )

    # Bottom Pixel Circuit Track Lane: x=24..876, y=94..126 (32px tall -> generous antenna headroom!)
    pcb_nodes_d: List[str] = []
    pcb_ticks_d: List[str] = []
    for px in range(44, 860, 48):
        pcb_nodes_d.append(f"M{px} 121h8v3h-8z")
        pcb_ticks_d.append(f"M{px + 24} 119h4v2h-4z")
        pcb_ticks_d.append(f"M{px + 2} 98h4v2h-4z")

    # Patrolling 8-Bit Rover positioned at default still-frame x=260, y=102 (size 36x20px -> wheels touch y=122)
    rover_base_x = 260
    rover_base_y = 102
    rover_sprite_svg = rle_grid_paths(SPRITE_PATROL_ROVER, rover_base_x, rover_base_y, 2, cmap)

    # Subtle stepped warm-cream / charcoal gradient glow trail strictly BEHIND rover (to its left)
    trail_x = rover_base_x - 96
    trail_svg = (
        f'<rect x="{trail_x + 14}" y="{rover_base_y + 9}" width="82" height="2" fill="url(#trail-grad)" shape-rendering="crispEdges"/>'
        f'<rect x="{trail_x}" y="{rover_base_y + 11}" width="96" height="4" fill="url(#trail-grad)" shape-rendering="crispEdges"/>'
        f'<rect x="{trail_x + 26}" y="{rover_base_y + 15}" width="70" height="2" fill="url(#trail-grad)" shape-rendering="crispEdges"/>'
    )

    # Constant-velocity loop across clipped track [26..874]:
    # Rover spans [260..296] and trail spans [164..260], so whole group is [164..296].
    # Exit completely right past 876: dx = +716 (164+716 = 880 > 876).
    # Enter completely left before 24: dx = -276 (296-276 = 20 < 24).
    # Total travel = 716 - (-276) = 992px. Rightward portion = 716 / 992 = 72.18%.
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 145" width="900" height="145" role="img" aria-labelledby="footer-title footer-desc">
  <title id="footer-title">Naman MP — While True Runtime Loop</title>
  <desc id="footer-desc">8-bit Undertale-style code dialogue frame showing Python runtime loop while True generate_random_project, build, debug, learn_something_new with a patrolling pixel rover on a circuit track.</desc>
{focal_defs(pal, include_trail=True)}
  <defs>
    <clipPath id="track-clip">
      <rect x="26" y="96" width="848" height="28"/>
    </clipPath>
  </defs>
  <style><![CDATA[
    .ln {{
      font-family: {MONO_FONT};
      font-size: 10.5px;
      font-weight: 600;
      fill: {pal['border_dim']};
    }}
    .code-kw {{
      font-family: {MONO_FONT};
      font-size: 12px;
      font-weight: 800;
      fill: {pal['ink']};
    }}
    .code-fn {{
      font-family: {MONO_FONT};
      font-size: 12px;
      font-weight: 600;
      fill: {pal['secondary']};
    }}
    .code-cm {{
      font-family: {MONO_FONT};
      font-size: 11.5px;
      font-weight: 600;
      fill: {pal['muted']};
    }}
    .tag-r {{
      font-family: {MONO_FONT};
      font-size: 9.5px;
      font-weight: 700;
      letter-spacing: 1.2px;
      fill: {pal['muted']};
    }}
    @keyframes rover-patrol {{
      0% {{ transform: translateX(0px); opacity: 1; }}
      72.18% {{ transform: translateX(716px); opacity: 1; }}
      72.22% {{ transform: translateX(716px); opacity: 0; }}
      72.26% {{ transform: translateX(-276px); opacity: 0; }}
      72.30% {{ transform: translateX(-276px); opacity: 1; }}
      100% {{ transform: translateX(0px); opacity: 1; }}
    }}
    @keyframes rover-bounce {{
      0%, 100% {{ transform: translateY(0px); }}
      50% {{ transform: translateY(-2px); }}
    }}
    .rover-move {{ animation: rover-patrol 11s linear infinite; }}
    .rover-bob {{ animation: rover-bounce 0.36s steps(2, end) infinite; }}
    @media (prefers-reduced-motion: reduce) {{
      *, *::before, *::after {{
        animation: none !important;
        transition: none !important;
      }}
    }}
  ]]></style>

  <!-- Opaque Stepped Plate & Double Undertale RPG Border -->
  <polygon points="{outer_plate_pts}" fill="{pal['plate']}" shape-rendering="crispEdges"/>
  {outer_border}

  <!-- Undertale-Style 8-Bit Code Dialogue Frame -->
  {code_frame}
  <rect x="60" y="25" width="2" height="59" fill="{pal['border_dim']}" opacity="0.65" shape-rendering="crispEdges"/>
  <text x="858" y="36" text-anchor="end" class="tag-r">RUNTIME // LOOP.PY</text>
  <path d="{loop_motif_d}" fill="{pal['track']}" shape-rendering="crispEdges"/>

  <!-- Line Numbers -->
  <text x="36" y="36" class="ln">01</text>
  <text x="36" y="51" class="ln">02</text>
  <text x="36" y="66" class="ln">03</text>
  <text x="36" y="81" class="ln">04</text>

  <!-- Tightened Python Loop -->
  <text x="74" y="36"><tspan class="code-kw">while</tspan><tspan class="code-fn"> </tspan><tspan class="code-kw">True</tspan><tspan class="code-fn">:</tspan></text>
  <text x="103" y="51"><tspan class="code-fn">idea = </tspan><tspan class="code-kw">generate_random_project</tspan><tspan class="code-fn">()</tspan></text>
  <text x="103" y="66"><tspan class="code-kw">build</tspan><tspan class="code-fn">(idea); </tspan><tspan class="code-kw">debug</tspan><tspan class="code-fn">(idea); </tspan><tspan class="code-kw">learn_something_new</tspan><tspan class="code-fn">()</tspan></text>
  <text x="103" y="81" class="code-cm"># TODO: actually ship v1 before starting v2</text>

  <!-- Bottom Pixel Circuit Track Lane -->
  <rect x="24" y="94" width="852" height="32" fill="{pal['plate']}" shape-rendering="crispEdges"/>
  <path d="M24 94h852v2h-852zM24 124h852v2h-852zM24 94h2v32h-2zM874 94h2v32h-2z" fill="{pal['border_dim']}" shape-rendering="crispEdges"/>

  <g clip-path="url(#track-clip)">
    <!-- Subtle PCB Circuit Floor Rail & Vias -->
    <rect x="26" y="121" width="848" height="2" fill="{pal['track']}" shape-rendering="crispEdges"/>
    <path d="{"".join(pcb_nodes_d)}" fill="{pal['border_dim']}" shape-rendering="crispEdges"/>
    <path d="{"".join(pcb_ticks_d)}" fill="{pal['track']}" shape-rendering="crispEdges"/>

    <!-- Patrolling 8-Bit Pixel Rover + Warm Gradient Glow Trail -->
    <g class="rover-move">
      {trail_svg}
      <g class="rover-bob">
        {rover_sprite_svg}
      </g>
    </g>
  </g>

  <!-- Crisp Inner Undertale Double Frame -->
  {inner_rpg_frame}
</svg>
"""


# ---------------------------------------------------------------------------
# Validation & Build Entrypoint
# ---------------------------------------------------------------------------
def validate_svg(path: Path, content: str) -> None:
    """Validate XML well-formedness, size budget, and strict spec rules."""
    # 1. XML parse check
    root = ET.fromstring(content)
    if not root.tag.endswith("svg"):
        raise ValueError(f"{path.name}: root element is not <svg>")

    # 2. Size check (< 80 KB)
    size_bytes = len(content.encode("utf-8"))
    if size_bytes >= 80 * 1024:
        raise ValueError(f"{path.name}: {size_bytes} bytes exceeds 80 KB cap")

    # 3. Forbidden elements / patterns
    lower = content.lower()
    for forbidden in ("<foreignobject", "<script", "http://fonts", "https://", "blink", "pulse"):
        if forbidden in lower:
            raise ValueError(f"{path.name}: contains forbidden token '{forbidden}'")

    # 4. Required accessibility & reduced-motion rules
    if "<title" not in lower:
        raise ValueError(f"{path.name}: missing <title>")
    if "prefers-reduced-motion: reduce" not in lower:
        raise ValueError(f"{path.name}: missing prefers-reduced-motion rule")

    # 5. Strict monochrome hex palette check (ZERO color accents)
    found_hex = {m.upper() for m in re.findall(r"#[0-9A-Fa-f]{6}\b", content)}
    unexpected = found_hex - ALLOWED_HEX
    if unexpected:
        raise ValueError(f"{path.name}: unexpected non-palette hex colors: {unexpected}")


def main() -> int:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    builders = [
        ("hero-arcade", build_hero_svg),
        ("console-card", build_console_card_svg),
        ("runtime-footer", build_runtime_footer_svg),
    ]

    generated: List[Tuple[Path, int]] = []
    for base_name, fn in builders:
        for theme in ("dark", "light"):
            svg_text = fn(theme)
            out_path = ASSETS_DIR / f"{base_name}-{theme}.svg"
            validate_svg(out_path, svg_text)
            out_path.write_text(svg_text, encoding="utf-8")
            generated.append((out_path, out_path.stat().st_size))

    print("Generated and validated 6 SVGs:")
    for path, size in generated:
        print(f"  OK  {path}  ({size:,} bytes / {size / 1024:.1f} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
