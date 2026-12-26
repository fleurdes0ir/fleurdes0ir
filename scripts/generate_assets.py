#!/usr/bin/env python3
"""Generate Apple Liquid Glass (Monochrome Frost) SVG assets for GitHub Profile."""

from __future__ import annotations

import argparse
import html
import json
import os
import subprocess
import textwrap
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config" / "profile.json"
ASSETS_DIR = ROOT / "assets"

FONT_SANS = (
    "-apple-system, BlinkMacSystemFont, 'SF Pro Display', 'SF Pro Text', "
    "'Inter', 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
)
FONT_MONO = "'SF Mono', 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace"

THEMES = {
    "dark": {
        "orb1": ("#f1f5f9", 0.14),
        "orb2": ("#cbd5e1", 0.10),
        "orb3": ("#94a3b8", 0.08),
        "glass_top": ("#ffffff", 0.13),
        "glass_mid": ("#ffffff", 0.03),
        "glass_bot": ("#e2e8f0", 0.08),
        "rim_tl": ("#ffffff", 0.58),
        "rim_mid": ("#ffffff", 0.10),
        "rim_br": ("#e2e8f0", 0.34),
        "outer_hairline": ("#000000", 0.35),
        "top_spec": ("#ffffff", 0.42),
        "sheen_color": "#ffffff",
        "sheen_op": 0.07,
        "shadow_color": "#000000",
        "shadow_op": 0.42,
        "shadow_dy": 8,
        "shadow_blur": 12,
        "pill_fill": ("#ffffff", 0.08),
        "pill_fill_bot": ("#ffffff", 0.04),
        "pill_stroke": ("#ffffff", 0.22),
        "tile_fill": ("#ffffff", 0.06),
        "tile_stroke": ("#ffffff", 0.15),
        "text_primary": "#f8fafc",
        "text_secondary": "#cbd5e1",
        "text_muted": "#94a3b8",
        "dot_live": "#f8fafc",
        "dot_ring": ("#ffffff", 0.26),
        "bar_track": ("#ffffff", 0.10),
        "lang_palette": ["#f8fafc", "#cbd5e1", "#94a3b8", "#64748b", "#475569", "#334155"],
        "icon_stroke": "#f1f5f9",
        "accent_dot": "#e2e8f0",
        "card_bg_base": "#161b22",
    },
    "light": {
        "orb1": ("#cbd5e1", 0.50),
        "orb2": ("#e2e8f0", 0.72),
        "orb3": ("#94a3b8", 0.28),
        "glass_top": ("#ffffff", 0.86),
        "glass_mid": ("#f8fafc", 0.58),
        "glass_bot": ("#ffffff", 0.78),
        "rim_tl": ("#ffffff", 0.98),
        "rim_mid": ("#cbd5e1", 0.55),
        "rim_br": ("#ffffff", 0.90),
        "outer_hairline": ("#0f172a", 0.10),
        "top_spec": ("#ffffff", 0.95),
        "sheen_color": "#ffffff",
        "sheen_op": 0.42,
        "shadow_color": "#0f172a",
        "shadow_op": 0.08,
        "shadow_dy": 6,
        "shadow_blur": 10,
        "pill_fill": ("#ffffff", 0.80),
        "pill_fill_bot": ("#f1f5f9", 0.58),
        "pill_stroke": ("#0f172a", 0.11),
        "tile_fill": ("#ffffff", 0.68),
        "tile_stroke": ("#0f172a", 0.09),
        "text_primary": "#0f172a",
        "text_secondary": "#334155",
        "text_muted": "#64748b",
        "dot_live": "#0f172a",
        "dot_ring": ("#0f172a", 0.14),
        "bar_track": ("#0f172a", 0.08),
        "lang_palette": ["#0f172a", "#334155", "#64748b", "#94a3b8", "#cbd5e1", "#e2e8f0"],
        "icon_stroke": "#0f172a",
        "accent_dot": "#334155",
        "card_bg_base": "#f1f5f9",
    },
}

DEFAULT_STATS = {
    "public_repos": 2,
    "followers": 3,
    "total_stars": 0,
    "languages": [
        ("Python", 301485),
        ("Java", 299666),
        ("TypeScript", 281093),
        ("CSS", 49898),
        ("HCL", 20458),
        ("Other", 6629),
    ],
    "live": False,
}


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def shared_defs(prefix: str, t: dict, w: int, h: int, rx: int, blur: int = 34) -> str:
    return f"""
  <defs>
    <filter id="{prefix}-shadow" x="-8%" y="-12%" width="116%" height="132%">
      <feDropShadow dx="0" dy="{t['shadow_dy']}" stdDeviation="{t['shadow_blur']}" flood-color="{t['shadow_color']}" flood-opacity="{t['shadow_op']}"/>
    </filter>
    <filter id="{prefix}-orb-blur" x="-60%" y="-60%" width="220%" height="220%">
      <feGaussianBlur stdDeviation="{blur}"/>
    </filter>
    <linearGradient id="{prefix}-glass" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t['glass_top'][0]}" stop-opacity="{t['glass_top'][1]}"/>
      <stop offset="48%" stop-color="{t['glass_mid'][0]}" stop-opacity="{t['glass_mid'][1]}"/>
      <stop offset="100%" stop-color="{t['glass_bot'][0]}" stop-opacity="{t['glass_bot'][1]}"/>
    </linearGradient>
    <linearGradient id="{prefix}-rim" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t['rim_tl'][0]}" stop-opacity="{t['rim_tl'][1]}"/>
      <stop offset="46%" stop-color="{t['rim_mid'][0]}" stop-opacity="{t['rim_mid'][1]}"/>
      <stop offset="100%" stop-color="{t['rim_br'][0]}" stop-opacity="{t['rim_br'][1]}"/>
    </linearGradient>
    <linearGradient id="{prefix}-top-spec" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['top_spec'][0]}" stop-opacity="0"/>
      <stop offset="22%" stop-color="{t['top_spec'][0]}" stop-opacity="{t['top_spec'][1]}"/>
      <stop offset="78%" stop-color="{t['top_spec'][0]}" stop-opacity="{t['top_spec'][1] * 0.72:.2f}"/>
      <stop offset="100%" stop-color="{t['top_spec'][0]}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="{prefix}-pill" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{t['pill_fill'][0]}" stop-opacity="{t['pill_fill'][1]}"/>
      <stop offset="100%" stop-color="{t['pill_fill_bot'][0]}" stop-opacity="{t['pill_fill_bot'][1]}"/>
    </linearGradient>
    <linearGradient id="{prefix}-sheen" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['sheen_color']}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{t['sheen_color']}" stop-opacity="{t['sheen_op']}"/>
      <stop offset="100%" stop-color="{t['sheen_color']}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="{prefix}-refract" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="{0.09 if t['text_primary'].startswith('#f') else 0.50}"/>
      <stop offset="35%" stop-color="#ffffff" stop-opacity="0"/>
    </linearGradient>
  </defs>{shared_styles()}"""


def shared_styles() -> str:
    return f"""
  <style>
    .sans {{ font-family: {FONT_SANS}; }}
    .mono {{ font-family: {FONT_MONO}; }}
    @keyframes floatA {{
      0%, 100% {{ transform: translate(0px, 0px); }}
      50% {{ transform: translate(18px, -10px); }}
    }}
    @keyframes floatB {{
      0%, 100% {{ transform: translate(0px, 0px); }}
      50% {{ transform: translate(-14px, 12px); }}
    }}
    @keyframes sheenMove {{
      0% {{ transform: translateX(-280px) skewX(-18deg); opacity: 0; }}
      12% {{ opacity: 1; }}
      42% {{ transform: translateX(1080px) skewX(-18deg); opacity: 0; }}
      100% {{ transform: translateX(1080px) skewX(-18deg); opacity: 0; }}
    }}
    @keyframes pulseDot {{
      0%, 100% {{ opacity: 0.9; transform: scale(1); }}
      50% {{ opacity: 0.45; transform: scale(0.88); }}
    }}
    @keyframes pixelGrooveA {{
      0%, 100% {{ transform: translateY(0px); }}
      50% {{ transform: translateY(-3px); }}
    }}
    @keyframes pixelGrooveB {{
      0%, 100% {{ transform: translateY(0px); }}
      50% {{ transform: translateY(-2.5px); }}
    }}
    @keyframes pixelFloatNote {{
      0%, 100% {{ transform: translate(0px, 0px); opacity: 0.72; }}
      50% {{ transform: translate(1.5px, -4px); opacity: 1; }}
    }}
    @keyframes pixelFloatPlus {{
      0%, 100% {{ transform: translateY(0px); opacity: 0.75; }}
      50% {{ transform: translateY(-4px); opacity: 1; }}
    }}
    .orb-a {{ animation: floatA 12s ease-in-out infinite; }}
    .orb-b {{ animation: floatB 15s ease-in-out infinite; }}
    .sheen {{ animation: sheenMove 9s ease-in-out infinite; }}
    .pulse {{ transform-box: fill-box; transform-origin: center; animation: pulseDot 2.8s ease-in-out infinite; }}
    .px-claude {{ animation: pixelGrooveA 1.6s steps(2, end) infinite; }}
    .px-tux {{ animation: pixelGrooveB 1.8s steps(2, end) 0.45s infinite; }}
    .px-note {{ animation: pixelFloatNote 2.4s ease-in-out infinite; }}
    .px-plus {{ animation: pixelFloatPlus 2.2s ease-in-out 0.3s infinite; }}
  </style>"""


def glass_card(
    prefix: str,
    clip_id: str,
    t: dict,
    x: float,
    y: float,
    w: float,
    h: float,
    rx: int = 26,
    orbs: list[tuple[float, float, float, int, str]] | None = None,
    with_sheen: bool = True,
) -> tuple[str, str]:
    """Return (clipPath def, SVG markup) for a single Liquid Glass card."""
    clip_def = f'<clipPath id="{clip_id}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}"/></clipPath>'
    if orbs is None:
        orbs = [
            (x + w * 0.14, y + h * 0.22, min(w, h) * 0.58, 1, "orb-a"),
            (x + w * 0.86, y + h * 0.78, min(w, h) * 0.62, 2, "orb-b"),
            (x + w * 0.52, y + h * 0.10, min(w, h) * 0.44, 3, "orb-a"),
        ]
    orb_nodes = []
    for cx, cy, r, idx, cls in orbs:
        color, op = t[f"orb{idx}"]
        orb_nodes.append(
            f'<circle class="{cls}" cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{color}" fill-opacity="{op}"/>'
        )
    sheen_node = ""
    if with_sheen:
        sheen_node = (
            f'<rect class="sheen" x="{x}" y="{y - 20}" width="180" height="{h + 40}" '
            f'fill="url(#{prefix}-sheen)"/>'
        )

    body = f"""
  <g filter="url(#{prefix}-shadow)">
    <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{t['card_bg_base']}" fill-opacity="{0.26 if t['text_primary'].startswith('#f') else 0.38}"/>
  </g>
  <g clip-path="url(#{clip_id})">
    <g filter="url(#{prefix}-orb-blur)">
      {''.join(orb_nodes)}
    </g>
    <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="url(#{prefix}-glass)"/>
    <rect x="{x}" y="{y}" width="{w}" height="{h * 0.52:.1f}" rx="{rx}" fill="url(#{prefix}-refract)"/>
    {sheen_node}
    <line x1="{x + rx * 0.7:.1f}" y1="{y + 1.2:.1f}" x2="{x + w - rx * 0.7:.1f}" y2="{y + 1.2:.1f}" stroke="url(#{prefix}-top-spec)" stroke-width="1.2"/>
  </g>
  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="none" stroke="{t['outer_hairline'][0]}" stroke-opacity="{t['outer_hairline'][1]}" stroke-width="1"/>
  <rect x="{x + 0.6:.1f}" y="{y + 0.6:.1f}" width="{w - 1.2:.1f}" height="{h - 1.2:.1f}" rx="{rx - 0.6:.1f}" fill="none" stroke="url(#{prefix}-rim)" stroke-width="1.25"/>"""
    return clip_def, body


def pill_width(label: str, min_w: int = 80, pad: int = 34, char_w: float = 7.4) -> int:
    return max(min_w, int(round(len(label) * char_w + pad)))


def render_hero(profile: dict, theme_name: str) -> str:
    t = THEMES[theme_name]
    w, h = 840, 228
    prefix = f"hero-{theme_name}"
    clip_def, card = glass_card(
        prefix,
        f"{prefix}-clip",
        t,
        12,
        8,
        816,
        212,
        rx=26,
        orbs=[
            (115, 56, 134, 1, "orb-a"),
            (725, 174, 148, 2, "orb-b"),
            (470, 22, 96, 3, "orb-a"),
        ],
    )

    handle = f"@{profile['username']}"
    handle_w = pill_width(handle, min_w=108, pad=30, char_w=7.6)
    status = profile["status"]
    status_w = pill_width(status, min_w=140, pad=38, char_w=6.7)
    status_x = 800 - status_w

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(profile['name'])} ({esc(handle)})">
  {shared_defs(prefix, t, w, h, 26, blur=36)}
  <defs>{clip_def}</defs>
  {card}

  <!-- Subtle refractive curve -->
  <path d="M 38 10 C 240 44, 600 44, 802 10" fill="none" stroke="{t['top_spec'][0]}" stroke-opacity="{t['top_spec'][1] * 0.28:.2f}" stroke-width="1"/>

  <!-- Handle pill -->
  <rect x="40" y="30" width="{handle_w}" height="28" rx="14" fill="url(#{prefix}-pill)" stroke="{t['pill_stroke'][0]}" stroke-opacity="{t['pill_stroke'][1]}" stroke-width="1"/>
  <text x="{40 + handle_w / 2:.1f}" y="48.5" text-anchor="middle" class="mono" font-size="12" font-weight="500" fill="{t['text_secondary']}">{esc(handle)}</text>

  <!-- Status pill -->
  <rect x="{status_x}" y="30" width="{status_w}" height="28" rx="14" fill="url(#{prefix}-pill)" stroke="{t['pill_stroke'][0]}" stroke-opacity="{t['pill_stroke'][1]}" stroke-width="1"/>
  <circle cx="{status_x + 17}" cy="44" r="5.5" fill="{t['dot_ring'][0]}" fill-opacity="{t['dot_ring'][1]}"/>
  <circle class="pulse" cx="{status_x + 17}" cy="44" r="3" fill="{t['dot_live']}"/>
  <text x="{status_x + 30}" y="48.5" class="sans" font-size="12" font-weight="500" fill="{t['text_primary']}">{esc(status)}</text>

  <!-- Main identity -->
  <text x="40" y="102" class="sans" font-size="40" font-weight="700" letter-spacing="-0.9" fill="{t['text_primary']}">{esc(profile['name'])}</text>
  <text x="40" y="128" class="sans" font-size="15.5" font-weight="600" letter-spacing="-0.1" fill="{t['text_secondary']}">{esc(profile.get('headline', ''))}</text>
  <text x="40" y="150" class="sans" font-size="14" font-weight="400" fill="{t['text_muted']}">{esc(profile['bio'])}</text>

  <!-- Subtle metadata bar -->
  <line x1="40" y1="168" x2="800" y2="168" stroke="{t['pill_stroke'][0]}" stroke-opacity="{t['pill_stroke'][1] * 0.65:.2f}" stroke-width="1"/>

  <!-- Location icon + label -->
  <g transform="translate(40, 181)" fill="none" stroke="{t['text_muted']}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round">
    <path d="M6.5 1C3.9 1 1.8 3.1 1.8 5.7c0 3.5 4.7 8.1 4.7 8.1s4.7-4.6 4.7-8.1C11.2 3.1 9.1 1 6.5 1z"/>
    <circle cx="6.5" cy="5.7" r="1.7"/>
  </g>
  <text x="60" y="193.5" class="sans" font-size="13.5" font-weight="500" fill="{t['text_muted']}">{esc(profile['location'])}</text>

  <circle cx="210" cy="189" r="1.8" fill="{t['text_muted']}" fill-opacity="0.6"/>

  <!-- Campus icon + label -->
  <g transform="translate(224, 181)" fill="none" stroke="{t['text_muted']}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round">
    <path d="M1 5.5L7 2.5l6 3-6 3-6-3z"/>
    <path d="M3.5 7v3.2c0 .8 1.6 1.8 3.5 1.8s3.5-1 3.5-1.8V7"/>
  </g>
  <text x="246" y="193.5" class="sans" font-size="13.5" font-weight="500" fill="{t['text_muted']}">{esc(profile['campus'])}</text>

  <!-- Right subtle studio mark -->
  <text x="800" y="193" text-anchor="end" class="mono" font-size="11" letter-spacing="1.4" fill="{t['text_muted']}" fill-opacity="0.72">MONOCHROME FROST</text>
</svg>
"""


def render_bento_about(profile: dict, theme_name: str) -> str:
    t = THEMES[theme_name]
    w, h = 840, 184
    prefix = f"bento-{theme_name}"
    clip_l, card_l = glass_card(
        prefix,
        f"{prefix}-clip-l",
        t,
        12,
        8,
        400,
        168,
        rx=24,
        orbs=[
            (84, 46, 94, 1, "orb-a"),
            (350, 148, 90, 2, "orb-b"),
        ],
    )
    clip_r, card_r = glass_card(
        prefix,
        f"{prefix}-clip-r",
        t,
        428,
        8,
        400,
        168,
        rx=24,
        orbs=[
            (510, 150, 94, 2, "orb-b"),
            (760, 42, 96, 1, "orb-a"),
        ],
    )

    about_nodes = []
    for idx, line in enumerate(profile.get("about_lines", [])[:3]):
        y = 68 + idx * 20
        about_nodes.append(
            f'<text x="40" y="{y}" class="sans" font-size="14" font-weight="400" fill="{t["text_secondary"]}">{esc(line)}</text>'
        )

    badge_nodes = []
    bx = 40
    for item in profile.get("about_badges", [])[:3]:
        bw = pill_width(item, min_w=64, pad=18, char_w=6.2)
        if bx + bw > 384:
            break
        badge_nodes.append(
            f'<rect x="{bx}" y="130" width="{bw}" height="24" rx="12" fill="url(#{prefix}-pill)" stroke="{t["pill_stroke"][0]}" stroke-opacity="{t["pill_stroke"][1]}" stroke-width="1"/>'
            f'<text x="{bx + bw / 2:.1f}" y="146" text-anchor="middle" class="sans" font-size="11" font-weight="550" fill="{t["text_primary"]}">{esc(item)}</text>'
        )
        bx += bw + 8

    cb = profile["currently_building"]
    pill_nodes = []
    px = 456
    for item in cb.get("stack", [])[:4]:
        pw = pill_width(item, min_w=64, pad=20, char_w=6.4)
        if px + pw > 800:
            break
        pill_nodes.append(
            f'<rect x="{px}" y="130" width="{pw}" height="24" rx="12" fill="url(#{prefix}-pill)" stroke="{t["pill_stroke"][0]}" stroke-opacity="{t["pill_stroke"][1]}" stroke-width="1"/>'
            f'<text x="{px + pw / 2:.1f}" y="146" text-anchor="middle" class="sans" font-size="11" font-weight="500" fill="{t["text_secondary"]}">{esc(item)}</text>'
        )
        px += pw + 8

    subline = cb.get("subline", "")
    subline_node = (
        f'<text x="456" y="112" class="sans" font-size="12" font-weight="400" fill="{t["text_muted"]}">{esc(subline)}</text>'
        if subline
        else ""
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="About and Currently Building">
  {shared_defs(prefix, t, w, h, 24, blur=30)}
  <defs>{clip_l}{clip_r}</defs>
  {card_l}
  {card_r}

  <!-- Left panel: About -->
  <text x="40" y="38" class="mono" font-size="11" font-weight="600" letter-spacing="1.6" fill="{t['text_muted']}">ABOUT</text>
  {''.join(about_nodes)}
  {''.join(badge_nodes)}

  <!-- Right panel: Currently Building -->
  <text x="456" y="38" class="mono" font-size="11" font-weight="600" letter-spacing="1.6" fill="{t['text_muted']}">CURRENTLY BUILDING</text>
  <circle cx="794" cy="34" r="5" fill="{t['dot_ring'][0]}" fill-opacity="{t['dot_ring'][1]}"/>
  <circle class="pulse" cx="794" cy="34" r="2.6" fill="{t['dot_live']}"/>
  <text x="456" y="72" class="sans" font-size="24" font-weight="700" letter-spacing="-0.4" fill="{t['text_primary']}">{esc(cb['name'])}</text>
  <text x="456" y="94" class="sans" font-size="13.5" font-weight="400" fill="{t['text_secondary']}">{esc(cb['tagline'])}</text>
  {subline_node}
  {''.join(pill_nodes)}
</svg>
"""


def render_tech_stack(profile: dict, theme_name: str) -> str:
    t = THEMES[theme_name]
    w, h = 840, 168
    prefix = f"stack-{theme_name}"
    clip_def, card = glass_card(
        prefix,
        f"{prefix}-clip",
        t,
        12,
        8,
        816,
        152,
        rx=26,
        orbs=[
            (180, 126, 110, 2, "orb-b"),
            (660, 38, 115, 1, "orb-a"),
        ],
    )

    items = profile.get("tech_stack", [])
    cols = 5
    gap = 12
    pill_w = 142
    pill_h = 36
    row_w = cols * pill_w + (cols - 1) * gap
    start_x = (w - row_w) / 2

    pills = []
    for idx, label in enumerate(items[:10]):
        row = idx // cols
        col = idx % cols
        px = start_x + col * (pill_w + gap)
        py = 60 + row * (pill_h + 12)
        dot_x = px + 18
        dot_y = py + pill_h / 2
        pills.append(
            f'<rect x="{px:.1f}" y="{py:.1f}" width="{pill_w}" height="{pill_h}" rx="18" '
            f'fill="url(#{prefix}-pill)" stroke="{t["pill_stroke"][0]}" stroke-opacity="{t["pill_stroke"][1]}" stroke-width="1"/>'
            f'<line x1="{px + 18:.1f}" y1="{py + 1:.1f}" x2="{px + pill_w - 18:.1f}" y2="{py + 1:.1f}" '
            f'stroke="url(#{prefix}-top-spec)" stroke-width="0.9"/>'
            f'<circle cx="{dot_x:.1f}" cy="{dot_y:.1f}" r="3.2" fill="{t["accent_dot"]}" fill-opacity="{0.82 - (idx % 3) * 0.18:.2f}"/>'
            f'<text x="{px + 29:.1f}" y="{py + 22.5:.1f}" class="sans" font-size="13.5" font-weight="550" fill="{t["text_primary"]}">{esc(label)}</text>'
        )

    subtitle = profile.get("tech_stack_subtitle", "Cloud · Networking · Backend")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Tech Stack">
  {shared_defs(prefix, t, w, h, 26, blur=32)}
  <defs>{clip_def}</defs>
  {card}

  <text x="40" y="41" class="mono" font-size="10.5" font-weight="600" letter-spacing="1.6" fill="{t['text_muted']}">TECH STACK</text>
  <text x="800" y="41" text-anchor="end" class="sans" font-size="11.5" font-weight="500" fill="{t['text_muted']}">{esc(subtitle)}</text>
  {''.join(pills)}
</svg>
"""


def render_project_card(project: dict, theme_name: str, idx: int) -> str:
    t = THEMES[theme_name]
    w, h = 420, 192
    card_x = 12 if idx % 2 == 0 else 8
    card_y = 8
    card_w = 400
    card_h = 176
    inner_l = card_x + 28
    inner_r = card_x + card_w - 28
    prefix = f"proj-{project['id']}-{theme_name}"
    orb_a_x = card_x + (70 if idx % 2 == 0 else 324)
    orb_b_x = card_x + (334 if idx % 2 == 0 else 80)
    clip_def, card = glass_card(
        prefix,
        f"{prefix}-clip",
        t,
        card_x,
        card_y,
        card_w,
        card_h,
        rx=24,
        orbs=[
            (orb_a_x, 48, 96, 1, "orb-a"),
            (orb_b_x, 148, 92, 2, "orb-b"),
        ],
    )

    lines = textwrap.wrap(project["description"], width=44)[:3]
    desc_nodes = [
        f'<text x="{inner_l}" y="{98 + i * 18}" class="sans" font-size="13.5" font-weight="400" fill="{t["text_secondary"]}">{esc(line)}</text>'
        for i, line in enumerate(lines)
    ]

    lang_label = project["language"]
    lang_w = pill_width(lang_label, min_w=64, pad=28, char_w=7.0)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(project['name'])}">
  {shared_defs(prefix, t, w, h, 24, blur=30)}
  <defs>{clip_def}</defs>
  {card}

  <text x="{inner_l}" y="38" class="mono" font-size="10.5" font-weight="600" letter-spacing="1.5" fill="{t['text_muted']}">FEATURED PROJECT</text>
  <!-- Minimal repo icon -->
  <g transform="translate({inner_r - 14}, 26)" fill="none" stroke="{t['text_muted']}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round">
    <path d="M2 1.5h7.5l3 3V13a1.2 1.2 0 0 1-1.2 1.2H2A1.2 1.2 0 0 1 .8 13V2.7A1.2 1.2 0 0 1 2 1.5z"/>
    <path d="M9.5 1.5v3h3"/>
  </g>

  <text x="{inner_l}" y="71" class="sans" font-size="24" font-weight="700" letter-spacing="-0.4" fill="{t['text_primary']}">{esc(project['name'])}</text>
  {''.join(desc_nodes)}

  <!-- Language pill -->
  <rect x="{inner_l}" y="144" width="{lang_w}" height="24" rx="12" fill="url(#{prefix}-pill)" stroke="{t['pill_stroke'][0]}" stroke-opacity="{t['pill_stroke'][1]}" stroke-width="1"/>
  <circle cx="{inner_l + 13}" cy="156" r="2.8" fill="{t['accent_dot']}"/>
  <text x="{inner_l + 23}" y="160.5" class="sans" font-size="11.5" font-weight="500" fill="{t['text_secondary']}">{esc(lang_label)}</text>

  <text x="{inner_r}" y="160.5" text-anchor="end" class="sans" font-size="12.5" font-weight="550" fill="{t['text_primary']}">View Repo ↗</text>
</svg>
"""


def fetch_json(url: str) -> dict | list:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "fleurdes0ir-profile-generator",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=12) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_github_stats(username: str, offline: bool = False) -> dict:
    if offline:
        return dict(DEFAULT_STATS)
    try:
        user = fetch_json(f"https://api.github.com/users/{username}")
        repos = fetch_json(f"https://api.github.com/users/{username}/repos?per_page=100&type=owner")
        public_repos = int(user.get("public_repos", 0))
        followers = int(user.get("followers", 0))
        total_stars = 0
        lang_bytes: dict[str, int] = {}

        if isinstance(repos, list):
            for repo in repos:
                if repo.get("fork"):
                    continue
                total_stars += int(repo.get("stargazers_count", 0))
                lang_url = repo.get("languages_url")
                if not lang_url:
                    continue
                try:
                    langs = fetch_json(lang_url)
                    if isinstance(langs, dict):
                        for lang, count in langs.items():
                            lang_bytes[lang] = lang_bytes.get(lang, 0) + int(count)
                except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
                    continue

        sorted_langs = sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)
        if len(sorted_langs) > 5:
            top = sorted_langs[:5]
            other_total = sum(v for _, v in sorted_langs[5:])
            if other_total > 0:
                top.append(("Other", other_total))
            sorted_langs = top

        if not sorted_langs:
            sorted_langs = list(DEFAULT_STATS["languages"])

        return {
            "public_repos": public_repos,
            "followers": followers,
            "total_stars": total_stars,
            "languages": sorted_langs,
            "live": True,
        }
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError, ValueError) as exc:
        print(f"WARN: GitHub API unavailable ({exc}); using fallback stats.")
        return dict(DEFAULT_STATS)


def render_stats(profile: dict, stats: dict, theme_name: str) -> str:
    t = THEMES[theme_name]
    w, h = 840, 190
    prefix = f"stats-{theme_name}"
    clip_def, card = glass_card(
        prefix,
        f"{prefix}-clip",
        t,
        12,
        8,
        816,
        174,
        rx=26,
        orbs=[
            (130, 146, 120, 2, "orb-b"),
            (720, 44, 120, 1, "orb-a"),
        ],
    )

    languages = stats.get("languages") or DEFAULT_STATS["languages"]
    top_lang = languages[0][0] if languages else "N/A"
    metrics = [
        ("PUBLIC REPOS", str(stats["public_repos"])),
        ("FOLLOWERS", str(stats["followers"])),
        ("TOTAL STARS", str(stats["total_stars"])),
        ("TOP LANGUAGE", top_lang),
    ]

    tile_nodes = []
    tile_w = 181
    gap = 12
    start_x = 40
    for i, (label, val) in enumerate(metrics):
        tx = start_x + i * (tile_w + gap)
        val_size = 26 if len(val) <= 6 else 20
        val_y = 102 if len(val) <= 6 else 99
        tile_nodes.append(
            f'<rect x="{tx}" y="54" width="{tile_w}" height="62" rx="16" '
            f'fill="{t["tile_fill"][0]}" fill-opacity="{t["tile_fill"][1]}" '
            f'stroke="{t["tile_stroke"][0]}" stroke-opacity="{t["tile_stroke"][1]}" stroke-width="1"/>'
            f'<line x1="{tx + 16}" y1="55" x2="{tx + tile_w - 16}" y2="55" stroke="url(#{prefix}-top-spec)" stroke-width="0.9"/>'
            f'<text x="{tx + 16}" y="74" class="mono" font-size="10" font-weight="600" letter-spacing="1.2" fill="{t["text_muted"]}">{esc(label)}</text>'
            f'<text x="{tx + 16}" y="{val_y}" class="sans" font-size="{val_size}" font-weight="700" letter-spacing="-0.4" fill="{t["text_primary"]}">{esc(val)}</text>'
        )

    total_bytes = sum(v for _, v in languages) or 1
    bar_x, bar_y, bar_w, bar_h = 40, 132, 760, 10
    palette = t["lang_palette"]
    seg_nodes = []
    cur_x = float(bar_x)
    for i, (_, count) in enumerate(languages):
        seg_w = (count / total_bytes) * bar_w
        if i == len(languages) - 1:
            seg_w = (bar_x + bar_w) - cur_x
        color = palette[i % len(palette)]
        seg_nodes.append(
            f'<rect x="{cur_x:.2f}" y="{bar_y}" width="{max(seg_w, 0):.2f}" height="{bar_h}" fill="{color}"/>'
        )
        cur_x += seg_w

    legend_nodes = []
    lx = 40.0
    for i, (name, count) in enumerate(languages):
        pct = (count / total_bytes) * 100
        pct_str = f"{pct:.1f}%"
        color = palette[i % len(palette)]
        label_text = f"{name} {pct_str}"
        legend_nodes.append(
            f'<circle cx="{lx + 4:.1f}" cy="160" r="3.5" fill="{color}" stroke="{t["pill_stroke"][0]}" stroke-opacity="{0.25 if theme_name == "light" else 0.15}" stroke-width="0.6"/>'
            f'<text x="{lx + 13:.1f}" y="164" class="sans" font-size="12" font-weight="500" fill="{t["text_secondary"]}">{esc(label_text)}</text>'
        )
        lx += len(label_text) * 7.0 + 32

    source_tag = f"@{profile['username']} · Live stats" if stats.get("live") else f"@{profile['username']} · Cached stats"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="GitHub Overview Stats">
  {shared_defs(prefix, t, w, h, 26, blur=32)}
  <defs>
    {clip_def}
    <clipPath id="{prefix}-bar-clip"><rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="5"/></clipPath>
  </defs>
  {card}

  <text x="40" y="40" class="mono" font-size="11" font-weight="600" letter-spacing="1.6" fill="{t['text_muted']}">GITHUB OVERVIEW</text>
  <text x="800" y="40" text-anchor="end" class="sans" font-size="12" font-weight="500" fill="{t['text_muted']}">{esc(source_tag)}</text>

  {''.join(tile_nodes)}

  <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="5" fill="{t['bar_track'][0]}" fill-opacity="{t['bar_track'][1]}"/>
  <g clip-path="url(#{prefix}-bar-clip)">
    {''.join(seg_nodes)}
  </g>
  <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="5" fill="none" stroke="{t['pill_stroke'][0]}" stroke-opacity="{t['pill_stroke'][1] * 0.7:.2f}" stroke-width="0.7"/>

  {''.join(legend_nodes)}
</svg>
"""


def dock_icon(icon_id: str, stroke: str, x: float = 18, y: float = 16) -> str:
    if icon_id == "github":
        return (
            f'<g transform="translate({x:.1f}, {y:.1f})" fill="none" stroke="{stroke}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">'
            '<path d="M9 1.5a7.5 7.5 0 0 0-2.37 14.62c.38.07.51-.16.51-.36v-1.26c-2.09.45-2.53-1-2.53-1-.34-.87-.84-1.1-.84-1.1-.68-.47.05-.46.05-.46.76.05 1.15.78 1.15.78.67 1.15 1.76.82 2.19.63.07-.49.26-.82.48-1.01-1.67-.19-3.42-.83-3.42-3.71 0-.82.29-1.49.77-2.02-.08-.19-.33-.96.07-1.99 0 0 .63-.2 2.06.77a7.17 7.17 0 0 1 3.76 0c1.43-.97 2.06-.77 2.06-.77.4 1.03.15 1.8.07 1.99.48.53.77 1.2.77 2.02 0 2.89-1.76 3.52-3.43 3.7.27.23.51.69.51 1.4v2.07c0 .2.13.43.52.36A7.5 7.5 0 0 0 9 1.5z"/>'
            "</g>"
        )
    if icon_id == "instagram":
        return (
            f'<g transform="translate({x:.1f}, {y:.1f})" fill="none" stroke="{stroke}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">'
            '<rect x="2" y="2" width="14" height="14" rx="4"/>'
            '<circle cx="9" cy="9" r="3.2"/>'
            f'<circle cx="13" cy="5" r="0.8" fill="{stroke}" stroke="none"/>'
            "</g>"
        )
    if icon_id == "linkedin":
        return (
            f'<g transform="translate({x:.1f}, {y:.1f})" fill="none" stroke="{stroke}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">'
            '<rect x="2" y="2" width="14" height="14" rx="3"/>'
            '<line x1="6" y1="7.5" x2="6" y2="12.5"/>'
            f'<circle cx="6" cy="5.2" r="0.8" fill="{stroke}" stroke="none"/>'
            '<path d="M9.5 12.5V9.3c0-1.2.8-1.9 1.8-1.9s1.7.7 1.7 1.9v3.2"/>'
            "</g>"
        )
    # email / mail
    return (
        f'<g transform="translate({x:.1f}, {y:.1f})" fill="none" stroke="{stroke}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">'
        '<rect x="1.8" y="3.2" width="14.4" height="11.6" rx="2.4"/>'
        '<path d="M2.4 4.8L9 9.8l6.6-5"/>'
        "</g>"
    )


def render_dock_item(item: dict, theme_name: str) -> str:
    t = THEMES[theme_name]
    w, h = 152, 50
    prefix = f"dock-{item['id']}-{theme_name}"
    clip_def, card = glass_card(
        prefix,
        f"{prefix}-clip",
        t,
        4,
        4,
        144,
        42,
        rx=21,
        orbs=[
            (32, 16, 42, 1, "orb-a"),
            (120, 36, 38, 2, "orb-b"),
        ],
        with_sheen=False,
    )
    label = item["label"]
    label_w = len(label) * 7.6
    group_w = 18 + 8 + label_w
    icon_x = (w - group_w) / 2
    text_x = icon_x + 26
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}">
  {shared_defs(prefix, t, w, h, 21, blur=18)}
  <defs>{clip_def}</defs>
  {card}
  {dock_icon(item['id'], t['icon_stroke'], x=icon_x, y=16)}
  <text x="{text_x:.1f}" y="29.5" class="sans" font-size="13.5" font-weight="550" fill="{t['text_primary']}">{esc(label)}</text>
</svg>
"""


def write_svg(filename: str, content: str) -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    path = ASSETS_DIR / filename
    path.write_text(content, encoding="utf-8")


def resolve_github_token() -> str | None:
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        return token
    try:
        proc = subprocess.run(
            ["gh", "auth", "token"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        tok = proc.stdout.strip()
        if proc.returncode == 0 and tok:
            return tok
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def fallback_contribution_calendar() -> dict:
    levels = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
    weeks = []
    for w_idx in range(53):
        days = []
        for d_idx in range(7):
            seed = (w_idx * 7 + d_idx * 13) % 19
            if seed < 9:
                lvl = levels[0]
            elif seed < 13:
                lvl = levels[1]
            elif seed < 16:
                lvl = levels[2]
            elif seed < 18:
                lvl = levels[3]
            else:
                lvl = levels[4]
            days.append({"date": "", "contributionCount": 0, "contributionLevel": lvl})
        weeks.append({"contributionDays": days})
    return {"totalContributions": 0, "weeks": weeks, "live": False}


def fetch_contribution_calendar(username: str, offline: bool = False) -> dict:
    if offline:
        return fallback_contribution_calendar()
    token = resolve_github_token()
    if not token:
        print("WARN: No GITHUB_TOKEN or gh auth token found; using fallback contribution calendar.")
        return fallback_contribution_calendar()
    query = (
        "query($login:String!){user(login:$login){contributionsCollection{"
        "contributionCalendar{totalContributions weeks{contributionDays{"
        "date contributionCount contributionLevel}}}}}}"
    )
    payload = json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        method="POST",
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "fleurdes0ir-profile-generator",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        return {
            "totalContributions": int(cal["totalContributions"]),
            "weeks": cal["weeks"],
            "live": True,
        }
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        print(f"WARN: GraphQL contribution calendar unavailable ({exc}); using fallback.")
        return fallback_contribution_calendar()


def pixel_rects(
    cells: list[tuple[int, int]],
    px: float,
    color: str,
    ox: float = 0.0,
    oy: float = 0.0,
    opacity: float = 1.0,
) -> str:
    op_attr = f' fill-opacity="{opacity}"' if opacity < 1.0 else ""
    rects = "".join(
        f'<rect x="{ox + col * px:.2f}" y="{oy + row * px:.2f}" width="{px}" height="{px}" fill="{color}"{op_attr}/>'
        for col, row in cells
    )
    return f'<g shape-rendering="crispEdges">{rects}</g>'


def render_contrib_graph(profile: dict, calendar: dict, theme_name: str) -> str:
    t = THEMES[theme_name]
    is_dark = theme_name == "dark"
    w, h = 840, 226
    prefix = f"contrib-{theme_name}"
    clip_def, card = glass_card(
        prefix,
        f"{prefix}-clip",
        t,
        12,
        36,
        816,
        182,
        rx=26,
        orbs=[
            (180, 80, 115, 1, "orb-a"),
            (680, 180, 120, 2, "orb-b"),
            (460, 140, 95, 3, "orb-a"),
        ],
    )

    if is_dark:
        level_colors = {
            "NONE": ("#ffffff", 0.06),
            "FIRST_QUARTILE": ("#475569", 0.82),
            "SECOND_QUARTILE": ("#94a3b8", 0.88),
            "THIRD_QUARTILE": ("#cbd5e1", 0.94),
            "FOURTH_QUARTILE": ("#f8fafc", 1.00),
        }
        claude_color = "#de7d5f"
        note_color = "#94a3b8"
        tux_body_color = "#475569"
        tux_shade_color = "#334155"
    else:
        level_colors = {
            "NONE": ("#0f172a", 0.06),
            "FIRST_QUARTILE": ("#cbd5e1", 0.95),
            "SECOND_QUARTILE": ("#94a3b8", 0.95),
            "THIRD_QUARTILE": ("#475569", 0.95),
            "FOURTH_QUARTILE": ("#0f172a", 0.95),
        }
        claude_color = "#d67052"
        note_color = "#64748b"
        tux_body_color = "#1e293b"
        tux_shade_color = "#0f172a"

    grid_x, grid_y = 40.0, 84.0
    cell, gap, rx = 11.2, 3.2, 3.2
    weeks = list(calendar.get("weeks", []))[-53:]
    if len(weeks) < 53:
        pad_weeks = [{"contributionDays": []} for _ in range(53 - len(weeks))]
        weeks = pad_weeks + weeks

    dot_nodes = []
    for wi, week in enumerate(weeks):
        days = week.get("contributionDays", [])
        x = grid_x + wi * (cell + gap)
        for di in range(7):
            y = grid_y + di * (cell + gap)
            level = "NONE"
            if di < len(days):
                level = days[di].get("contributionLevel", "NONE")
            fill, op = level_colors.get(level, level_colors["NONE"])
            dot_nodes.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="{rx}" '
                f'fill="{fill}" fill-opacity="{op}"/>'
            )

    total = int(calendar.get("totalContributions", 0))
    subtitle = (
        f"{total:,} contributions in the last year"
        if calendar.get("live")
        else "Cached contribution grid"
    )

    legend_levels = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
    legend_sq = []
    sq_start_x = 711.0
    for i, lv in enumerate(legend_levels):
        fill, op = level_colors[lv]
        sx = sq_start_x + i * 12.0
        legend_sq.append(
            f'<rect x="{sx:.1f}" y="192" width="9" height="9" rx="2.5" fill="{fill}" fill-opacity="{op}"/>'
        )

    # 8-bit Pixel Claude (Claw'd) perched on the top card border (y=36)
    px = 2.5
    claude_cells = (
        # Raised corner pixel arms/ears
        [(0, 0), (1, 0), (0, 1), (1, 2), (12, 0), (13, 0), (13, 1), (12, 2)]
        # Blocky main body (col 2..11, row 1..6)
        + [(c, r) for r in range(1, 7) for c in range(2, 12)]
        # 4 dangling pixel legs resting across y=36 border
        + [(2, 7), (4, 7), (9, 7), (11, 7), (2, 8), (4, 8), (9, 8), (11, 8)]
    )
    claude_eyes = [(4, 3), (3, 4), (5, 4), (9, 3), (8, 4), (10, 4)]
    note_cells = [(2, 0), (3, 0), (4, 1), (2, 1), (2, 2), (2, 3), (0, 3), (1, 3), (0, 4), (1, 4)]

    # 8-bit Pixel Tux (Linux Penguin) perched right beside Claude on y=36
    tux_body_cells = (
        [(c, 0) for c in range(2, 8)]
        + [(c, r) for r in range(1, 7) for c in range(1, 9)]
        + [(0, 4), (0, 5), (9, 4), (9, 5)]
    )
    tux_shade_cells = [(0, 5), (9, 5), (1, 6), (8, 6)]
    tux_white_cells = (
        [(2, 2), (3, 2), (2, 3), (3, 3), (6, 2), (7, 2), (6, 3), (7, 3)]
        + [(c, r) for r in range(4, 7) for c in range(3, 7)]
        + [(2, 5), (7, 5)]
    )
    tux_pupils = [(3, 2), (6, 2)]
    tux_amber = [
        (4, 3), (5, 3), (4, 4), (5, 4),  # beak
        (1, 7), (2, 7), (3, 7), (2, 8), (3, 8),  # left foot
        (6, 7), (7, 7), (8, 7), (6, 8), (7, 8),  # right foot
    ]
    plus_cells = [(1, 0), (0, 1), (1, 1), (2, 1), (1, 2)]

    claude_svg = (
        f'<g class="px-note">{pixel_rects(note_cells, px, note_color, ox=672, oy=1)}</g>'
        f'<g class="px-claude">'
        f'{pixel_rects(claude_cells, px, claude_color, ox=662, oy=16)}'
        f'{pixel_rects(claude_eyes, px, "#18181b", ox=662, oy=16)}'
        f'</g>'
    )
    tux_svg = (
        f'<g class="px-plus">{pixel_rects(plus_cells, px, "#f3c65f", ox=739, oy=2)}</g>'
        f'<g class="px-tux">'
        f'{pixel_rects(tux_body_cells, px, tux_body_color, ox=730, oy=15)}'
        f'{pixel_rects(tux_shade_cells, px, tux_shade_color, ox=730, oy=15)}'
        f'{pixel_rects(tux_white_cells, px, "#f8fafc", ox=730, oy=15)}'
        f'{pixel_rects(tux_pupils, px, "#0f172a", ox=730, oy=15)}'
        f'{pixel_rects(tux_amber, px, "#f3ba63", ox=730, oy=15)}'
        f'</g>'
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Contribution Graph with pixel Claude and Tux pets">
  {shared_defs(prefix, t, w, h, 26, blur=32)}
  <defs>{clip_def}</defs>
  {card}

  <text x="40" y="68" class="mono" font-size="11" font-weight="600" letter-spacing="1.6" fill="{t['text_muted']}">CONTRIBUTION GRAPH</text>
  <text x="800" y="68" text-anchor="end" class="sans" font-size="12.5" font-weight="500" fill="{t['text_muted']}">{esc(subtitle)}</text>

  <!-- 53x7 Monochrome Frost contribution dots -->
  <g>
    {''.join(dot_nodes)}
  </g>

  <!-- Footer -->
  <text x="40" y="200" class="sans" font-size="12" font-weight="500" fill="{t['text_muted']}">Claude &amp; Tux vibing on your commits</text>
  <text x="703" y="200" text-anchor="end" class="sans" font-size="10.5" font-weight="500" fill="{t['text_muted']}">Less</text>
  {''.join(legend_sq)}
  <text x="774" y="200" class="sans" font-size="10.5" font-weight="500" fill="{t['text_muted']}">More</text>

  <!-- 8-bit Pixel Pets perched directly on top of the card border (y=36) -->
  {claude_svg}
  {tux_svg}
</svg>
"""


def cert_icon(kind: str, stroke: str, x: float, y: float) -> str:
    if kind == "gcp":
        return (
            f'<g transform="translate({x + 8:.1f}, {y + 10:.1f})" fill="none" stroke="{stroke}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">'
            '<path d="M5.2 12.2h8.4a3.4 3.4 0 0 0 .5-6.7A4.8 4.8 0 0 0 4.9 4.7a3.8 3.8 0 0 0 .3 7.5z"/>'
            '<circle cx="9" cy="8.6" r="1.4"/>'
            "</g>"
        )
    if kind == "aws":
        return (
            f'<g transform="translate({x + 8:.1f}, {y + 9:.1f})" fill="none" stroke="{stroke}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">'
            '<path d="M9 1.6l6.2 3.4v6.8L9 15.2l-6.2-3.4V5L9 1.6z"/>'
            '<path d="M2.8 5L9 8.4 15.2 5M9 8.4v6.8"/>'
            "</g>"
        )
    # shield / verified check for networking certs
    return (
        f'<g transform="translate({x + 9:.1f}, {y + 9:.1f})" fill="none" stroke="{stroke}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M8 1.2l5.8 2.4v4.6c0 3.7-2.5 6.4-5.8 7.6C4.7 14.6 2.2 11.9 2.2 8.2V3.6L8 1.2z"/>'
        '<path d="M5.4 8.3l1.8 1.8 3.6-3.7"/>'
        "</g>"
    )


def render_cloud_badge(badge: dict, theme_name: str, idx: int) -> str:
    t = THEMES[theme_name]
    w, h = 420, 118
    card_x = 12 if idx % 2 == 0 else 8
    card_y = 8
    card_w = 400
    card_h = 102
    inner_l = card_x + 28
    inner_r = card_x + card_w - 28
    prefix = f"badge-{badge['id']}-{theme_name}"
    orb_a_x = card_x + (74 if idx % 2 == 0 else 324)
    orb_b_x = card_x + (332 if idx % 2 == 0 else 78)
    clip_def, card = glass_card(
        prefix,
        f"{prefix}-clip",
        t,
        card_x,
        card_y,
        card_w,
        card_h,
        rx=22,
        orbs=[
            (orb_a_x, 38, 72, 1, "orb-a"),
            (orb_b_x, 96, 68, 2, "orb-b"),
        ],
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(badge['title'])}">
  {shared_defs(prefix, t, w, h, 22, blur=26)}
  <defs>{clip_def}</defs>
  {card}

  <text x="{inner_l}" y="34" class="mono" font-size="9.5" font-weight="600" letter-spacing="1.4" fill="{t['text_muted']}">VERIFIED BADGE · {esc(badge['issuer'])}</text>
  <text x="{inner_r}" y="34" text-anchor="end" class="sans" font-size="12" font-weight="550" fill="{t['text_primary']}">Verify ↗</text>

  <rect x="{inner_l}" y="48" width="34" height="34" rx="10" fill="url(#{prefix}-pill)" stroke="{t['pill_stroke'][0]}" stroke-opacity="{t['pill_stroke'][1]}" stroke-width="1"/>
  {cert_icon(badge['id'], t['icon_stroke'], inner_l, 48)}

  <text x="{inner_l + 46}" y="64" class="sans" font-size="17.5" font-weight="700" letter-spacing="-0.3" fill="{t['text_primary']}">{esc(badge['title'])}</text>
  <text x="{inner_l + 46}" y="82.5" class="sans" font-size="12" font-weight="400" fill="{t['text_secondary']}">{esc(badge['subtitle'])}</text>
</svg>
"""


def render_network_certs(certs: list[dict], theme_name: str) -> str:
    t = THEMES[theme_name]
    w, h = 840, 118
    prefix = f"certs-net-{theme_name}"
    clip_l, card_l = glass_card(
        prefix,
        f"{prefix}-clip-l",
        t,
        12,
        8,
        400,
        102,
        rx=22,
        orbs=[
            (86, 40, 72, 1, "orb-a"),
            (346, 94, 68, 2, "orb-b"),
        ],
    )
    clip_r, card_r = glass_card(
        prefix,
        f"{prefix}-clip-r",
        t,
        428,
        8,
        400,
        102,
        rx=22,
        orbs=[
            (504, 94, 72, 2, "orb-b"),
            (758, 38, 72, 1, "orb-a"),
        ],
    )

    panels = []
    for idx, cert in enumerate(certs[:2]):
        base_x = 40 if idx == 0 else 456
        panels.append(
            f'<text x="{base_x}" y="34" class="mono" font-size="9.5" font-weight="600" letter-spacing="1.4" fill="{t["text_muted"]}">CERTIFICATION · {esc(cert["issuer"])}</text>'
            f'<rect x="{base_x}" y="48" width="34" height="34" rx="10" fill="url(#{prefix}-pill)" stroke="{t["pill_stroke"][0]}" stroke-opacity="{t["pill_stroke"][1]}" stroke-width="1"/>'
            f'{cert_icon("shield", t["icon_stroke"], base_x, 48)}'
            f'<text x="{base_x + 46}" y="64" class="sans" font-size="17.5" font-weight="700" letter-spacing="-0.3" fill="{t["text_primary"]}">{esc(cert["title"])}</text>'
            f'<text x="{base_x + 46}" y="82.5" class="sans" font-size="12" font-weight="400" fill="{t["text_secondary"]}">{esc(cert["subtitle"])}</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Networking Certifications">
  {shared_defs(prefix, t, w, h, 22, blur=26)}
  <defs>{clip_l}{clip_r}</defs>
  {card_l}
  {card_r}
  {''.join(panels)}
</svg>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Monochrome Frost Liquid Glass SVG assets.")
    parser.add_argument("--stats-only", action="store_true", help="Only regenerate stats-*.svg and contrib-*.svg")
    parser.add_argument("--offline", action="store_true", help="Use fallback stats without API requests")
    args = parser.parse_args()

    profile = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    stats = fetch_github_stats(profile["username"], offline=args.offline)
    calendar = fetch_contribution_calendar(profile["username"], offline=args.offline)

    skip_contrib = (
        calendar.get("totalContributions", 0) == 0
        and (ASSETS_DIR / "contrib-dark.svg").is_file()
        and (ASSETS_DIR / "contrib-light.svg").is_file()
    )
    if skip_contrib:
        print(
            "SKIP: contribution calendar returned 0; preserving existing contrib-*.svg "
            "(configure PROFILE_TOKEN secret for private profiles)."
        )

    generated = 0
    for theme_name in ("dark", "light"):
        write_svg(f"stats-{theme_name}.svg", render_stats(profile, stats, theme_name))
        generated += 1
        if not skip_contrib:
            write_svg(f"contrib-{theme_name}.svg", render_contrib_graph(profile, calendar, theme_name))
            generated += 1
        if args.stats_only:
            continue
        write_svg(f"hero-{theme_name}.svg", render_hero(profile, theme_name))
        write_svg(f"bento-about-{theme_name}.svg", render_bento_about(profile, theme_name))
        write_svg(f"tech-stack-{theme_name}.svg", render_tech_stack(profile, theme_name))
        generated += 3
        for idx, project in enumerate(profile.get("featured_projects", [])):
            write_svg(f"project-{project['id']}-{theme_name}.svg", render_project_card(project, theme_name, idx))
            generated += 1
        certs = profile.get("certifications", {})
        for idx, badge in enumerate(certs.get("cloud_badges", [])):
            write_svg(f"badge-{badge['id']}-{theme_name}.svg", render_cloud_badge(badge, theme_name, idx))
            generated += 1
        if certs.get("network_certs"):
            write_svg(f"certs-net-{theme_name}.svg", render_network_certs(certs["network_certs"], theme_name))
            generated += 1
        for item in profile.get("social_dock", []):
            write_svg(f"dock-{item['id']}-{theme_name}.svg", render_dock_item(item, theme_name))
            generated += 1

    print(
        f"Generated {generated} SVG asset(s) in {ASSETS_DIR} "
        f"(live_stats={stats['live']}, live_contrib={calendar['live']}, "
        f"contributions={calendar['totalContributions']})."
    )


if __name__ == "__main__":
    main()
