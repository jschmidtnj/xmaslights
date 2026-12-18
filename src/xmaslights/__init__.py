"""xmaslights: Python library for cycling Christmas light animations on Raspberry Pi 5."""

from xmaslights.animations import (
    ANIMATION_REGISTRY,
    Animation,
    create_animation,
    list_animations,
    register_animation,
)
from xmaslights.config import (
    AnimationSpec,
    AppConfig,
    HardwareConfig,
    LoggingConfig,
    RunnerConfig,
    load_config,
)
from xmaslights.palettes import PALETTES, RGB, parse_color, register_palette, resolve_palette
from xmaslights.runner import LightRunner
from xmaslights.strip import (
    MockStrip,
    Pi5NeoPixelStrip,
    PixelStrip,
    TerminalPreviewStrip,
    create_strip,
)

__all__ = [
    "ANIMATION_REGISTRY",
    "PALETTES",
    "RGB",
    "Animation",
    "AnimationSpec",
    "AppConfig",
    "HardwareConfig",
    "LightRunner",
    "LoggingConfig",
    "MockStrip",
    "Pi5NeoPixelStrip",
    "PixelStrip",
    "RunnerConfig",
    "TerminalPreviewStrip",
    "create_animation",
    "create_strip",
    "list_animations",
    "load_config",
    "parse_color",
    "register_animation",
    "register_palette",
    "resolve_palette",
]
