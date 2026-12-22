#!/usr/bin/env python3
"""Render a compact black/red GitHub achievement progress panel from gh-achievements JSON."""

import html
import json
import sys
from pathlib import Path

data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
rows = [a for a in data.get("achievements", []) if a.get("kind") == "earnable"]

WIDTH = 920
COLS = 2
CELL_W = 438
CELL_H = 104
GAP_X = 18
GAP_Y = 12
TOP = 66
HEIGHT = TOP + ((len(rows) + COLS - 1) // COLS) * (CELL_H + GAP_Y) + 22

def esc(value):
    return html.escape(str(value), quote=True)

def trophy(x, y):
    # A small, generic gold cup icon (not a specific GitHub achievement badge).
    return f"""
      <g transform="translate({x},{y})">
        <path d="M12 5h24v7c0 11-5 18-12 18S12 23 12 12V5Z" fill="#F6C453" stroke="#FFE6A6" stroke-width="1.5"/>
        <path d="M12 9H5v5c0 8 5 12 12 12M36 9h7v5c0 8-5 12-12 12" fill="none" stroke="#D99B25" stroke-width="4" stroke-linecap="round"/>
        <path d="M24 30v8m-9 5h18m-15-5h12" stroke="#D99B25" stroke-width="4" stroke-linecap="round"/>
        <path d="m24 10 2.2 4.5 5 .7-3.6 3.5.9 5-4.5-2.4-4.5 2.4.9-5-3.6-3.5 5-.7Z" fill="#FFF2C9"/>
      </g>"""

parts = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}">',
    '<rect width="100%" height="100%" rx="18" fill="#090909" stroke="#3A1111"/>',
    '<text x="28" y="34" fill="#FF4545" font-family="Arial, sans-serif" font-size="21" font-weight="700" letter-spacing="2">ACHIEVEMENT PROGRESS</text>',
    '<text x="28" y="52" fill="#AFAFAF" font-family="Arial, sans-serif" font-size="11">LIVE COUNTS · GITHUB PROFILE ACHIEVEMENTS</text>',
]

if data.get("achievementsHidden"):
    parts.append('<text x="28" y="100" fill="#E6E6E6" font-family="Arial, sans-serif" font-size="16">Achievements are hidden on this GitHub profile.</text>')
else:
    for i, row in enumerate(rows):
        col = i % COLS
        line = i // COLS
        x = 22 + col * (CELL_W + GAP_X)
        y = TOP + line * (CELL_H + GAP_Y)
        parts.append(f'<rect x="{x}" y="{y}" width="{CELL_W}" height="{CELL_H}" rx="12" fill="#111111" stroke="#292020"/>')
        parts.append(trophy(x + 13, y + 13))

        name = esc(row.get("name", row.get("slug", "Achievement")))
        parts.append(f'<text x="{x + 68}" y="{y + 29}" fill="#F2F2F2" font-family="Arial, sans-serif" font-size="15" font-weight="700">{name}</text>')

        standing = row.get("standing")
        status = row.get("status", "unknown")
        tier = (standing or {}).get("tier", row.get("officialTier", 0))
        tier_label = f"TIER x{tier}" if tier else ("NOT YET EARNED" if status == "not-earned" else "STATUS UNKNOWN")
        parts.append(f'<text x="{x + 68}" y="{y + 47}" fill="#D9B65B" font-family="Arial, sans-serif" font-size="10" font-weight="700">{esc(tier_label)}</text>')

        bar_x, bar_y, bar_w, bar_h = x + 68, y + 61, CELL_W - 88, 9
        parts.append(f'<rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="4.5" fill="#302B2B"/>')

        if standing:
            count = int(standing.get("count", 0))
            target = int(standing.get("target", 0))
            floor = int(standing.get("floor", 0))
            is_max = bool(standing.get("isMax", False))
            if is_max:
                pct = 1.0
                label = f"{count:,} · MAX TIER"
            elif target > 0:
                pct = max(0.0, min(1.0, (count - floor) / max(1, target - floor)))
                label = f"{count:,} / {target:,} TO NEXT TIER"
            else:
                pct = 0.0
                label = "COUNT UNAVAILABLE"
            parts.append(f'<rect x="{bar_x}" y="{bar_y}" width="{bar_w * pct:.1f}" height="{bar_h}" rx="4.5" fill="#E33A3A"/>')
        elif not row.get("tiers"):
            earned = status == "earned"
            pct = 1.0 if earned else 0.0
            label = "ACHIEVEMENT EARNED" if earned else ("0 / 1" if status == "not-earned" else "STATUS UNKNOWN")
            parts.append(f'<rect x="{bar_x}" y="{bar_y}" width="{bar_w * pct:.1f}" height="{bar_h}" rx="4.5" fill="#E33A3A"/>')
        else:
            label = "PROGRESS COUNT NOT PUBLICLY AVAILABLE"

        parts.append(f'<text x="{bar_x}" y="{y + 88}" fill="#B8B8B8" font-family="Arial, sans-serif" font-size="9">{esc(label)}</text>')

parts.append(f'<text x="{WIDTH - 26}" y="{HEIGHT - 10}" text-anchor="end" fill="#777777" font-family="Arial, sans-serif" font-size="9">Generated automatically · {esc(data.get("catalogVerified", ""))}</text>')
parts.append("</svg>")

Path("assets/achievement-progress.svg").write_text("\n".join(parts), encoding="utf-8")
