"""Configuration dataclasses and YAML loader for xmaslights."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from xmaslights.palettes import RGB, parse_color, register_palette

VALID_PIXEL_ORDERS = {"RGB", "GRB", "BRG", "RBG", "RGBW", "GRBW"}
VALID_BACKENDS = {"pi5", "terminal", "mock"}
VALID_LOG_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}


@dataclass
class HardwareConfig:
    """Hardware configuration for WS2811 LED strings on Raspberry Pi 5."""

    num_pixels: int
    strings: int
    leds_per_string: int
    pin: str
    brightness: float
    pixel_order: str
    backend: str

    def __post_init__(self) -> None:
        if self.num_pixels <= 0:
            raise ValueError(f"num_pixels must be positive, got {self.num_pixels}")
        if not 0.0 <= self.brightness <= 1.0:
            raise ValueError(f"brightness must be in [0.0, 1.0], got {self.brightness}")
        self.pixel_order = self.pixel_order.upper()
        if self.pixel_order not in VALID_PIXEL_ORDERS:
            raise ValueError(
                f"Invalid pixel_order '{self.pixel_order}'. Must be one of {sorted(VALID_PIXEL_ORDERS)}"
            )
        self.backend = self.backend.lower()
        if self.backend not in VALID_BACKENDS:
            raise ValueError(
                f"Invalid backend '{self.backend}'. Must be one of {sorted(VALID_BACKENDS)}"
            )


@dataclass
class RunnerConfig:
    """Timing and cycling behavior for the animation runner."""

    default_duration_s: float
    transition_fade_s: float
    fps: float
    shuffle: bool = False
    max_cycles: int | None = None

    def __post_init__(self) -> None:
        if self.default_duration_s <= 0:
            raise ValueError("default_duration_s must be positive")
        if self.transition_fade_s < 0:
            raise ValueError("transition_fade_s must be non-negative")
        if self.fps <= 0:
            raise ValueError("fps must be positive")
        if self.max_cycles is not None and self.max_cycles <= 0:
            raise ValueError("max_cycles must be positive or null")


@dataclass
class LoggingConfig:
    """Logging configuration."""

    level: str = "INFO"

    def __post_init__(self) -> None:
        self.level = self.level.upper()
        if self.level not in VALID_LOG_LEVELS:
            raise ValueError(
                f"Invalid logging level '{self.level}'. Must be one of {sorted(VALID_LOG_LEVELS)}"
            )


@dataclass
class AnimationSpec:
    """Single animation entry in the cycling playlist."""

    name: str
    duration_s: float | None = None
    enabled: bool = True
    params: dict[str, Any] = field(default_factory=dict)


@dataclass
class AppConfig:
    """Top-level application configuration loaded from YAML."""

    hardware: HardwareConfig
    runner: RunnerConfig
    animations: list[AnimationSpec]
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    palettes: dict[str, list[RGB]] = field(default_factory=dict)


def load_config(path: str | Path = "config.yaml") -> AppConfig:
    """Load an AppConfig from a YAML (.yaml/.yml) file."""
    config_path = Path(path)
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    raw = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"Config root must be a YAML mapping, got {type(raw).__name__}")

    for section in ("hardware", "runner", "animations"):
        if section not in raw:
            raise ValueError(f"Missing required config section: '{section}'")

    hardware = HardwareConfig(**raw["hardware"])
    runner = RunnerConfig(**raw["runner"])
    log_cfg = LoggingConfig(**raw.get("logging", {}))

    custom_palettes: dict[str, list[RGB]] = {}
    for name, colors in (raw.get("palettes") or {}).items():
        parsed = [parse_color(c) for c in colors]
        register_palette(name, parsed)
        custom_palettes[name.lower().strip()] = parsed

    animations = [
        AnimationSpec(
            name=entry["name"],
            duration_s=entry.get("duration_s"),
            enabled=entry.get("enabled", True),
            params=dict(entry.get("params") or {}),
        )
        for entry in raw["animations"]
        if entry.get("enabled", True)
    ]
    if not animations:
        raise ValueError("Config must contain at least one enabled animation")

    return AppConfig(
        hardware=hardware,
        runner=runner,
        logging=log_cfg,
        palettes=custom_palettes,
        animations=animations,
    )
