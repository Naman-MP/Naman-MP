#!/usr/bin/env python3
"""
Deterministic 8-bit SVG generator for Naman MP's GitHub Profile README.

Generates 14 pure-SVG assets (dark + light pairs):
  1. assets/schematic-bench-{dark,light}.svg   (900x250)
  2. assets/card-01-business-{dark,light}.svg  (440x156)
  3. assets/card-02-memory-{dark,light}.svg    (440x156)
  4. assets/card-03-research-{dark,light}.svg  (440x156)
  5. assets/card-04-invento-{dark,light}.svg   (440x156)
  6. assets/card-05-robotics-{dark,light}.svg  (440x156)
  7. assets/card-06-rag-{dark,light}.svg       (440x156)

Aesthetic: 2D 8-bit arcade / retro RPG (Undertale x Pokemon x Sonic inspired)
fused with Direction C (Interactive Terminal & Hardware Bench).
Strict monochrome Pitch Black + Heavy Cream / Warm Beige palette only.
Zero pulsing LEDs, zero blinking cursors, zero foreignObject, zero scripts.
"""

from __future__ import annotations

import os
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Sequence, Tuple
from xml.sax.saxutils import escape

ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"

MONO_FONT = (
    "ui-monospace, 'SFMono-Regular', 'Cascadia Code', "
    "Menlo, Consolas, 'Liberation Mono', monospace"
)

THEMES: Dict[str, Dict[str, object]] = {
    "dark": {
        "plate": "#000000",
        "panel": "#0D0C0A",
        "track": "#1A1815",
        "border_dim": "#3B362E",
        "muted": "#A69B87",
        "secondary": "#D8CCB2",
        "primary": "#F5EFE0",
        "bright": "#FFFDF5",
        "grad_stops": ("#FFFDF5", "#EDE2C6", "#C4B392"),
        "focal_ink": "#000000",
        "focal_sub_ink": "#3B362E",
        "well_bg": "#000000",
        "well_border": "#3B362E",
        # Semantic 16x16 sprite channels
        "sprite": {
            "O": "#F5EFE0",  # Outline / primary ink
            "F": "#D8CCB2",  # Main fill / mid-tone
            "S": "#A69B87",  # Secondary shade
            "D": "#3B362E",  # Dim structural hardware
            "C": "#000000",  # Cavity / screen interior
            "E": "#FFFDF5",  # Specular / active pixel inside cavity
        },
        "allowed_hex": {
            "#000000",
            "#0D0C0A",
            "#1A1815",
            "#3B362E",
            "#A69B87",
            "#D8CCB2",
            "#F5EFE0",
            "#FFFDF5",
            "#EDE2C6",
            "#C4B392",
        },
    },
    "light": {
        "plate": "#F5EFE0",
        "panel": "#EDE4CE",
        "track": "#DFD4BA",
        "border_dim": "#B5A78C",
        "muted": "#4D463B",
        "secondary": "#24211C",
        "primary": "#000000",
        "bright": "#000000",
        "grad_stops": ("#000000", "#2E2921", "#5E5443"),
        "focal_ink": "#F5EFE0",
        "focal_sub_ink": "#DFD4BA",
        "well_bg": "#F5EFE0",
        "well_border": "#B5A78C",
        # Semantic 16x16 sprite channels (calibrated for crisp contrast on cream)
        "sprite": {
            "O": "#000000",  # Outline / primary ink
            "F": "#4D463B",  # Main fill / mid-tone
            "S": "#24211C",  # Deep shade
            "D": "#B5A78C",  # Dim structural hardware
            "C": "#F5EFE0",  # Cavity / screen interior
            "E": "#000000",  # Active pixel inside cream cavity
        },
        "allowed_hex": {
            "#F5EFE0",
            "#EDE4CE",
            "#DFD4BA",
            "#B5A78C",
            "#4D463B",
            "#24211C",
            "#000000",
            "#2E2921",
            "#5E5443",
        },
    },
}

# 5x7 pixel bitmap font for crisp OS-independent display headers
FONT_5X7: Dict[str, List[str]] = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01111", "10000", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "0": ["01110", "10011", "10101", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "11110", "10001", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    "<": ["00010", "00100", "01000", "10000", "01000", "00100", "00010"],
    ">": ["01000", "00100", "00010", "00001", "00010", "00100", "01000"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "00100", "00100"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def pixel_text_path(text: str, x: int, y: int, scale: int = 2, gap: int = 1) -> Tuple[str, int]:
    """Render uppercase text in 5x7 pixel bitmap as a compact merged SVG path."""
    text = text.upper()
    cmds: List[str] = []
    cur_x = x
    for ch in text:
        glyph = FONT_5X7.get(ch, FONT_5X7[" "])
        if ch == " ":
            cur_x += 3 * scale
            continue
        for r_idx, row in enumerate(glyph):
            c_idx = 0
            while c_idx < len(row):
                if row[c_idx] == "1":
                    start = c_idx
                    while c_idx < len(row) and row[c_idx] == "1":
                        c_idx += 1
                    run_w = (c_idx - start) * scale
                    px = cur_x + start * scale
                    py = y + r_idx * scale
                    cmds.append(f"M{px} {py}h{run_w}v{scale}h-{run_w}z")
                else:
                    c_idx += 1
        cur_x += (5 + gap) * scale
    total_w = cur_x - x - (gap * scale if text and text[-1] != " " else 0)
    return "".join(cmds), total_w


def pixel_text_width(text: str, scale: int = 2, gap: int = 1) -> int:
    """Measure pixel_text_path width without building the path."""
    _, width = pixel_text_path(text, 0, 0, scale=scale, gap=gap)
    return width


def sprite_to_paths(
    grid: Sequence[str],
    x: int,
    y: int,
    px: int,
    palette: Dict[str, str],
) -> List[str]:
    """Convert a 16x16 ASCII pixel grid into compact per-color SVG <path> elements."""
    by_color: Dict[str, List[str]] = {}
    for r_idx, row in enumerate(grid):
        c_idx = 0
        while c_idx < len(row):
            ch = row[c_idx]
            if ch != "." and ch in palette:
                start = c_idx
                while c_idx < len(row) and row[c_idx] == ch:
                    c_idx += 1
                color = palette[ch]
                rx = x + start * px
                ry = y + r_idx * px
                rw = (c_idx - start) * px
                by_color.setdefault(color, []).append(f"M{rx} {ry}h{rw}v{px}h-{rw}z")
            else:
                c_idx += 1

    elems: List[str] = []
    for color, cmds in by_color.items():
        elems.append(
            f'<path d="{"".join(cmds)}" fill="{color}" shape-rendering="crispEdges"/>'
        )
    return elems


def stepped_box(
    x: int,
    y: int,
    w: int,
    h: int,
    fill: str,
    stroke: str,
    step: int = 4,
    thickness: int = 2,
    inner_trim: str | None = None,
) -> str:
    """
    Build a crisp 8-bit RPG / cartridge box with stepped pixel corners (zero rx/ry).
    Uses a notched-corner polygon for the fill and pixel-exact border strips.
    """
    s = step
    t = thickness
    # Octagonal pixel-stepped fill polygon (notched corners of size s)
    fill_pts = (
        f"{x + s},{y} {x + w - s},{y} "
        f"{x + w - s},{y + s} {x + w},{y + s} "
        f"{x + w},{y + h - s} {x + w - s},{y + h - s} "
        f"{x + w - s},{y + h} {x + s},{y + h} "
        f"{x + s},{y + h - s} {x},{y + h - s} "
        f"{x},{y + s} {x + s},{y + s}"
    )

    parts: List[str] = [
        f'<polygon points="{fill_pts}" fill="{fill}" shape-rendering="crispEdges"/>'
    ]

    # Outer stepped pixel border path (top, bottom, left, right, plus 4 corner steps)
    border_cmds = [
        # Top edge
        f"M{x + s} {y}h{w - 2 * s}v{t}h-{w - 2 * s}z",
        # Bottom edge
        f"M{x + s} {y + h - t}h{w - 2 * s}v{t}h-{w - 2 * s}z",
        # Left edge
        f"M{x} {y + s}h{t}v{h - 2 * s}h-{t}z",
        # Right edge
        f"M{x + w - t} {y + s}h{t}v{h - 2 * s}h-{t}z",
        # 4 stepped corner connector blocks
        f"M{x + t} {y + t}h{s - t}v{s - t}h-{s - t}z" if s > t else f"M{x + s - t} {y + s - t}h{t}v{t}h-{t}z",
    ]
    # Exact pixel corner connector blocks (clean for step=4, t=2 or step=2, t=2)
    cs = max(t, s - t)
    border_cmds = [
        f"M{x + s} {y}h{w - 2 * s}v{t}h-{w - 2 * s}z",
        f"M{x + s} {y + h - t}h{w - 2 * s}v{t}h-{w - 2 * s}z",
        f"M{x} {y + s}h{t}v{h - 2 * s}h-{t}z",
        f"M{x + w - t} {y + s}h{t}v{h - 2 * s}h-{t}z",
        # Top-left corner notch
        f"M{x + s - t} {y + t}h{t}v{s - t}h-{t}z",
        f"M{x + t} {y + s - t}h{s - t}v{t}h-{s - t}z",
        # Top-right corner notch
        f"M{x + w - s} {y + t}h{t}v{s - t}h-{t}z",
        f"M{x + w - s} {y + s - t}h{s - t}v{t}h-{s - t}z",
        # Bottom-left corner notch
        f"M{x + s - t} {y + h - s}h{t}v{s - t}h-{t}z",
        f"M{x + t} {y + h - s}h{s - t}v{t}h-{s - t}z",
        # Bottom-right corner notch
        f"M{x + w - s} {y + h - s}h{t}v{s - t}h-{t}z",
        f"M{x + w - s} {y + h - s}h{s - t}v{t}h-{s - t}z",
    ]
    parts.append(
        f'<path d="{"".join(border_cmds)}" fill="{stroke}" shape-rendering="crispEdges"/>'
    )

    if inner_trim:
        ix, iy, iw, ih = x + t + 2, y + t + 2, w - 2 * (t + 2), h - 2 * (t + 2)
        trim_cmds = [
            f"M{ix + 4} {iy}h{iw - 8}v2h-{iw - 8}z",
            f"M{ix + 4} {iy + ih - 2}h{iw - 8}v2h-{iw - 8}z",
            f"M{ix} {iy + 4}h2v{ih - 8}h-2z",
            f"M{ix + iw - 2} {iy + 4}h2v{ih - 8}h-2z",
            # Inner corner rivets
            f"M{ix + 2} {iy + 2}h2v2h-2z",
            f"M{ix + iw - 4} {iy + 2}h2v2h-2z",
            f"M{ix + 2} {iy + ih - 4}h2v2h-2z",
            f"M{ix + iw - 4} {iy + ih - 4}h2v2h-2z",
        ]
        parts.append(
            f'<path d="{"".join(trim_cmds)}" fill="{inner_trim}" shape-rendering="crispEdges"/>'
        )
    return "\n  ".join(parts)


def pixel_pill(x: int, y: int, label: str, theme: Dict[str, object], focal: bool = False) -> Tuple[str, int]:
    """Build a stepped 2px pixel-bordered tech pill with >=20% horizontal padding."""
    # Generous width formula so even widest Linux DejaVu Sans Mono never clips
    w = int(len(label) * 6.4 + 18)
    if w % 2 == 1:
        w += 1
    h = 20
    fill = str(theme["track"]) if not focal else str(theme["panel"])
    border = str(theme["border_dim"]) if not focal else str(theme["muted"])
    ink = str(theme["secondary"]) if not focal else str(theme["primary"])

    box = stepped_box(x, y, w, h, fill=fill, stroke=border, step=2, thickness=2)
    tx = x + w // 2
    ty = y + 13
    svg = (
        f'<g>\n  {box}\n'
        f'  <text x="{tx}" y="{ty}" text-anchor="middle" font-family="{MONO_FONT}" '
        f'font-size="9.5" font-weight="700" fill="{ink}">{escape(label)}</text>\n'
        f'</g>'
    )
    return svg, w


def pixel_star(x: int, y: int, fill: str, size: int = 2) -> str:
    """Draw a 5x5 4-point 8-bit pixel star centered around (x, y) with pixel size."""
    s = size
    # Cross star: center 1x1 + arms of 1px + wider center
    cmds = [
        f"M{x + 2 * s} {y}h{s}v{s}h-{s}z",
        f"M{x + s} {y + s}h{3 * s}v{s}h-{3 * s}z",
        f"M{x} {y + 2 * s}h{5 * s}v{s}h-{5 * s}z",
        f"M{x + s} {y + 3 * s}h{3 * s}v{s}h-{3 * s}z",
        f"M{x + 2 * s} {y + 4 * s}h{s}v{s}h-{s}z",
    ]
    return f'<path d="{"".join(cmds)}" fill="{fill}" shape-rendering="crispEdges"/>'


def pixel_diamond(x: int, y: int, fill: str, size: int = 2) -> str:
    """Draw a crisp 3x3 pixel diamond icon."""
    s = size
    cmds = [
        f"M{x + s} {y}h{s}v{s}h-{s}z",
        f"M{x} {y + s}h{3 * s}v{s}h-{3 * s}z",
        f"M{x + s} {y + 2 * s}h{s}v{s}h-{s}z",
    ]
    return f'<path d="{"".join(cmds)}" fill="{fill}" shape-rendering="crispEdges"/>'


# =============================================================================
# 16x16 ORIGINAL 8-BIT PIXEL ART SPRITES (16 rows x 16 cols each)
# Channels:
#   O = primary outline/ink   F = mid-tone fill       S = shadow/accent
#   D = dim hardware detail   C = interior cavity     E = bright active pixel
# =============================================================================

SPRITES: Dict[str, List[str]] = {
    # Schematic Node 01: 8-bit Rover / Microcontroller Chassis
    "node_physical": [
        ".......OO.......",
        ".......OO.......",
        "......OOOO......",
        "...OOOOOOOOOO...",
        "..OFFFFFFFFFSO..",
        "..OFCCCCCCCCFO..",
        "..OFCEECCEECFO..",
        "..OFCCCCCCCCFO..",
        "..OSSSSSSSSSSO..",
        ".DOOFFFFFFFFOOD.",
        "..OOFDOOOODFOO..",
        ".OOOFDDDDDDFOOO.",
        ".OOCOFFFFFFOCOO.",
        ".OOCOSSSSSSOCOO.",
        "..OO........OO..",
        "................",
    ],
    # Schematic Node 02: 8-bit Server Rack + Interlocked Gear Hub
    "node_backend": [
        ".OOOOOOOOO......",
        ".OFFFFFFFO..OO..",
        ".OFCCEECCO.OSSO.",
        ".OSSSSSSSO.OFOO.",
        ".OFFFFFFFOOOFOOO",
        ".OFCCECCCOOFCCFO",
        ".OSSSSSSSOOFCCFO",
        ".OFFFFFFFOOOFOOO",
        ".OFCEECCCO.OFOO.",
        ".OSSSSSSSO.OSSO.",
        ".OFFFFFFFO..OO..",
        ".OFDDDDDFO......",
        ".OFFFFFFFO......",
        ".OOOOOOOOO......",
        "..OO...OO.......",
        "................",
    ],
    # Schematic Node 03: 8-bit Isometric Neural Cube / Agent Graph Core
    "node_agent": [
        "......OOOO......",
        "....OOFFFFOO....",
        "..OOFFFFFFFFOO..",
        ".OFFFFFFFFFFFFO.",
        ".OFOOCCCCCCOOFO.",
        "DDFOCCECCECCOFDD",
        ".OFOCEEEEEECOFO.",
        "DDFOCCCEECCCOFDD",
        ".OFOCEEEEEECOFO.",
        "DDFOCCECCECCOFDD",
        ".OFOOCCCCCCOOFO.",
        ".OSSSSSSSSSSSSO.",
        "..OOSSSSSSSSOO..",
        "....OOSSSSOO....",
        "......OOOO......",
        "................",
    ],
    # Card 01: 8-bit Arcade Storefront + Interlocking Gear-Core Window
    "card_business": [
        "..OOOOOOOOOOOO..",
        ".OFOOFOOFOOFOFO.",
        ".OFOOFOOFOOFOFO.",
        "OOFOOFOOFOOFOFOO",
        "OSSSSSSSSSSSSSSO",
        ".OFFFFFFFFFFFFO.",
        ".OFOCCCCCCCCOFO.",
        ".OFOCECEECECOFO.",
        ".OFOCCOOOOCCOFO.",
        ".OFOCEOCCOECOFO.",
        ".OFOCCOOOOCCOFO.",
        ".OFOCECEECECOFO.",
        ".OFOCCCCCCCCOFO.",
        ".OFOOOFFFFOOOFO.",
        "OOSSSSSSSSSSSSOO",
        "OOOOOOOOOOOOOOOO",
    ],
    # Card 02: 8-bit Retro 3.5" Floppy Disk + Pixel Brain Hemispheres Label
    "card_memory": [
        ".OOOOOOOOOOOO...",
        ".OFOOCCCCOOFFO..",
        ".OFOOCOOCCOFFFO.",
        ".OFOOCOOCCOFFFO.",
        ".OFOOCCCCOOFFFO.",
        ".OFOOOOOOOOFFFO.",
        ".OFFFFFFFFFFFFO.",
        ".OFOCCCCCCCCOFO.",
        ".OFOCEECCEECOFO.",
        ".OFOEECEECEEOFO.",
        ".OFOEECEECEEOFO.",
        ".OFOCEECCEECOFO.",
        ".OFOCCEEEECCOFO.",
        ".OFOCCCCCCCCOFO.",
        ".OSSSSSSSSSSSSO.",
        ".OOOOOOOOOOOOOO.",
    ],
    # Card 03: 8-bit Research Parchment Scroll + Orbital Dish Satellite
    "card_research": [
        "...........OOO..",
        "..........OEEEO.",
        ".OOOOOOOO..OEOO.",
        "OCCCCCCCCO..OO..",
        "OOOOOOOOOO.E.E..",
        ".OFCCCCCCFO.....",
        ".OFCEEEECFO.O...",
        ".OFCCCCCCFO..O..",
        ".OFCEEECCFO.....",
        ".OFCCCCCCFO.....",
        ".OFCEEEECFO.....",
        ".OFCCCCCCFO.....",
        ".OOOOOOOOOO.....",
        "OCCCCCCCCOO.....",
        ".OOOOOOOOO......",
        "................",
    ],
    # Card 04: 8-bit Retro Condenser Microphone + Pixel Soundwaves
    "card_invento": [
        ".....OOOOOO.....",
        "....OFFFFFFO....",
        "..O.OFCCCCFO.O..",
        ".O..OFOOOOFO..O.",
        "O.O.OFCCCCFO.O.O",
        "O.O.OFOOOOFO.O.O",
        "O.O.OFCCCCFO.O.O",
        ".O.OOSSSSSSOO.O.",
        "..O.O.OOOO.O.O..",
        "....O......O....",
        ".....OOOOOO.....",
        ".......OO.......",
        ".......OO.......",
        ".....OOOOOO.....",
        "....OSSSSSSO....",
        "....OOOOOOOO....",
    ],
    # Card 05: 8-bit Robotics Rover / ESP32 Embedded Bot
    "card_robotics": [
        "..O..........O..",
        "..O....OO....O..",
        "...O..OOOO..O...",
        "..OOOOOOOOOOOO..",
        ".OFFFFFFFFFFFFO.",
        ".OFOCCCCCCCCOFO.",
        ".OFOCEECCEECOFO.",
        ".OFOCEECCEECOFO.",
        ".OFOCCCCCCCCOFO.",
        ".OSSSSSSSSSSSSO.",
        "OOOFDDOOOODDFOOO",
        "OFFFFFFFFFFFFFFO",
        "OOCOOOCOOOCOOOCO",
        "OOCOOOCOOOCOOOCO",
        ".OOOO.OOOO.OOOO.",
        "................",
    ],
    # Card 06: 8-bit Floating Faceted Data Crystal + Vector Index Grid
    "card_rag": [
        ".......OO.......",
        "......OEEO......",
        ".....OEFFEO.....",
        "....OEFFFFEO....",
        "...OEFCEECFEO...",
        "....OSFFFFSO....",
        ".....OSSSSO.....",
        "......OOOO......",
        "................",
        ".OOO..OOOO..OOO.",
        ".OCO..OCCO..OCO.",
        ".OOOOOOOOOOOOOO.",
        ".OCO..OCCO..OCO.",
        ".OOO..OOOO..OOO.",
        "...OOOOOOOOOO...",
        "................",
    ],
}

for _name, _grid in SPRITES.items():
    assert len(_grid) == 16, f"Sprite {_name} must have 16 rows, got {len(_grid)}"
    for _i, _r in enumerate(_grid):
        assert len(_r) == 16, f"Sprite {_name} row {_i} len {len(_r)} != 16: {_r!r}"


# =============================================================================
# 1. SCHEMATIC BENCH SVG (900 x 250)
# =============================================================================

def _build_orthogonal_keyframes(name: str, points: List[Tuple[int, int]], origin: Tuple[int, int]) -> str:
    """
    Generate pixel-stepped CSS @keyframes moving a 4x4 packet strictly along
    orthogonal 90-degree segments (zero diagonal corner cutting).
    `origin` is the authored resting coordinate (complete still frame under reduced motion).
    """
    ox, oy = origin
    steps: List[Tuple[int, int]] = []
    for i in range(len(points) - 1):
        x0, y0 = points[i]
        x1, y1 = points[i + 1]
        dx = x1 - x0
        dy = y1 - y0
        dist = abs(dx) + abs(dy)
        step_size = 4
        n_steps = max(1, dist // step_size)
        for s in range(n_steps):
            cx = x0 + (dx * s) // n_steps
            cy = y0 + (dy * s) // n_steps
            steps.append((cx, cy))
    steps.append(points[-1])

    lines = [f"@keyframes {name} {{"]
    total = len(steps) - 1
    for idx, (px, py) in enumerate(steps):
        pct = round((idx / total) * 100, 2)
        tx = px - ox
        ty = py - oy
        # Smooth fade only at exact entry/exit endpoints so packets emerge cleanly from pins
        op = "0" if idx == 0 or idx == total else "1"
        lines.append(f"  {pct}% {{ transform: translate({tx}px, {ty}px); opacity: {op}; }}")
    lines.append("}")
    return "\n".join(lines)


def build_schematic_svg(mode: str) -> str:
    t = THEMES[mode]
    g0, g1, g2 = t["grad_stops"]  # type: ignore[misc]
    sprite_pal: Dict[str, str] = t["sprite"]  # type: ignore[assignment]

    # Orthogonal 90-degree stepped PCB bus geometry:
    # Node 01: x=18..268 (w=250), y=60..198 (h=138)
    # Gap A:   x=268..325 (w=57)
    # Node 02: x=325..575 (w=250), y=56..202 (h=146)  [FOCAL HUB]
    # Gap B:   x=575..632 (w=57)
    # Node 03: x=632..882 (w=250), y=60..198 (h=138)

    # Channel A forward (Node 1 -> Node 2, top bus): (270,104) -> (294,104) -> (294,96) -> (320,96)
    ch_a_fwd_pts = [(270, 104), (294, 104), (294, 96), (322, 96)]
    ch_a_fwd_origin = (294, 96)  # Resting still frame right on corner via

    # Channel B forward (Node 2 -> Node 3, top bus): (578,96) -> (606,96) -> (606,104) -> (630,104)
    ch_b_fwd_pts = [(578, 96), (606, 96), (606, 104), (630, 104)]
    ch_b_fwd_origin = (606, 104)

    # Channel B return (Node 3 -> Node 2, bottom bus): (630,154) -> (606,154) -> (606,162) -> (578,162)
    ch_b_rev_pts = [(630, 154), (606, 154), (606, 162), (578, 162)]
    ch_b_rev_origin = (606, 162)

    # Channel A return (Node 2 -> Node 1, bottom bus): (322,162) -> (294,162) -> (294,154) -> (270,154)
    ch_a_rev_pts = [(322, 162), (294, 162), (294, 154), (270, 154)]
    ch_a_rev_origin = (294, 154)

    kf_af = _build_orthogonal_keyframes("pktAFwd", ch_a_fwd_pts, ch_a_fwd_origin)
    kf_bf = _build_orthogonal_keyframes("pktBFwd", ch_b_fwd_pts, ch_b_fwd_origin)
    kf_br = _build_orthogonal_keyframes("pktBRev", ch_b_rev_pts, ch_b_rev_origin)
    kf_ar = _build_orthogonal_keyframes("pktARev", ch_a_rev_pts, ch_a_rev_origin)

    css = f"""
    .sprite-bob-a {{ animation: spriteBob 1.6s steps(2, end) infinite; }}
    .sprite-bob-b {{ animation: spriteBob 1.6s steps(2, end) -0.5s infinite; }}
    .sprite-bob-c {{ animation: spriteBob 1.6s steps(2, end) -1.0s infinite; }}
    .sheen-sweep {{ animation: sheenSlide 4.2s linear infinite; }}
    .pkt-af-1 {{ animation: pktAFwd 2.2s step-end infinite; }}
    .pkt-af-2 {{ animation: pktAFwd 2.2s step-end -1.1s infinite; }}
    .pkt-bf-1 {{ animation: pktBFwd 2.2s step-end -0.45s infinite; }}
    .pkt-bf-2 {{ animation: pktBFwd 2.2s step-end -1.55s infinite; }}
    .pkt-br-1 {{ animation: pktBRev 2.2s step-end infinite; }}
    .pkt-br-2 {{ animation: pktBRev 2.2s step-end -1.1s infinite; }}
    .pkt-ar-1 {{ animation: pktARev 2.2s step-end -0.45s infinite; }}
    .pkt-ar-2 {{ animation: pktARev 2.2s step-end -1.55s infinite; }}
    @keyframes spriteBob {{
      0% {{ transform: translateY(0px); }}
      50% {{ transform: translateY(-2px); }}
      100% {{ transform: translateY(0px); }}
    }}
    @keyframes sheenSlide {{
      0% {{ transform: translateX(-110px); opacity: 0.0; }}
      18% {{ opacity: 0.28; }}
      82% {{ opacity: 0.28; }}
      100% {{ transform: translateX(270px); opacity: 0.0; }}
    }}
    {kf_af}
    {kf_bf}
    {kf_br}
    {kf_ar}
    @media (prefers-reduced-motion: reduce) {{
      * {{ animation: none !important; }}
    }}
    """

    # Header pixel-bitmap title: "DIGITAL MIND <-> PHYSICAL BODY"
    header_text = "DIGITAL MIND <-> PHYSICAL BODY"
    header_w = pixel_text_width(header_text, scale=2, gap=1)
    header_x = (900 - header_w) // 2
    header_path, _ = pixel_text_path(header_text, header_x, 19, scale=2, gap=1)

    # Subtle 16px pixel dot-grid inside schematic workspace via compact <pattern>
    grid_dots = '<rect x="14" y="50" width="872" height="156" fill="url(#dotGrid)" shape-rendering="crispEdges"/>'

    # Outer RPG frame
    outer_frame = stepped_box(
        4, 4, 892, 242,
        fill=str(t["plate"]),
        stroke=str(t["primary"]),
        step=4,
        thickness=2,
        inner_trim=str(t["border_dim"]),
    )

    # Top header band divider
    top_divider = (
        f'<rect x="10" y="44" width="880" height="2" fill="{t["border_dim"]}" shape-rendering="crispEdges"/>'
        f'<rect x="14" y="46" width="872" height="2" fill="{t["track"]}" shape-rendering="crispEdges"/>'
    )

    # Left and right header tags (generous horizontal room around centered 352px title:
    # header spans x=274..626, so left tag has x=18..255, right tag has x=645..882!)
    left_tag_box = stepped_box(18, 15, 198, 22, fill=str(t["track"]), stroke=str(t["border_dim"]), step=2, thickness=2)
    right_tag_box = stepped_box(734, 15, 148, 22, fill=str(t["track"]), stroke=str(t["border_dim"]), step=2, thickness=2)

    # Helper to build each architectural node
    def build_node(
        x: int,
        y: int,
        w: int,
        h: int,
        header_label: str,
        role_title: str,
        role_sub: str,
        stack_1: str,
        stack_2: str,
        sprite_key: str,
        bob_cls: str,
        focal: bool = False,
    ) -> str:
        box = stepped_box(
            x, y, w, h,
            fill=str(t["panel"]),
            stroke=str(t["primary"]) if focal else str(t["secondary"]),
            step=4,
            thickness=2,
            inner_trim=str(t["muted"]) if focal else None,
        )
        # Header band inside node (focal node sits cleanly inside its stepped inner_trim)
        if focal:
            hx, hy, hw, hh = x + 6, y + 6, w - 12, 22
            header_bg = (
                f'<rect x="{hx}" y="{hy}" width="{hw}" height="{hh}" fill="url(#focalGrad)" shape-rendering="crispEdges"/>'
                f'<g clip-path="url(#node2HeaderClip)">'
                f'<polygon class="sheen-sweep" points="{hx},{hy} {hx + 36},{hy} {hx + 20},{hy + hh} {hx - 16},{hy + hh}" '
                f'fill="{t["bright"] if mode == "dark" else t["plate"]}" opacity="0.0"/>'
                f'</g>'
                f'<rect x="{hx}" y="{hy + hh}" width="{hw}" height="2" fill="{t["muted"]}" shape-rendering="crispEdges"/>'
            )
            h_ink = str(t["focal_ink"])
            diamond_fill = str(t["focal_ink"])
        else:
            hx, hy, hw, hh = x + 4, y + 4, w - 8, 22
            header_bg = (
                f'<rect x="{hx}" y="{hy}" width="{hw}" height="{hh}" fill="{t["track"]}" shape-rendering="crispEdges"/>'
                f'<rect x="{hx}" y="{hy + hh}" width="{hw}" height="2" fill="{t["border_dim"]}" shape-rendering="crispEdges"/>'
            )
            h_ink = str(t["primary"])
            diamond_fill = str(t["secondary"])

        # Sprite socket well (44x44 housing 16x16 @ 2px = 32x32)
        wx, wy = x + 12, (y + 38 if focal else y + 34)
        well = stepped_box(wx, wy, 44, 44, fill=str(t["well_bg"]), stroke=str(t["well_border"]), step=2, thickness=2)
        sp_paths = "\n      ".join(sprite_to_paths(SPRITES[sprite_key], wx + 6, wy + 6, 2, sprite_pal))

        # Divider between icon/role row and stack lines
        div_y = y + 86 if not focal else y + 92
        stack1_y = div_y + 18
        stack2_y = div_y + 34

        # Hardware solder-pad pins on left/right edges where traces dock
        pin_parts: List[str] = []
        if x > 100:  # left pins
            pin_parts.append(f'<rect x="{x - 4}" y="94" width="4" height="6" fill="{t["secondary"]}" shape-rendering="crispEdges"/>' if focal else
                             f'<rect x="{x - 4}" y="102" width="4" height="6" fill="{t["secondary"]}" shape-rendering="crispEdges"/>')
            pin_parts.append(f'<rect x="{x - 4}" y="160" width="4" height="6" fill="{t["secondary"]}" shape-rendering="crispEdges"/>' if focal else
                             f'<rect x="{x - 4}" y="152" width="4" height="6" fill="{t["secondary"]}" shape-rendering="crispEdges"/>')
        if x < 600:  # right pins
            pin_parts.append(f'<rect x="{x + w}" y="94" width="4" height="6" fill="{t["secondary"]}" shape-rendering="crispEdges"/>' if focal else
                             f'<rect x="{x + w}" y="102" width="4" height="6" fill="{t["secondary"]}" shape-rendering="crispEdges"/>')
            pin_parts.append(f'<rect x="{x + w}" y="160" width="4" height="6" fill="{t["secondary"]}" shape-rendering="crispEdges"/>' if focal else
                             f'<rect x="{x + w}" y="152" width="4" height="6" fill="{t["secondary"]}" shape-rendering="crispEdges"/>')

        return f"""  <g>
    {box}
    {header_bg}
    {pixel_diamond(hx + 8, hy + 8, diamond_fill, size=2)}
    <text x="{hx + 20}" y="{hy + 15}" font-family="{MONO_FONT}" font-size="10.2" font-weight="700" fill="{h_ink}">{escape(header_label)}</text>
    {well}
    <g class="{bob_cls}">
      {sp_paths}
    </g>
    <text x="{wx + 54}" y="{wy + 17}" font-family="{MONO_FONT}" font-size="10.5" font-weight="700" fill="{t["primary"]}">{escape(role_title)}</text>
    <text x="{wx + 54}" y="{wy + 33}" font-family="{MONO_FONT}" font-size="9.5" fill="{t["muted"]}">{escape(role_sub)}</text>
    <rect x="{x + 12}" y="{div_y}" width="{w - 24}" height="2" fill="{t["border_dim"]}" shape-rendering="crispEdges"/>
    <text x="{x + 12}" y="{stack1_y}" font-family="{MONO_FONT}" font-size="9.6" font-weight="700" fill="{t["primary"]}">{escape(stack_1)}</text>
    <text x="{x + 12}" y="{stack2_y}" font-family="{MONO_FONT}" font-size="9.4" fill="{t["secondary"]}">{escape(stack_2)}</text>
    {"".join(pin_parts)}
  </g>"""

    node1 = build_node(
        x=18, y=60, w=250, h=138,
        header_label="NODE 01 · PHYSICAL LAYER",
        role_title="SENSORS & ACTUATORS",
        role_sub="EDGE HARDWARE RUNTIME",
        stack_1="ROS 2 · ESP32 · Arduino",
        stack_2="URDF · RViz · NFC · IR · Sensors",
        sprite_key="node_physical",
        bob_cls="sprite-bob-a",
        focal=False,
    )
    node2 = build_node(
        x=325, y=56, w=250, h=146,
        header_label="NODE 02 · BACKEND BUS",
        role_title="API & STATE BRIDGE",
        role_sub="SERVICE & DATA MESH",
        stack_1="FastAPI · Docker · PostgreSQL",
        stack_2="SQLite · Supabase · REST · Pytest",
        sprite_key="node_backend",
        bob_cls="sprite-bob-b",
        focal=True,
    )
    node3 = build_node(
        x=632, y=60, w=250, h=138,
        header_label="NODE 03 · AGENT CORE",
        role_title="PLANNING & MEMORY",
        role_sub="AUTONOMOUS REASONING",
        stack_1="LangGraph · LangChain · Ollama",
        stack_2="RAG · ChromaDB · Memory · Evals",
        sprite_key="node_agent",
        bob_cls="sprite-bob-c",
        focal=False,
    )

    # Orthogonal 90-degree stepped PCB trace lines + pixel via junctions + arrowheads
    trace_c = str(t["border_dim"])
    trace_hi = str(t["muted"])

    def pixel_arrow_right(ax: int, ay: int, fill: str) -> str:
        # 6x10 pixel right-pointing arrowhead tip at (ax+6, ay+1)
        cmds = [
            f"M{ax} {ay - 4}h2v10h-2z",
            f"M{ax + 2} {ay - 2}h2v6h-2z",
            f"M{ax + 4} {ay}h2v2h-2z",
        ]
        return f'<path d="{"".join(cmds)}" fill="{fill}" shape-rendering="crispEdges"/>'

    def pixel_arrow_left(ax: int, ay: int, fill: str) -> str:
        # 6x10 pixel left-pointing arrowhead tip at (ax, ay+1)
        cmds = [
            f"M{ax} {ay}h2v2h-2z",
            f"M{ax + 2} {ay - 2}h2v6h-2z",
            f"M{ax + 4} {ay - 4}h2v10h-2z",
        ]
        return f'<path d="{"".join(cmds)}" fill="{fill}" shape-rendering="crispEdges"/>'

    def pcb_via(vx: int, vy: int) -> str:
        return (
            f'<rect x="{vx - 3}" y="{vy - 3}" width="6" height="6" fill="{trace_hi}" shape-rendering="crispEdges"/>'
            f'<rect x="{vx - 1}" y="{vy - 1}" width="2" height="2" fill="{t["plate"]}" shape-rendering="crispEdges"/>'
        )

    traces_svg = f"""  <g>
    <!-- Channel A Upper Forward Trace (Node 01 -> Node 02) -->
    <path d="M270 105 H295 V97 H320" fill="none" stroke="{trace_c}" stroke-width="4" shape-rendering="crispEdges"/>
    <path d="M270 105 H295 V97 H320" fill="none" stroke="{trace_hi}" stroke-width="2" shape-rendering="crispEdges"/>
    {pcb_via(295, 105)}
    {pcb_via(295, 97)}
    {pixel_arrow_right(315, 96, str(t["secondary"]))}
    <text x="296" y="85" text-anchor="middle" font-family="{MONO_FONT}" font-size="8.2" font-weight="700" fill="{t["muted"]}">/SENSE</text>

    <!-- Channel B Upper Forward Trace (Node 02 -> Node 03) -->
    <path d="M578 97 H607 V105 H628" fill="none" stroke="{trace_c}" stroke-width="4" shape-rendering="crispEdges"/>
    <path d="M578 97 H607 V105 H628" fill="none" stroke="{trace_hi}" stroke-width="2" shape-rendering="crispEdges"/>
    {pcb_via(607, 97)}
    {pcb_via(607, 105)}
    {pixel_arrow_right(622, 104, str(t["secondary"]))}
    <text x="603" y="85" text-anchor="middle" font-family="{MONO_FONT}" font-size="8.2" font-weight="700" fill="{t["muted"]}">/STATE</text>

    <!-- Channel B Lower Return Trace (Node 03 -> Node 02) -->
    <path d="M630 155 H607 V163 H580" fill="none" stroke="{trace_c}" stroke-width="4" shape-rendering="crispEdges"/>
    <path d="M630 155 H607 V163 H580" fill="none" stroke="{trace_hi}" stroke-width="2" shape-rendering="crispEdges"/>
    {pcb_via(607, 155)}
    {pcb_via(607, 163)}
    {pixel_arrow_left(579, 162, str(t["secondary"]))}
    <text x="603" y="179" text-anchor="middle" font-family="{MONO_FONT}" font-size="8.2" font-weight="700" fill="{t["muted"]}">/PLAN</text>

    <!-- Channel A Lower Return Trace (Node 02 -> Node 01) -->
    <path d="M322 163 H295 V155 H272" fill="none" stroke="{trace_c}" stroke-width="4" shape-rendering="crispEdges"/>
    <path d="M322 163 H295 V155 H272" fill="none" stroke="{trace_hi}" stroke-width="2" shape-rendering="crispEdges"/>
    {pcb_via(295, 163)}
    {pcb_via(295, 155)}
    {pixel_arrow_left(272, 154, str(t["secondary"]))}
    <text x="296" y="179" text-anchor="middle" font-family="{MONO_FONT}" font-size="8.2" font-weight="700" fill="{t["muted"]}">/ACT</text>

    <!-- Subtle decorative bus rail ruler ticks between channels -->
    <rect x="284" y="128" width="24" height="2" fill="{t["track"]}" shape-rendering="crispEdges"/>
    <rect x="592" y="128" width="24" height="2" fill="{t["track"]}" shape-rendering="crispEdges"/>
  </g>"""

    # Animated 4x4px cream/charcoal-gradient pixel data packets (authored on trace for static still frame)
    def packet_rect(cx: int, cy: int, cls: str) -> str:
        # 4x4 pixel packet centered on trace (cx-2, cy-2) with crisp 6x6 outer border halo
        return (
            f'<g class="{cls}">'
            f'<rect x="{cx - 3}" y="{cy - 3}" width="6" height="6" fill="{t["plate"]}" shape-rendering="crispEdges"/>'
            f'<rect x="{cx - 2}" y="{cy - 2}" width="4" height="4" fill="url(#focalGrad)" shape-rendering="crispEdges"/>'
            f'</g>'
        )

    packets_svg = f"""  <g>
    {packet_rect(ch_a_fwd_origin[0] + 1, ch_a_fwd_origin[1] + 1, "pkt-af-1")}
    {packet_rect(ch_a_fwd_origin[0] + 1, ch_a_fwd_origin[1] + 1, "pkt-af-2")}
    {packet_rect(ch_b_fwd_origin[0] + 1, ch_b_fwd_origin[1] + 1, "pkt-bf-1")}
    {packet_rect(ch_b_fwd_origin[0] + 1, ch_b_fwd_origin[1] + 1, "pkt-bf-2")}
    {packet_rect(ch_b_rev_origin[0] + 1, ch_b_rev_origin[1] + 1, "pkt-br-1")}
    {packet_rect(ch_b_rev_origin[0] + 1, ch_b_rev_origin[1] + 1, "pkt-br-2")}
    {packet_rect(ch_a_rev_origin[0] + 1, ch_a_rev_origin[1] + 1, "pkt-ar-1")}
    {packet_rect(ch_a_rev_origin[0] + 1, ch_a_rev_origin[1] + 1, "pkt-ar-2")}
  </g>"""

    # Bottom pixel bus legend bar (y=210..236, x=18..882)
    legend_box = stepped_box(
        18, 210, 864, 26,
        fill=str(t["track"]),
        stroke=str(t["border_dim"]),
        step=2,
        thickness=2,
    )
    # 8-bit chevron icon (no pulsing dot!)
    chevron_cmds = (
        "M28 219h2v2h-2zM30 221h2v2h-2zM32 223h2v2h-2zM30 225h2v2h-2zM28 227h2v2h-2z"
        "M35 219h2v2h-2zM37 221h2v2h-2zM39 223h2v2h-2zM37 225h2v2h-2zM35 227h2v2h-2z"
    )
    legend_svg = f"""  <g>
    {legend_box}
    <path d="{chevron_cmds}" fill="url(#focalGrad)" shape-rendering="crispEdges"/>
    <text x="48" y="227" font-family="{MONO_FONT}" font-size="10.8" font-weight="700" fill="{t["primary"]}">TOPIC:</text>
    <text x="96" y="227" font-family="{MONO_FONT}" font-size="10.8" fill="{t["secondary"]}">/perception -&gt; /api_bridge -&gt; /agent_planner -&gt; /actuators</text>
    <text x="868" y="227" text-anchor="end" font-family="{MONO_FONT}" font-size="9.5" font-weight="700" fill="{t["muted"]}">[ 2-WAY BUS ]</text>
  </g>"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 250" width="900" height="250" role="img" aria-labelledby="schematic-title">
  <title id="schematic-title">8-Bit Hardware-to-Agent Bus Schematic: Digital Mind to Physical Body (ROS 2, FastAPI, LangGraph)</title>
  <defs>
    <linearGradient id="focalGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{g0}"/>
      <stop offset="50%" stop-color="{g1}"/>
      <stop offset="100%" stop-color="{g2}"/>
    </linearGradient>
    <pattern id="dotGrid" width="16" height="16" patternUnits="userSpaceOnUse">
      <rect x="6" y="6" width="2" height="2" fill="{t["track"]}" shape-rendering="crispEdges"/>
    </pattern>
    <clipPath id="node2HeaderClip">
      <rect x="331" y="62" width="238" height="22"/>
    </clipPath>
  </defs>
  <style>{css}</style>

  <!-- Full-bleed opaque plate for GitHub Light / Dark Default / Dark Dimmed safety -->
  <rect width="900" height="250" fill="{t["plate"]}" shape-rendering="crispEdges"/>
  {outer_frame}
  {grid_dots}

  <!-- Top Header Strip -->
  {left_tag_box}
  <text x="117" y="29" text-anchor="middle" font-family="{MONO_FONT}" font-size="9.8" font-weight="700" fill="{t["secondary"]}">rqt_graph x LangGraph</text>

  <path d="{header_path}" fill="url(#focalGrad)" shape-rendering="crispEdges"/>

  {right_tag_box}
  {pixel_diamond(744, 23, str(t["secondary"]), size=2)}
  <text x="758" y="29" font-family="{MONO_FONT}" font-size="9.6" font-weight="700" fill="{t["muted"]}">HW-AGENT BUS</text>
  {top_divider}

  <!-- Orthogonal 90-degree Stepped PCB Traces -->
{traces_svg}

  <!-- Three Pixel-Framed Architectural Modules -->
{node1}
{node2}
{node3}

  <!-- Marching 4x4 Pixel Data Packets -->
{packets_svg}

  <!-- Bottom Pixel Bus Legend -->
{legend_svg}
</svg>
"""


# =============================================================================
# 2. SIX 8-BIT RPG QUEST / CARTRIDGE PROJECT CARDS (440 x 156)
# =============================================================================

CARDS: List[Dict[str, object]] = [
    {
        "slug": "card-01-business",
        "tag": "QUEST 01 · ACTIVE SPRINT",
        "badge": "ACTIVE",
        "sprite": "card_business",
        "title": "Business-Builder Agent",
        "desc1": "Autonomous AI agent that plans, scaffolds,",
        "desc2": "and builds a business end-to-end.",
        "tech": ["Python", "LangGraph", "Agents", "WIP"],
        "focal": True,
    },
    {
        "slug": "card-02-memory",
        "tag": "SYS-02 · AGENT MEMORY",
        "badge": "MEMORY",
        "sprite": "card_memory",
        "title": "Self-Improving Memory Agent",
        "desc1": "Extracts, scores, updates, and retrieves",
        "desc2": "persistent episodic memory across chats.",
        "tech": ["LangGraph", "SQLite", "Pydantic"],
        "focal": False,
    },
    {
        "slug": "card-03-research",
        "tag": "SYS-03 · AUTONOMOUS RESEARCH",
        "badge": "ARXIV",
        "sprite": "card_research",
        "title": "Autonomous Research Agent",
        "desc1": "Discovers arXiv papers, critiques limits,",
        "desc2": "and synthesizes structured reports.",
        "tech": ["LangGraph", "arXiv API", "Python"],
        "focal": False,
    },
    {
        "slug": "card-04-invento",
        "tag": "SYS-04 · VOICE AI",
        "badge": "VOICE",
        "sprite": "card_invento",
        "title": "Invento Voice",
        "desc1": "Voice-first inventory assistant letting",
        "desc2": "small shops manage stock naturally.",
        "tech": ["React", "FastAPI", "Gemini", "Postgres"],
        "focal": False,
    },
    {
        "slug": "card-05-robotics",
        "tag": "SYS-05 · HARDWARE BENCH",
        "badge": "ROS 2",
        "sprite": "card_robotics",
        "title": "Robotics & Embedded Lab",
        "desc1": "ROS 2 simulation, ESP32 wireless/NFC/IR",
        "desc2": "comms, and autonomous hardware builds.",
        "tech": ["ROS 2", "C++", "ESP32", "URDF"],
        "focal": False,
    },
    {
        "slug": "card-06-rag",
        "tag": "SYS-06 · RETRIEVAL",
        "badge": "RAG",
        "sprite": "card_rag",
        "title": "Retrieval-Augmented Systems",
        "desc1": "Hybrid retrieval, vector search, local",
        "desc2": "embeddings, and grounded context QA.",
        "tech": ["LangChain", "ChromaDB", "Ollama"],
        "focal": False,
    },
]


def build_card_svg(card: Dict[str, object], mode: str) -> str:
    t = THEMES[mode]
    g0, g1, g2 = t["grad_stops"]  # type: ignore[misc]
    sprite_pal: Dict[str, str] = t["sprite"]  # type: ignore[assignment]

    slug = str(card["slug"])
    tag = str(card["tag"])
    badge = str(card["badge"])
    sprite_key = str(card["sprite"])
    title = str(card["title"])
    desc1 = str(card["desc1"])
    desc2 = str(card["desc2"])
    tech_list: List[str] = list(card["tech"])  # type: ignore[arg-type]
    is_focal = bool(card["focal"])

    # CSS animations (2-frame stepped pixel sprite bob + sparkle; plus stepped XP bar & header sheen on Card 01)
    extra_css = ""
    if is_focal:
        extra_css = """
    .header-sheen { animation: headerSweep 3.8s linear infinite; }
    .prog-b1 { animation: progStep1 2.0s steps(1, end) infinite; }
    .prog-b2 { animation: progStep2 2.0s steps(1, end) infinite; }
    .prog-b3 { animation: progStep3 2.0s steps(1, end) infinite; }
    @keyframes headerSweep {
      0% { transform: translateX(-80px); opacity: 0.0; }
      18% { opacity: 0.30; }
      82% { opacity: 0.30; }
      100% { transform: translateX(440px); opacity: 0.0; }
    }
    @keyframes progStep1 {
      0%, 74% { opacity: 1; }
      75%, 99% { opacity: 0.25; }
      100% { opacity: 1; }
    }
    @keyframes progStep2 {
      0%, 24% { opacity: 1; }
      25%, 49% { opacity: 0.25; }
      50%, 100% { opacity: 1; }
    }
    @keyframes progStep3 {
      0%, 49% { opacity: 0.25; }
      50%, 99% { opacity: 1; }
      100% { opacity: 0.25; }
    }
        """

    css = f"""
    .sprite-idle {{ animation: spriteStep 1.2s steps(2, end) infinite; }}
    .sparkle-a {{ animation: sparkleFlipA 1.2s steps(2, end) infinite; }}
    .sparkle-b {{ animation: sparkleFlipB 1.2s steps(2, end) infinite; }}
    @keyframes spriteStep {{
      0% {{ transform: translateY(0px); }}
      50% {{ transform: translateY(-2px); }}
      100% {{ transform: translateY(0px); }}
    }}
    @keyframes sparkleFlipA {{
      0% {{ opacity: 0.95; }}
      50% {{ opacity: 0.15; }}
      100% {{ opacity: 0.95; }}
    }}
    @keyframes sparkleFlipB {{
      0% {{ opacity: 0.15; }}
      50% {{ opacity: 0.95; }}
      100% {{ opacity: 0.15; }}
    }}
    {extra_css}
    @media (prefers-reduced-motion: reduce) {{
      * {{ animation: none !important; }}
    }}
    """

    # Outer stepped cartridge shell
    outer_frame = stepped_box(
        4, 4, 432, 148,
        fill=str(t["panel"]),
        stroke=str(t["primary"]) if is_focal else str(t["secondary"]),
        step=4,
        thickness=2,
        inner_trim=str(t["muted"]) if is_focal else str(t["border_dim"]),
    )

    # Top cartridge grip ridges (classic Game Boy cartridge texture in upper-right corner)
    ridge_color = str(t["focal_sub_ink"]) if is_focal else str(t["border_dim"])
    grip_ridges = (
        f'<rect x="330" y="15" width="22" height="2" fill="{ridge_color}" shape-rendering="crispEdges"/>'
        f'<rect x="330" y="19" width="22" height="2" fill="{ridge_color}" shape-rendering="crispEdges"/>'
        f'<rect x="330" y="23" width="22" height="2" fill="{ridge_color}" shape-rendering="crispEdges"/>'
    )

    # Top cartridge header bar sitting cleanly inside stepped inner_trim (x=10..430, y=10..30, h=20)
    if is_focal:
        header_svg = f"""  <g>
    <rect x="10" y="10" width="420" height="20" fill="url(#focalGrad)" shape-rendering="crispEdges"/>
    <g clip-path="url(#cardHeaderClip)">
      <polygon class="header-sheen" points="10,10 48,10 32,30 -6,30" fill="{t["bright"] if mode == "dark" else t["plate"]}" opacity="0.0"/>
    </g>
    <rect x="10" y="30" width="420" height="2" fill="{t["muted"]}" shape-rendering="crispEdges"/>
    {pixel_star(16, 15, str(t["focal_ink"]), size=2)}
    <text x="32" y="24" font-family="{MONO_FONT}" font-size="10.2" font-weight="700" fill="{t["focal_ink"]}">{escape(tag)}</text>
    {grip_ridges}
    <text x="422" y="24" text-anchor="end" font-family="{MONO_FONT}" font-size="9.5" font-weight="700" fill="{t["focal_ink"]}">[ {escape(badge)} ]</text>
  </g>"""
    else:
        header_svg = f"""  <g>
    <rect x="10" y="10" width="420" height="20" fill="{t["track"]}" shape-rendering="crispEdges"/>
    <rect x="10" y="30" width="420" height="2" fill="{t["border_dim"]}" shape-rendering="crispEdges"/>
    {pixel_diamond(18, 17, str(t["secondary"]), size=2)}
    <text x="30" y="24" font-family="{MONO_FONT}" font-size="10.0" font-weight="700" fill="{t["secondary"]}">{escape(tag)}</text>
    {grip_ridges}
    <text x="422" y="24" text-anchor="end" font-family="{MONO_FONT}" font-size="9.2" font-weight="700" fill="{t["muted"]}">[ {escape(badge)} ]</text>
  </g>"""

    # Left 8-bit Sprite Chamber (x=14..74, y=38..106, w=60, h=68)
    # Houses 16x16 sprite at px=3 (48x48) positioned at (20, 47)
    well_box = stepped_box(
        14, 38, 60, 68,
        fill=str(t["well_bg"]),
        stroke=str(t["muted"]) if is_focal else str(t["well_border"]),
        step=2,
        thickness=2,
    )
    # Crisp pixel shadow pad below sprite inside well
    shadow_pad = f'<rect x="26" y="98" width="36" height="2" fill="{t["border_dim"]}" shape-rendering="crispEdges"/>'
    # Tiny 2-frame alternating 4-point pixel sparkles in upper corners of well
    sparkle_fill = str(t["bright"]) if mode == "dark" else str(t["primary"])
    sp_a = f'<g class="sparkle-a">{pixel_diamond(19, 43, sparkle_fill, size=1)}</g>'
    sp_b = f'<g class="sparkle-b">{pixel_diamond(66, 91, str(t["muted"]), size=1)}</g>'
    sprite_paths = "\n      ".join(sprite_to_paths(SPRITES[sprite_key], 20, 47, 3, sprite_pal))

    sprite_chamber = f"""  <g>
    {well_box}
    {shadow_pad}
    {sp_a}
    {sp_b}
    <g class="sprite-idle">
      {sprite_paths}
    </g>
  </g>"""

    # Right text block (x=86..426 -> 340px width!)
    if is_focal:
        # Active Quest card: compact title + 2 desc lines + animated stepped pixel progress bar!
        title_y = 52
        desc1_y = 69
        desc2_y = 83

        # Stepped pixel progress bar at y=92..104 (x=138..374, w=236 -> 19 crisp segments!)
        bar_x, bar_y, bar_w, bar_h = 138, 92, 236, 12
        bar_box = stepped_box(
            bar_x, bar_y, bar_w, bar_h,
            fill=str(t["well_bg"]),
            stroke=str(t["muted"]),
            step=2,
            thickness=2,
        )
        # 19 segments of 9x6px (pitch 12px): 12 solid + 3 animated stepped XP blocks (14/19 = 74% static!) + 4 dim slots
        seg_parts: List[str] = []
        for idx in range(19):
            sx = bar_x + 5 + idx * 12
            sy = bar_y + 3
            if idx < 12:
                seg_parts.append(
                    f'<rect x="{sx}" y="{sy}" width="9" height="6" fill="url(#focalGrad)" shape-rendering="crispEdges"/>'
                )
            elif idx == 12:
                seg_parts.append(
                    f'<rect class="prog-b1" x="{sx}" y="{sy}" width="9" height="6" fill="url(#focalGrad)" shape-rendering="crispEdges"/>'
                )
            elif idx == 13:
                seg_parts.append(
                    f'<rect class="prog-b2" x="{sx}" y="{sy}" width="9" height="6" fill="url(#focalGrad)" shape-rendering="crispEdges"/>'
                )
            elif idx == 14:
                seg_parts.append(
                    f'<rect class="prog-b3" x="{sx}" y="{sy}" width="9" height="6" fill="url(#focalGrad)" shape-rendering="crispEdges"/>'
                )
            else:
                seg_parts.append(
                    f'<rect x="{sx}" y="{sy}" width="9" height="6" fill="{t["track"]}" shape-rendering="crispEdges"/>'
                )

        progress_svg = f"""  <g>
    <text x="86" y="101" font-family="{MONO_FONT}" font-size="9.0" font-weight="700" fill="{t["muted"]}">PROGRESS</text>
    {bar_box}
    {"".join(seg_parts)}
    <text x="424" y="101" text-anchor="end" font-family="{MONO_FONT}" font-size="9.0" font-weight="700" fill="{t["primary"]}">75% XP</text>
  </g>"""
    else:
        title_y = 55
        desc1_y = 76
        desc2_y = 93
        progress_svg = ""

    # Pixel horizontal divider rule above bottom tech pills
    divider_svg = (
        f'<rect x="14" y="112" width="412" height="2" fill="{t["border_dim"]}" shape-rendering="crispEdges"/>'
    )

    # Bottom stepped pixel tech pills (y=120..140)
    pill_parts: List[str] = []
    cur_x = 14
    for idx, tech in enumerate(tech_list):
        pill_svg, pw = pixel_pill(cur_x, 120, tech, t, focal=(is_focal and idx == len(tech_list) - 1))
        pill_parts.append(pill_svg)
        cur_x += pw + 6

    # Right-aligned crisp pixel action hint ">>" (signals clickability without clutter)
    arrow_x = 411
    arrow_y = 125
    open_chevrons = (
        f'<path d="M{arrow_x} {arrow_y}h2v2h-2zM{arrow_x + 2} {arrow_y + 2}h2v2h-2z'
        f'M{arrow_x + 4} {arrow_y + 4}h2v2h-2zM{arrow_x + 2} {arrow_y + 6}h2v2h-2zM{arrow_x} {arrow_y + 8}h2v2h-2z'
        f'M{arrow_x + 7} {arrow_y}h2v2h-2zM{arrow_x + 9} {arrow_y + 2}h2v2h-2z'
        f'M{arrow_x + 11} {arrow_y + 4}h2v2h-2zM{arrow_x + 9} {arrow_y + 6}h2v2h-2zM{arrow_x + 7} {arrow_y + 8}h2v2h-2z" '
        f'fill="{t["muted"]}" shape-rendering="crispEdges"/>'
    )

    clip_def = (
        '\n    <clipPath id="cardHeaderClip"><rect x="10" y="10" width="420" height="20"/></clipPath>'
        if is_focal
        else ""
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 440 156" width="440" height="156" role="img" aria-labelledby="{slug}-title">
  <title id="{slug}-title">{escape(title)} — {escape(tag)}</title>
  <defs>
    <linearGradient id="focalGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{g0}"/>
      <stop offset="50%" stop-color="{g1}"/>
      <stop offset="100%" stop-color="{g2}"/>
    </linearGradient>{clip_def}
  </defs>
  <style>{css}</style>

  <!-- Full-bleed opaque plate for GitHub Light / Dark Default / Dark Dimmed safety -->
  <rect width="440" height="156" fill="{t["plate"]}" shape-rendering="crispEdges"/>
  {outer_frame}

  <!-- Top Cartridge Header -->
{header_svg}

  <!-- 8-Bit Sprite Chamber -->
{sprite_chamber}

  <!-- Project Title & Engineering Mechanism -->
  <text x="86" y="{title_y}" font-family="{MONO_FONT}" font-size="14.2" font-weight="700" fill="{t["primary"]}">{escape(title)}</text>
  <text x="86" y="{desc1_y}" font-family="{MONO_FONT}" font-size="10.4" fill="{t["secondary"]}">{escape(desc1)}</text>
  <text x="86" y="{desc2_y}" font-family="{MONO_FONT}" font-size="10.4" fill="{t["secondary"]}">{escape(desc2)}</text>
{progress_svg}

  <!-- Bottom Tech Stack Pills -->
  {divider_svg}
  {"".join(pill_parts)}
  {open_chevrons}
</svg>
"""


# =============================================================================
# VALIDATION & BUILD RUNNER
# =============================================================================

HEX_RE = re.compile(r"#[0-9A-Fa-f]{6}\b")


def validate_svg(path: Path, svg_text: str, mode: str) -> int:
    """Validate well-formed XML, strict palette compliance, security rules, and file size."""
    # 1. XML parse check
    root = ET.fromstring(svg_text)
    assert root.tag.endswith("svg"), f"{path.name}: root is not <svg>"

    # 2. Forbidden constructs check
    lower = svg_text.lower()
    for forbidden in ("<foreignobject", "<script", "@import", "http://", "https://", "rx=", "ry="):
        # Allow xmlns="http://www.w3.org/2000/svg"
        if forbidden == "http://":
            cleaned = lower.replace("http://www.w3.org/2000/svg", "")
            assert forbidden not in cleaned, f"{path.name}: forbidden external http:// reference"
        else:
            assert forbidden not in lower, f"{path.name}: forbidden token {forbidden!r}"

    # 3. Required accessibility & reduced motion
    assert "<title" in lower, f"{path.name}: missing <title>"
    assert "prefers-reduced-motion: reduce" in lower, f"{path.name}: missing reduced-motion rule"

    # 4. Strict color palette check (ZERO color accents!)
    allowed = THEMES[mode]["allowed_hex"]  # type: ignore[index]
    found_hex = {m.upper() for m in HEX_RE.findall(svg_text)}
    disallowed = found_hex - allowed  # type: ignore[operator]
    assert not disallowed, f"{path.name}: disallowed colors {disallowed} (allowed: {allowed})"

    # 5. Size cap < 80 KB
    size_bytes = len(svg_text.encode("utf-8"))
    assert size_bytes < 80_000, f"{path.name}: size {size_bytes} exceeds 80 KB"
    return size_bytes


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    results: List[Tuple[Path, int]] = []

    # 1. Build Schematic Bench (dark + light)
    for mode in ("dark", "light"):
        out_path = ASSETS_DIR / f"schematic-bench-{mode}.svg"
        svg_text = build_schematic_svg(mode)
        size = validate_svg(out_path, svg_text, mode)
        out_path.write_text(svg_text, encoding="utf-8")
        results.append((out_path, size))

    # 2. Build 6 RPG Quest / Cartridge Cards (dark + light)
    for card in CARDS:
        slug = str(card["slug"])
        for mode in ("dark", "light"):
            out_path = ASSETS_DIR / f"{slug}-{mode}.svg"
            svg_text = build_card_svg(card, mode)
            size = validate_svg(out_path, svg_text, mode)
            out_path.write_text(svg_text, encoding="utf-8")
            results.append((out_path, size))

    print(f"Generated and validated {len(results)} SVGs:")
    for path, size in results:
        print(f"  OK  {path}  ({size:,} bytes)")


if __name__ == "__main__":
    main()
