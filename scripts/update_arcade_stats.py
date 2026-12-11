#!/usr/bin/env python3
"""Generate Naman MP's 8-bit arcade telemetry strip SVGs (dark + light).

Usage:
  # Local static / fallback build (no network or token required):
  python3 scripts/update_arcade_stats.py --static

  # Live GitHub Actions build (uses GITHUB_TOKEN env var + GraphQL API):
  python3 scripts/update_arcade_stats.py --user Naman-MP
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple
from xml.sax.saxutils import escape

ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"

MONO_FONT = (
    "ui-monospace, 'SFMono-Regular', 'Cascadia Code', "
    "Menlo, Consolas, 'Liberation Mono', monospace"
)

# Shared Pitch Black + Heavy Cream / Warm Beige palette (ZERO color accents)
THEMES: Dict[str, Dict[str, str]] = {
    "dark": {
        "plate": "#000000",
        "panel": "#0D0C0A",
        "track": "#1A1815",
        "dim_border": "#3B362E",
        "muted": "#A69B87",
        "secondary": "#D8CCB2",
        "primary": "#F5EFE0",
        "bright": "#FFFDF5",
        "grad_0": "#FFFDF5",
        "grad_1": "#EDE2C6",
        "grad_2": "#C4B392",
        "bar_dim": "#3B362E",
        "bar_mid": "#A69B87",
        "bar_hi": "#D8CCB2",
        "shimmer_peak": "#FFFDF5",
    },
    "light": {
        "plate": "#F5EFE0",
        "panel": "#EDE4CE",
        "track": "#DFD4BA",
        "dim_border": "#B5A78C",
        "muted": "#4D463B",
        "secondary": "#24211C",
        "primary": "#000000",
        "bright": "#000000",
        "grad_0": "#000000",
        "grad_1": "#2E2921",
        "grad_2": "#5E5443",
        "bar_dim": "#B5A78C",
        "bar_mid": "#5E5443",
        "bar_hi": "#2E2921",
        "shimmer_peak": "#000000",
    },
}

# 6x6 8-bit micro-icons rendered on a 2px grid (12x12 px total)
PIXEL_ICONS: Dict[str, List[str]] = {
    "repo": [
        ".####.",
        "#....#",
        "######",
        "#.##.#",
        "#....#",
        "######",
    ],
    "bolt": [
        "...##.",
        "..##..",
        ".#####",
        "#####.",
        "..##..",
        ".##...",
    ],
    "star": [
        "..##..",
        "..##..",
        "######",
        ".####.",
        ".#..#.",
        "#....#",
    ],
    "hourglass": [
        "######",
        ".#..#.",
        "..##..",
        "..##..",
        ".####.",
        "######",
    ],
}

GRAPHQL_ENDPOINT = "https://api.github.com/graphql"
GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    repositories(
      privacy: PUBLIC
      ownerAffiliations: OWNER
      first: 100
      orderBy: { field: UPDATED_AT, direction: DESC }
    ) {
      totalCount
      nodes {
        stargazerCount
      }
    }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
    }
  }
}
"""


@dataclass(frozen=True)
class StatCell:
    icon: str
    label: str
    value: str
    caption: str = ""
    is_shimmer: bool = False


def format_number(n: int) -> str:
    if n >= 10000:
        return f"{n / 1000:.1f}K"
    return f"{n:,}"


def fetch_github_stats(username: str, token: str) -> Tuple[int, int, int]:
    """Query GitHub GraphQL API for public repos, yearly commits, and stars."""
    payload = json.dumps(
        {"query": GRAPHQL_QUERY, "variables": {"login": username}}
    ).encode("utf-8")
    req = urllib.request.Request(
        GRAPHQL_ENDPOINT,
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "naman-mp-arcade-telemetry",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    if "errors" in data and data["errors"]:
        raise RuntimeError(f"GitHub GraphQL error: {data['errors']}")

    user = (data.get("data") or {}).get("user")
    if not user:
        raise RuntimeError(f"GitHub user '{username}' not found in GraphQL response")

    repos_obj = user.get("repositories") or {}
    public_repos = int(repos_obj.get("totalCount") or 0)
    nodes = repos_obj.get("nodes") or []
    total_stars = sum(int(node.get("stargazerCount") or 0) for node in nodes if node)

    contrib = user.get("contributionsCollection") or {}
    commits = int(contrib.get("totalCommitContributions") or 0) + int(
        contrib.get("restrictedContributionsCount") or 0
    )
    return public_repos, commits, total_stars


def build_static_cells(public_repos: int = 16) -> List[StatCell]:
    return [
        StatCell(
            icon="repo",
            label="PUBLIC REPOS",
            value=str(public_repos),
            caption="GITHUB / NAMAN-MP",
        ),
        StatCell(
            icon="bolt",
            label="ACTIVE SPRINT",
            value="BIZ AGENT",
            caption="BUILDING NOW",
        ),
        StatCell(
            icon="star",
            label="CLASS OF",
            value="2030 · BLR",
            caption="POLARIS · APPLIED AI",
        ),
        StatCell(
            icon="hourglass",
            label="TIME ESTIMATE",
            value="2H -> INF",
            is_shimmer=True,
        ),
    ]


def build_live_cells(
    username: str, public_repos: int, commits: int, stars: int
) -> List[StatCell]:
    return [
        StatCell(
            icon="repo",
            label="PUBLIC REPOS",
            value=format_number(public_repos),
            caption=f"GITHUB / {username.upper()}",
        ),
        StatCell(
            icon="bolt",
            label="COMMITS (YR)",
            value=format_number(commits),
            caption="SPRINT: BIZ AGENT",
        ),
        StatCell(
            icon="star",
            label="TOTAL STARS",
            value=format_number(stars),
            caption="CLASS OF 2030 · BLR",
        ),
        StatCell(
            icon="hourglass",
            label="TIME ESTIMATE",
            value="2H -> INF",
            is_shimmer=True,
        ),
    ]


def render_pixel_icon(icon_name: str, ox: int, oy: int, fill: str, px: int = 2) -> str:
    rows = PIXEL_ICONS[icon_name]
    rects: List[str] = []
    for r_idx, row in enumerate(rows):
        c_idx = 0
        while c_idx < len(row):
            if row[c_idx] == "#":
                start = c_idx
                while c_idx < len(row) and row[c_idx] == "#":
                    c_idx += 1
                w = (c_idx - start) * px
                rects.append(
                    f'<rect x="{ox + start * px}" y="{oy + r_idx * px}" '
                    f'width="{w}" height="{px}" fill="{fill}"/>'
                )
            else:
                c_idx += 1
    return "\n    ".join(rects)


def render_divider(x: int, dim_border: str, secondary: str) -> str:
    return "\n  ".join(
        [
            f'<rect x="{x}" y="20" width="2" height="2" fill="{secondary}"/>',
            f'<rect x="{x}" y="24" width="2" height="56" fill="{dim_border}"/>',
            f'<rect x="{x - 1}" y="51" width="4" height="2" fill="{secondary}"/>',
            f'<rect x="{x}" y="82" width="2" height="2" fill="{secondary}"/>',
        ]
    )


def render_svg(theme_name: str, cells: List[StatCell]) -> str:
    t = THEMES[theme_name]
    cell_x_starts = [34, 252, 469, 686]
    divider_xs = [232, 449, 666]

    # Build 14 discrete stepped pixel segments inside Cell 4 shimmer bar
    bar_x = 686
    bar_y = 72
    bar_w = 174
    bar_h = 10
    seg_x0 = bar_x + 4
    seg_y = bar_y + 2
    seg_w = 10
    seg_h = 6
    seg_stride = 12
    seg_count = 14
    seg_total_w = (seg_count - 1) * seg_stride + seg_w  # 166px

    clip_rects = "\n      ".join(
        f'<rect x="{seg_x0 + i * seg_stride}" y="{seg_y}" '
        f'width="{seg_w}" height="{seg_h}"/>'
        for i in range(seg_count)
    )

    cell_blocks: List[str] = []
    for idx, cell in enumerate(cells):
        cx = cell_x_starts[idx]
        icon_svg = render_pixel_icon(cell.icon, cx, 22, t["secondary"], px=2)
        val_fill = "url(#focal-grad)" if cell.is_shimmer else t["primary"]

        parts = [
            f'  <g id="cell-{idx + 1}">',
            f'    <g shape-rendering="crispEdges">',
            f"    {icon_svg}",
            f"    </g>",
            (
                f'    <text x="{cx + 18}" y="32" font-family="{MONO_FONT}" '
                f'font-size="10" font-weight="700" letter-spacing="1.2" '
                f'fill="{t["secondary"]}">{escape(cell.label)}</text>'
            ),
            (
                f'    <text x="{cx}" y="61" font-family="{MONO_FONT}" '
                f'font-size="22" font-weight="700" letter-spacing="0.4" '
                f'fill="{val_fill}">{escape(cell.value)}</text>'
            ),
        ]

        if cell.is_shimmer:
            # Stepped pixel well + clipped discrete pixel segments + quantized shimmer band
            parts.extend(
                [
                    '    <g shape-rendering="crispEdges">',
                    f'      <rect x="{bar_x + 2}" y="{bar_y}" width="{bar_w - 4}" height="2" fill="{t["dim_border"]}"/>',
                    f'      <rect x="{bar_x + 2}" y="{bar_y + bar_h - 2}" width="{bar_w - 4}" height="2" fill="{t["dim_border"]}"/>',
                    f'      <rect x="{bar_x}" y="{bar_y + 2}" width="2" height="{bar_h - 4}" fill="{t["dim_border"]}"/>',
                    f'      <rect x="{bar_x + bar_w - 2}" y="{bar_y + 2}" width="2" height="{bar_h - 4}" fill="{t["dim_border"]}"/>',
                    f'      <rect x="{bar_x + 2}" y="{bar_y + 2}" width="{bar_w - 4}" height="{bar_h - 4}" fill="{t["track"]}"/>',
                    '      <g clip-path="url(#shimmer-cells)">',
                    f'        <rect x="{seg_x0}" y="{seg_y}" width="{seg_total_w}" height="{seg_h}" fill="url(#bar-base-grad)"/>',
                    f'        <rect class="pixel-shimmer" x="{seg_x0 - 52}" y="{seg_y}" width="52" height="{seg_h}" fill="url(#shimmer-wave)"/>',
                    "      </g>",
                    "    </g>",
                ]
            )
        else:
            parts.append(
                f'    <text x="{cx}" y="80" font-family="{MONO_FONT}" '
                f'font-size="9.5" font-weight="600" letter-spacing="0.8" '
                f'fill="{t["muted"]}">{escape(cell.caption)}</text>'
            )

        parts.append("  </g>")
        cell_blocks.append("\n".join(parts))

    dividers_svg = "\n  ".join(
        render_divider(dx, t["dim_border"], t["secondary"]) for dx in divider_xs
    )

    title_summary = " | ".join(f"{c.label}: {c.value}" for c in cells)

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="104" viewBox="0 0 900 104" role="img" aria-label="Naman MP Arcade Telemetry — {escape(title_summary)}">
  <title>Naman MP — Arcade Telemetry ({escape(title_summary)})</title>
  <defs>
    <linearGradient id="focal-grad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t["grad_0"]}"/>
      <stop offset="55%" stop-color="{t["grad_1"]}"/>
      <stop offset="100%" stop-color="{t["grad_2"]}"/>
    </linearGradient>
    <linearGradient id="bar-base-grad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t["bar_dim"]}"/>
      <stop offset="55%" stop-color="{t["bar_mid"]}"/>
      <stop offset="100%" stop-color="{t["bar_hi"]}"/>
    </linearGradient>
    <linearGradient id="shimmer-wave" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t["shimmer_peak"]}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{t["shimmer_peak"]}" stop-opacity="0.92"/>
      <stop offset="100%" stop-color="{t["shimmer_peak"]}" stop-opacity="0"/>
    </linearGradient>
    <pattern id="pixel-grid" width="8" height="8" patternUnits="userSpaceOnUse">
      <rect x="0" y="0" width="2" height="2" fill="{t["track"]}"/>
    </pattern>
    <clipPath id="shimmer-cells">
      {clip_rects}
    </clipPath>
  </defs>
  <style>
    .pixel-shimmer {{
      animation: arcadeShimmer 3.2s steps(14, end) infinite;
    }}
    @keyframes arcadeShimmer {{
      0% {{ transform: translateX(0px); }}
      100% {{ transform: translateX(224px); }}
    }}
    @media (prefers-reduced-motion: reduce) {{
      * {{ animation: none !important; }}
      .pixel-shimmer {{ opacity: 0; }}
    }}
  </style>

  <!-- Opaque outer plate -->
  <rect x="0" y="0" width="900" height="104" fill="{t["plate"]}" shape-rendering="crispEdges"/>

  <!-- Stepped 4px RPG pixel frame & elevated inner panel -->
  <g shape-rendering="crispEdges">
    <!-- Elevated inner panel fill (stepped notch corners) -->
    <rect x="12" y="8" width="876" height="88" fill="{t["panel"]}"/>
    <rect x="8" y="12" width="884" height="80" fill="{t["panel"]}"/>

    <!-- Subtle 8-bit grid texture -->
    <rect x="16" y="16" width="868" height="72" fill="url(#pixel-grid)" opacity="0.65"/>

    <!-- Outer 4px stepped pixel border -->
    <rect x="12" y="4" width="876" height="4" fill="{t["primary"]}"/>
    <rect x="12" y="96" width="876" height="4" fill="{t["primary"]}"/>
    <rect x="4" y="12" width="4" height="80" fill="{t["primary"]}"/>
    <rect x="892" y="12" width="4" height="80" fill="{t["primary"]}"/>
    <rect x="8" y="8" width="4" height="4" fill="{t["primary"]}"/>
    <rect x="888" y="8" width="4" height="4" fill="{t["primary"]}"/>
    <rect x="8" y="92" width="4" height="4" fill="{t["primary"]}"/>
    <rect x="888" y="92" width="4" height="4" fill="{t["primary"]}"/>

    <!-- Inner 2px stepped hairline border -->
    <rect x="16" y="12" width="868" height="2" fill="{t["dim_border"]}"/>
    <rect x="16" y="90" width="868" height="2" fill="{t["dim_border"]}"/>
    <rect x="12" y="16" width="2" height="72" fill="{t["dim_border"]}"/>
    <rect x="886" y="16" width="2" height="72" fill="{t["dim_border"]}"/>
    <rect x="14" y="14" width="2" height="2" fill="{t["dim_border"]}"/>
    <rect x="884" y="14" width="2" height="2" fill="{t["dim_border"]}"/>
    <rect x="14" y="88" width="2" height="2" fill="{t["dim_border"]}"/>
    <rect x="884" y="88" width="2" height="2" fill="{t["dim_border"]}"/>

    <!-- Corner RPG rivets -->
    <rect x="18" y="18" width="4" height="4" fill="{t["dim_border"]}"/>
    <rect x="18" y="18" width="2" height="2" fill="{t["secondary"]}"/>
    <rect x="878" y="18" width="4" height="4" fill="{t["dim_border"]}"/>
    <rect x="880" y="18" width="2" height="2" fill="{t["secondary"]}"/>
    <rect x="18" y="82" width="4" height="4" fill="{t["dim_border"]}"/>
    <rect x="18" y="84" width="2" height="2" fill="{t["secondary"]}"/>
    <rect x="878" y="82" width="4" height="4" fill="{t["dim_border"]}"/>
    <rect x="880" y="84" width="2" height="2" fill="{t["secondary"]}"/>

    <!-- Subtle top focal gradient accent strip -->
    <rect x="380" y="12" width="140" height="2" fill="url(#focal-grad)"/>

    <!-- Stepped pixel cell dividers -->
    {dividers_svg}
  </g>

{chr(10).join(cell_blocks)}
</svg>
"""
    # Validate well-formed XML before returning
    ET.fromstring(svg)
    return svg


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build Naman MP's 8-bit arcade telemetry SVGs (dark + light)."
    )
    parser.add_argument(
        "--user",
        default=os.environ.get("GITHUB_REPOSITORY_OWNER", "Naman-MP"),
        help="GitHub username to query when GITHUB_TOKEN is set (default: Naman-MP).",
    )
    parser.add_argument(
        "--static",
        action="store_true",
        help="Skip GitHub GraphQL API and render curated static fallback values.",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=ASSETS_DIR,
        help="Output directory for arcade-stats-{dark,light}.svg.",
    )
    args = parser.parse_args()

    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if args.static or not token:
        mode = "static"
        cells = build_static_cells(public_repos=16)
    else:
        try:
            public_repos, commits, stars = fetch_github_stats(args.user, token)
            mode = "live"
            cells = build_live_cells(args.user, public_repos, commits, stars)
        except (urllib.error.URLError, RuntimeError, ValueError, OSError) as exc:
            print(
                f"ERROR: Live GitHub GraphQL query failed ({exc}); preserving existing SVGs.",
                file=sys.stderr,
            )
            return 1

    args.out_dir.mkdir(parents=True, exist_ok=True)
    for theme in ("dark", "light"):
        svg_content = render_svg(theme, cells)
        out_path = args.out_dir / f"arcade-stats-{theme}.svg"
        out_path.write_text(svg_content, encoding="utf-8")
        print(
            f"[{mode}] wrote {out_path} ({len(svg_content.encode('utf-8')):,} bytes, valid XML)"
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
