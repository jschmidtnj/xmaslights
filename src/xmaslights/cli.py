"""Command-line interface for xmaslights."""

from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Sequence
from pathlib import Path

from xmaslights.animations import create_animation, list_animations
from xmaslights.config import AppConfig, load_config
from xmaslights.palettes import PALETTES
from xmaslights.runner import LightRunner
from xmaslights.strip import create_strip

DEFAULT_CONFIG_PATH = "config.yaml"


def _add_config_and_override_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "-c",
        "--config",
        type=str,
        default=DEFAULT_CONFIG_PATH,
        help=f"Path to YAML configuration file (default: {DEFAULT_CONFIG_PATH})",
    )
    parser.add_argument(
        "--backend",
        choices=["pi5", "terminal", "mock"],
        default=None,
        help="Override LED strip backend from config",
    )
    parser.add_argument("--num-pixels", type=int, default=None, help="Override total LED count")
    parser.add_argument("--pin", type=str, default=None, help="Override Pi 5 GPIO pin name")
    parser.add_argument(
        "--brightness", type=float, default=None, help="Override global brightness 0.0-1.0"
    )
    parser.add_argument(
        "--pixel-order",
        type=str,
        default=None,
        help="Override pixel color order (RGB, GRB, BRG, RBG, RGBW, GRBW)",
    )


def _apply_overrides(cfg: AppConfig, args: argparse.Namespace) -> AppConfig:
    if getattr(args, "backend", None) is not None:
        cfg.hardware.backend = args.backend
    if getattr(args, "num_pixels", None) is not None:
        cfg.hardware.num_pixels = args.num_pixels
    if getattr(args, "pin", None) is not None:
        cfg.hardware.pin = args.pin
    if getattr(args, "brightness", None) is not None:
        cfg.hardware.brightness = args.brightness
    if getattr(args, "pixel_order", None) is not None:
        cfg.hardware.pixel_order = args.pixel_order.upper()
    if getattr(args, "fps", None) is not None:
        cfg.runner.fps = args.fps
    if getattr(args, "duration", None) is not None:
        cfg.runner.default_duration_s = args.duration
        for spec in cfg.animations:
            spec.duration_s = args.duration
    if getattr(args, "shuffle", False):
        cfg.runner.shuffle = True
    return cfg


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="xmaslights",
        description="Config-driven Christmas light controller for WS2811 strings on Raspberry Pi 5",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable verbose debug logging (overrides config.yaml logging.level)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # list
    list_p = sub.add_parser("list", help="List all available animations and color palettes")
    list_p.add_argument(
        "-c",
        "--config",
        type=str,
        default=DEFAULT_CONFIG_PATH,
        help=f"Optional YAML config path to include custom palettes (default: {DEFAULT_CONFIG_PATH})",
    )

    # run
    run_p = sub.add_parser("run", help="Cycle through animations defined in config.yaml")
    _add_config_and_override_args(run_p)
    run_p.add_argument(
        "--duration", type=float, default=None, help="Override duration (seconds) per animation"
    )
    run_p.add_argument("--fps", type=float, default=None, help="Override target frame rate")
    run_p.add_argument("--shuffle", action="store_true", help="Shuffle animation order each cycle")
    run_p.add_argument(
        "--cycles",
        type=int,
        default=None,
        help="Override max playlist cycles before exiting",
    )

    # play
    play_p = sub.add_parser(
        "play", help="Play a single named animation using hardware settings from config.yaml"
    )
    play_p.add_argument(
        "animation", type=str, help="Name of animation to run (see `xmaslights list`)"
    )
    _add_config_and_override_args(play_p)
    play_p.add_argument(
        "--duration", type=float, default=None, help="Duration in seconds (default: forever)"
    )
    play_p.add_argument("--fps", type=float, default=None, help="Override target frame rate")
    play_p.add_argument(
        "--palette", type=str, default=None, help="Override color palette name (if supported)"
    )

    # off
    off_p = sub.add_parser("off", help="Turn all LEDs off immediately")
    _add_config_and_override_args(off_p)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "list":
        if Path(args.config).exists():
            load_config(args.config)
        print("Animations:")
        for name, desc in list_animations():
            print(f"  {name:<18} {desc}")
        print("\nPalettes:")
        for name, colors in sorted(PALETTES.items()):
            print(f"  {name:<18} ({len(colors)} colors)")
        return 0

    cfg = load_config(args.config)
    cfg = _apply_overrides(cfg, args)

    log_level = logging.DEBUG if args.verbose else getattr(logging, cfg.logging.level)
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    strip = create_strip(cfg.hardware)

    if args.command == "off":
        strip.close()
        return 0

    runner = LightRunner(strip=strip, config=cfg)
    runner.install_signal_handlers()

    if args.command == "run":
        runner.run_forever(max_cycles=args.cycles)
        return 0

    if args.command == "play":
        params = {}
        if args.palette:
            params["palette"] = args.palette
        anim = create_animation(args.animation, num_pixels=strip.num_pixels, **params)
        try:
            runner.run_animation(anim, duration_s=args.duration)
        finally:
            strip.close()
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
