"""Color utilities and festive Christmas palettes."""

from __future__ import annotations

import colorsys
from collections.abc import Sequence

RGB = tuple[int, int, int]

# Core named colors
OFF: RGB = (0, 0, 0)
RED: RGB = (255, 0, 0)
CRIMSON: RGB = (220, 15, 25)
GREEN: RGB = (0, 220, 20)
EMERALD: RGB = (0, 180, 45)
BLUE: RGB = (0, 60, 255)
ICE_BLUE: RGB = (110, 200, 255)
CYAN: RGB = (0, 220, 255)
WHITE: RGB = (255, 255, 255)
WARM_WHITE: RGB = (255, 195, 110)
GOLD: RGB = (255, 175, 20)
AMBER: RGB = (255, 110, 10)
ORANGE: RGB = (255, 75, 0)
PURPLE: RGB = (150, 20, 255)
MAGENTA: RGB = (255, 20, 140)
PINK: RGB = (255, 70, 150)

PALETTES: dict[str, tuple[RGB, ...]] = {
    "classic": (RED, GREEN),
    "classic_white": (RED, GREEN, WARM_WHITE),
    "classic_gold": (RED, GREEN, GOLD),
    "vintage_c9": (
        (255, 20, 10),   # Ruby Red
        (255, 125, 10),  # Warm Amber/Orange
        (10, 200, 35),   # Emerald Green
        (20, 75, 255),   # Cobalt Blue
        (255, 195, 110), # Warm White
    ),
    "candy_cane": (RED, WHITE),
    "winter": (ICE_BLUE, WHITE, BLUE, CYAN),
    "warm_gold": (WARM_WHITE, GOLD, AMBER),
    "holiday_rgbw": (RED, GREEN, BLUE, WARM_WHITE),
    "grinch": ((130, 255, 10), EMERALD, RED),
    "aurora": ((0, 255, 130), (0, 200, 220), (80, 50, 255), (170, 20, 220)),
    "new_years": (GOLD, WHITE, ICE_BLUE, PURPLE),
    "rainbow": (RED, ORANGE, GOLD, GREEN, CYAN, BLUE, PURPLE),
}


def clamp_channel(value: float) -> int:
    """Clamp a single RGB channel value to [0, 255]."""
    return max(0, min(255, int(round(value))))


def clamp_rgb(color: Sequence[float]) -> RGB:
    """Clamp a 3-element sequence to a valid RGB tuple."""
    if len(color) != 3:
        raise ValueError(f"Expected 3 RGB channels, got {len(color)}")
    return (
        clamp_channel(color[0]),
        clamp_channel(color[1]),
        clamp_channel(color[2]),
    )


def scale_color(color: RGB, factor: float) -> RGB:
    """Scale an RGB color's brightness by a factor >= 0."""
    factor = max(0.0, factor)
    return (
        clamp_channel(color[0] * factor),
        clamp_channel(color[1] * factor),
        clamp_channel(color[2] * factor),
    )


def blend_color(c1: RGB, c2: RGB, t: float) -> RGB:
    """Linearly interpolate between c1 (t=0) and c2 (t=1)."""
    t = max(0.0, min(1.0, t))
    inv = 1.0 - t
    return (
        clamp_channel(c1[0] * inv + c2[0] * t),
        clamp_channel(c1[1] * inv + c2[1] * t),
        clamp_channel(c1[2] * inv + c2[2] * t),
    )


def hsv_to_rgb(h: float, s: float = 1.0, v: float = 1.0) -> RGB:
    """Convert HSV (all in [0, 1], hue wraps) to an RGB tuple."""
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, max(0.0, min(1.0, s)), max(0.0, min(1.0, v)))
    return (clamp_channel(r * 255), clamp_channel(g * 255), clamp_channel(b * 255))


def parse_color(color: str | Sequence[float]) -> RGB:
    """Parse an RGB triple or hex string ('#RRGGBB' / 'RRGGBB') into a valid RGB tuple."""
    if isinstance(color, str):
        hex_str = color.strip().lstrip("#")
        if len(hex_str) != 6:
            raise ValueError(f"Invalid hex color '{color}'. Expected '#RRGGBB'")
        return (
            int(hex_str[0:2], 16),
            int(hex_str[2:4], 16),
            int(hex_str[4:6], 16),
        )
    return clamp_rgb(color)


def register_palette(name: str, colors: Sequence[str | Sequence[int]]) -> None:
    """Register or override a named palette at runtime (e.g. from config.yaml)."""
    key = name.lower().strip()
    if not key:
        raise ValueError("Palette name must be non-empty")
    parsed = tuple(parse_color(c) for c in colors)
    if not parsed:
        raise ValueError(f"Palette '{name}' must contain at least one color")
    PALETTES[key] = parsed


def resolve_palette(palette: str | Sequence[str | Sequence[int]]) -> list[RGB]:
    """Resolve a palette name or custom sequence of RGB triples / hex strings."""
    if isinstance(palette, str):
        key = palette.lower().strip()
        if key not in PALETTES:
            available = ", ".join(sorted(PALETTES))
            raise ValueError(f"Unknown palette '{palette}'. Available: {available}")
        return list(PALETTES[key])

    colors = [parse_color(c) for c in palette]
    if not colors:
        raise ValueError("Palette must contain at least one color")
    return colors
