"""Built-in Christmas light animations and animation registry."""

from __future__ import annotations

import math
import random
from abc import ABC, abstractmethod
from collections.abc import Sequence
from typing import Any

from xmaslights.palettes import (
    ICE_BLUE,
    OFF,
    RED,
    RGB,
    WARM_WHITE,
    WHITE,
    blend_color,
    hsv_to_rgb,
    parse_color,
    resolve_palette,
    scale_color,
)


class Animation(ABC):
    """Base class for all LED animations."""

    name: str = ""
    description: str = ""

    def __init__(self, num_pixels: int) -> None:
        if num_pixels <= 0:
            raise ValueError(f"num_pixels must be positive, got {num_pixels}")
        self.num_pixels = num_pixels

    def reset(self) -> None:  # noqa: B027
        """Reset internal animation state before a new run."""

    @abstractmethod
    def render(self, elapsed_s: float) -> list[RGB]:
        """Render a frame of `num_pixels` RGB values at `elapsed_s` seconds."""


ANIMATION_REGISTRY: dict[str, type[Animation]] = {}


def register_animation(cls: type[Animation]) -> type[Animation]:
    """Decorator to register an Animation subclass by its `name`."""
    if not cls.name:
        raise ValueError(f"Animation class {cls.__name__} must define a non-empty `name`")
    ANIMATION_REGISTRY[cls.name] = cls
    return cls


def list_animations() -> list[tuple[str, str]]:
    """Return sorted (name, description) pairs for all registered animations."""
    return [(name, cls.description) for name, cls in sorted(ANIMATION_REGISTRY.items())]


def create_animation(name: str, num_pixels: int, **params: Any) -> Animation:
    """Instantiate a registered animation by name."""
    if name not in ANIMATION_REGISTRY:
        available = ", ".join(sorted(ANIMATION_REGISTRY))
        raise ValueError(f"Unknown animation '{name}'. Available: {available}")
    return ANIMATION_REGISTRY[name](num_pixels=num_pixels, **params)


@register_animation
class AlternatingAnimation(Animation):
    """Classic dmlond-style alternating color blocks that rotate along the string."""

    name = "alternating"
    description = "Classic alternating color blocks that step and rotate along the strip"

    def __init__(
        self,
        num_pixels: int,
        palette: str | Sequence[Sequence[int]] = "classic",
        group_size: int = 3,
        step_interval_s: float = 0.5,
        reverse: bool = False,
    ) -> None:
        super().__init__(num_pixels)
        self.colors = resolve_palette(palette)
        self.group_size = max(1, int(group_size))
        self.step_interval_s = max(0.05, float(step_interval_s))
        self.reverse = bool(reverse)

    def render(self, elapsed_s: float) -> list[RGB]:
        step = int(elapsed_s / self.step_interval_s)
        direction = -1 if self.reverse else 1
        n_colors = len(self.colors)
        return [
            self.colors[((i // self.group_size) + direction * step) % n_colors]
            for i in range(self.num_pixels)
        ]


@register_animation
class AlternatingFadeAnimation(Animation):
    """Alternating color blocks that smoothly crossfade between rotated states."""

    name = "alternating_fade"
    description = "Alternating color blocks with smooth crossfades between color shifts"

    def __init__(
        self,
        num_pixels: int,
        palette: str | Sequence[Sequence[int]] = "vintage_c9",
        group_size: int = 2,
        cycle_s: float = 2.0,
    ) -> None:
        super().__init__(num_pixels)
        self.colors = resolve_palette(palette)
        self.group_size = max(1, int(group_size))
        self.cycle_s = max(0.2, float(cycle_s))

    def render(self, elapsed_s: float) -> list[RGB]:
        pos = elapsed_s / self.cycle_s
        step = int(pos)
        frac = pos - step
        # Smoothstep easing for a gentler crossfade
        t = frac * frac * (3.0 - 2.0 * frac)
        n_colors = len(self.colors)
        frame: list[RGB] = []
        for i in range(self.num_pixels):
            group = i // self.group_size
            c1 = self.colors[(group + step) % n_colors]
            c2 = self.colors[(group + step + 1) % n_colors]
            frame.append(blend_color(c1, c2, t))
        return frame


@register_animation
class VintageC9Animation(Animation):
    """Warm vintage C9 multicolor bulbs with subtle organic shimmer."""

    name = "vintage_c9"
    description = "Nostalgic multicolor C9 Christmas bulbs with gentle warm shimmer"

    def __init__(
        self,
        num_pixels: int,
        palette: str | Sequence[Sequence[int]] = "vintage_c9",
        twinkle_rate: float = 0.08,
        seed: int | None = None,
    ) -> None:
        super().__init__(num_pixels)
        self.colors = resolve_palette(palette)
        self.twinkle_rate = max(0.0, min(1.0, float(twinkle_rate)))
        self._rng = random.Random(seed)
        self._phases: list[float] = []
        self._freqs: list[float] = []
        self._shimmer_mask: list[bool] = []
        self.reset()

    def reset(self) -> None:
        self._phases = [self._rng.uniform(0.0, math.tau) for _ in range(self.num_pixels)]
        self._freqs = [self._rng.uniform(1.2, 3.5) for _ in range(self.num_pixels)]
        self._shimmer_mask = [
            self._rng.random() < max(0.15, self.twinkle_rate * 2.5) for _ in range(self.num_pixels)
        ]

    def render(self, elapsed_s: float) -> list[RGB]:
        n_colors = len(self.colors)
        frame: list[RGB] = []
        for i in range(self.num_pixels):
            base = self.colors[i % n_colors]
            if self._shimmer_mask[i]:
                wave = 0.5 + 0.5 * math.sin(elapsed_s * self._freqs[i] + self._phases[i])
                factor = 0.55 + 0.45 * wave
                frame.append(scale_color(base, factor))
            else:
                frame.append(scale_color(base, 0.85))
        return frame


@register_animation
class CandyCaneAnimation(Animation):
    """Scrolling red-and-white candy cane stripes."""

    name = "candy_cane"
    description = "Scrolling red-and-white barber-pole candy cane stripes"

    def __init__(
        self,
        num_pixels: int,
        stripe_width: int = 6,
        speed: float = 6.0,
        primary: str | Sequence[int] = RED,
        secondary: str | Sequence[int] = WHITE,
    ) -> None:
        super().__init__(num_pixels)
        self.stripe_width = max(1, int(stripe_width))
        self.speed = float(speed)
        self.primary: RGB = parse_color(primary)
        self.secondary: RGB = parse_color(secondary)

    def render(self, elapsed_s: float) -> list[RGB]:
        offset = elapsed_s * self.speed
        period = self.stripe_width * 2
        frame: list[RGB] = []
        for i in range(self.num_pixels):
            pos = (i + offset) % period
            # Soft 1-pixel anti-aliased edge between red and white stripes
            if pos < self.stripe_width - 1:
                frame.append(self.primary)
            elif pos < self.stripe_width:
                frame.append(
                    blend_color(self.primary, self.secondary, pos - (self.stripe_width - 1))
                )
            elif pos < period - 1:
                frame.append(self.secondary)
            else:
                frame.append(blend_color(self.secondary, self.primary, pos - (period - 1)))
        return frame


@register_animation
class TwinkleAnimation(Animation):
    """Festive random twinkling lights over a soft warm background."""

    name = "twinkle"
    description = "Random twinkling lights fading in and out over a soft dim backdrop"

    def __init__(
        self,
        num_pixels: int,
        palette: str | Sequence[Sequence[int]] = "warm_gold",
        density: float = 0.15,
        background_dim: float = 0.12,
        seed: int | None = None,
    ) -> None:
        super().__init__(num_pixels)
        self.colors = resolve_palette(palette)
        self.density = max(0.02, min(1.0, float(density)))
        self.background_dim = max(0.0, min(0.5, float(background_dim)))
        self._rng = random.Random(seed)
        self._phases: list[float] = []
        self._speeds: list[float] = []
        self._color_idx: list[int] = []
        self.reset()

    def reset(self) -> None:
        self._phases = [self._rng.uniform(0.0, math.tau) for _ in range(self.num_pixels)]
        self._speeds = [self._rng.uniform(0.8, 2.8) for _ in range(self.num_pixels)]
        self._color_idx = [self._rng.randrange(len(self.colors)) for _ in range(self.num_pixels)]

    def render(self, elapsed_s: float) -> list[RGB]:
        threshold = 1.0 - self.density
        frame: list[RGB] = []
        for i in range(self.num_pixels):
            base = self.colors[self._color_idx[i]]
            val = 0.5 + 0.5 * math.sin(elapsed_s * self._speeds[i] + self._phases[i])
            if val > threshold:
                sparkle = (val - threshold) / max(1e-6, 1.0 - threshold)
                bright = self.background_dim + (1.0 - self.background_dim) * (sparkle**1.5)
                frame.append(scale_color(base, bright))
            else:
                frame.append(scale_color(base, self.background_dim))
        return frame


@register_animation
class SnowfallAnimation(Animation):
    """Drifting icy-white snowflakes with soft fading trails."""

    name = "snowfall"
    description = "Sparkling white and ice-blue snowflakes drifting along the string"

    def __init__(
        self,
        num_pixels: int,
        flake_count: int = 28,
        speed: float = 18.0,
        tail_length: int = 6,
        seed: int | None = None,
    ) -> None:
        super().__init__(num_pixels)
        self.flake_count = max(1, int(flake_count))
        self.speed = max(1.0, float(speed))
        self.tail_length = max(1, int(tail_length))
        self._rng = random.Random(seed)
        self._starts: list[float] = []
        self._speeds: list[float] = []
        self._colors: list[RGB] = []
        self.reset()

    def reset(self) -> None:
        self._starts = [self._rng.uniform(0.0, self.num_pixels) for _ in range(self.flake_count)]
        self._speeds = [self.speed * self._rng.uniform(0.6, 1.4) for _ in range(self.flake_count)]
        self._colors = [
            blend_color(WHITE, ICE_BLUE, self._rng.uniform(0.0, 0.7))
            for _ in range(self.flake_count)
        ]

    def render(self, elapsed_s: float) -> list[RGB]:
        # Deep winter midnight-blue ambient glow
        frame: list[RGB] = [(4, 10, 26) for _ in range(self.num_pixels)]
        for start, spd, color in zip(self._starts, self._speeds, self._colors, strict=True):
            head = (start + elapsed_s * spd) % self.num_pixels
            head_idx = int(head)
            for offset in range(self.tail_length):
                idx = (head_idx - offset) % self.num_pixels
                decay = (1.0 - offset / self.tail_length) ** 2
                c = scale_color(color, decay)
                r0, g0, b0 = frame[idx]
                frame[idx] = (min(255, r0 + c[0]), min(255, g0 + c[1]), min(255, b0 + c[2]))
        return frame


@register_animation
class TheaterChaseAnimation(Animation):
    """Classic theater marquee chasing bulbs."""

    name = "theater_chase"
    description = "Classic theater marquee chasing bulbs cycling through holiday colors"

    def __init__(
        self,
        num_pixels: int,
        palette: str | Sequence[Sequence[int]] = "classic",
        spacing: int = 4,
        step_interval_s: float = 0.12,
        color_cycle_steps: int = 24,
    ) -> None:
        super().__init__(num_pixels)
        self.colors = resolve_palette(palette)
        self.spacing = max(2, int(spacing))
        self.step_interval_s = max(0.03, float(step_interval_s))
        self.color_cycle_steps = max(1, int(color_cycle_steps))

    def render(self, elapsed_s: float) -> list[RGB]:
        step = int(elapsed_s / self.step_interval_s)
        phase = step % self.spacing
        color = self.colors[(step // self.color_cycle_steps) % len(self.colors)]
        dim = scale_color(color, 0.08)
        return [color if (i % self.spacing == phase) else dim for i in range(self.num_pixels)]


@register_animation
class BreathingAnimation(Animation):
    """Smooth sinusoidal breathing across holiday colors."""

    name = "breathing"
    description = "Smooth sinusoidal breathing fade cycling through holiday colors"

    def __init__(
        self,
        num_pixels: int,
        palette: str | Sequence[Sequence[int]] = "classic",
        period_s: float = 4.0,
        min_brightness: float = 0.05,
    ) -> None:
        super().__init__(num_pixels)
        self.colors = resolve_palette(palette)
        self.period_s = max(0.5, float(period_s))
        self.min_brightness = max(0.0, min(0.5, float(min_brightness)))

    def render(self, elapsed_s: float) -> list[RGB]:
        cycle = elapsed_s / self.period_s
        color_idx = int(cycle) % len(self.colors)
        phase = (cycle % 1.0) * math.tau
        # Starts at trough (0), peaks at 0.5, returns to trough at 1.0
        wave = 0.5 - 0.5 * math.cos(phase)
        level = self.min_brightness + (1.0 - self.min_brightness) * (wave**1.4)
        color = scale_color(self.colors[color_idx], level)
        return [color] * self.num_pixels


@register_animation
class ColorWipeAnimation(Animation):
    """Progressive color wipe across the entire string."""

    name = "color_wipe"
    description = "Progressive paint-on wipe across all pixels cycling through a palette"

    def __init__(
        self,
        num_pixels: int,
        palette: str | Sequence[Sequence[int]] = "winter",
        pixels_per_second: float = 90.0,
    ) -> None:
        super().__init__(num_pixels)
        self.colors = resolve_palette(palette)
        self.pixels_per_second = max(5.0, float(pixels_per_second))

    def render(self, elapsed_s: float) -> list[RGB]:
        total_pos = elapsed_s * self.pixels_per_second
        sweep = int(total_pos // self.num_pixels)
        head = int(total_pos % self.num_pixels)
        n_colors = len(self.colors)
        prev_color = self.colors[(sweep - 1) % n_colors] if sweep > 0 else OFF
        curr_color = self.colors[sweep % n_colors]
        return [curr_color if i <= head else prev_color for i in range(self.num_pixels)]


@register_animation
class RainbowWaveAnimation(Animation):
    """Smooth flowing rainbow wave across the string."""

    name = "rainbow_wave"
    description = "Smooth flowing HSV rainbow wave spanning the LED strings"

    def __init__(
        self,
        num_pixels: int,
        cycles: float = 3.0,
        speed: float = 0.2,
        saturation: float = 1.0,
    ) -> None:
        super().__init__(num_pixels)
        self.cycles = float(cycles)
        self.speed = float(speed)
        self.saturation = max(0.0, min(1.0, float(saturation)))

    def render(self, elapsed_s: float) -> list[RGB]:
        shift = elapsed_s * self.speed
        denom = max(1, self.num_pixels)
        return [
            hsv_to_rgb((i / denom) * self.cycles - shift, self.saturation, 1.0)
            for i in range(self.num_pixels)
        ]


@register_animation
class AuroraAnimation(Animation):
    """Undulating northern lights in emerald, teal, blue, and violet."""

    name = "aurora"
    description = "Slow undulating northern lights in emerald, teal, blue, and violet"

    def __init__(
        self,
        num_pixels: int,
        speed: float = 0.35,
        palette: str | Sequence[Sequence[int]] = "aurora",
    ) -> None:
        super().__init__(num_pixels)
        self.speed = float(speed)
        self.colors = resolve_palette(palette)

    def render(self, elapsed_s: float) -> list[RGB]:
        t = elapsed_s * self.speed
        n_colors = len(self.colors)
        frame: list[RGB] = []
        for i in range(self.num_pixels):
            x = i / max(1, self.num_pixels)
            w1 = 0.5 + 0.5 * math.sin(x * math.tau * 2.0 + t * 1.3)
            w2 = 0.5 + 0.5 * math.sin(x * math.tau * 3.5 - t * 0.9 + 1.2)
            mix = (w1 * 0.65 + w2 * 0.35) * (n_colors - 1)
            idx = int(mix)
            frac = mix - idx
            c1 = self.colors[idx % n_colors]
            c2 = self.colors[min(idx + 1, n_colors - 1)]
            shimmer = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(x * 19.0 + t * 2.2))
            frame.append(scale_color(blend_color(c1, c2, frac), shimmer))
        return frame


@register_animation
class FireplaceAnimation(Animation):
    """Cozy warm hearth flicker in amber, orange, crimson, and gold."""

    name = "fireplace"
    description = "Warm cozy fireplace flicker with glowing embers and flames"

    def __init__(
        self,
        num_pixels: int,
        intensity: float = 0.85,
        seed: int | None = None,
    ) -> None:
        super().__init__(num_pixels)
        self.intensity = max(0.2, min(1.0, float(intensity)))
        self._rng = random.Random(seed)
        self._offsets: list[float] = []
        self._freqs: list[float] = []
        self.reset()

    def reset(self) -> None:
        self._offsets = [self._rng.uniform(0.0, math.tau) for _ in range(self.num_pixels)]
        self._freqs = [self._rng.uniform(3.0, 9.0) for _ in range(self.num_pixels)]

    def render(self, elapsed_s: float) -> list[RGB]:
        frame: list[RGB] = []
        for i in range(self.num_pixels):
            flicker = (
                0.55
                + 0.25 * math.sin(elapsed_s * self._freqs[i] + self._offsets[i])
                + 0.20 * math.sin(elapsed_s * (self._freqs[i] * 1.7) - self._offsets[i] * 0.5)
            )
            heat = max(0.0, min(1.0, flicker * self.intensity))
            if heat < 0.45:
                c = blend_color((90, 12, 0), (220, 45, 0), heat / 0.45)
            elif heat < 0.8:
                c = blend_color((220, 45, 0), (255, 130, 10), (heat - 0.45) / 0.35)
            else:
                c = blend_color((255, 130, 10), WARM_WHITE, (heat - 0.8) / 0.2)
            frame.append(c)
        return frame


@register_animation
class IcicleCometAnimation(Animation):
    """Icy blue-white comets with fading tails zipping along the string."""

    name = "icicle_comet"
    description = "Icy blue-white comets with glowing fading tails"

    def __init__(
        self,
        num_pixels: int,
        comet_count: int = 5,
        tail_length: int = 18,
        speed: float = 35.0,
        head_color: str | Sequence[int] = WHITE,
        tail_color: str | Sequence[int] = ICE_BLUE,
    ) -> None:
        super().__init__(num_pixels)
        self.comet_count = max(1, int(comet_count))
        self.tail_length = max(2, int(tail_length))
        self.speed = float(speed)
        self.head_color: RGB = parse_color(head_color)
        self.tail_color: RGB = parse_color(tail_color)

    def render(self, elapsed_s: float) -> list[RGB]:
        frame: list[RGB] = [(2, 6, 18) for _ in range(self.num_pixels)]
        spacing = self.num_pixels / self.comet_count
        for c_idx in range(self.comet_count):
            head = (c_idx * spacing + elapsed_s * self.speed) % self.num_pixels
            head_i = int(head)
            for offset in range(self.tail_length):
                idx = (head_i - offset) % self.num_pixels
                ratio = offset / self.tail_length
                base = blend_color(self.head_color, self.tail_color, min(1.0, ratio * 1.8))
                c = scale_color(base, (1.0 - ratio) ** 2.2)
                r0, g0, b0 = frame[idx]
                frame[idx] = (min(255, r0 + c[0]), min(255, g0 + c[1]), min(255, b0 + c[2]))
        return frame


@register_animation
class StringSegmentsAnimation(Animation):
    """Alternating colors per physical LED string (e.g., 6 strings of 50 LEDs)."""

    name = "string_segments"
    description = "Alternates and rotates colors per 50-LED physical string segment"

    def __init__(
        self,
        num_pixels: int,
        palette: str | Sequence[Sequence[int]] = "classic",
        leds_per_string: int = 50,
        step_interval_s: float = 1.0,
    ) -> None:
        super().__init__(num_pixels)
        self.colors = resolve_palette(palette)
        self.leds_per_string = max(1, int(leds_per_string))
        self.step_interval_s = max(0.1, float(step_interval_s))

    def render(self, elapsed_s: float) -> list[RGB]:
        step = int(elapsed_s / self.step_interval_s)
        n_colors = len(self.colors)
        return [
            self.colors[((i // self.leds_per_string) + step) % n_colors]
            for i in range(self.num_pixels)
        ]
