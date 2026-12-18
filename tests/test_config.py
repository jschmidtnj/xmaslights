"""Unit tests for YAML configuration loading and validation."""

import tempfile
import unittest
from pathlib import Path

from xmaslights.config import HardwareConfig, load_config
from xmaslights.palettes import resolve_palette


class TestConfig(unittest.TestCase):
    def test_load_repo_config_yaml(self) -> None:
        repo_cfg = Path(__file__).resolve().parent.parent / "config.yaml"
        cfg = load_config(repo_cfg)
        self.assertEqual(cfg.hardware.num_pixels, 300)
        self.assertEqual(cfg.hardware.strings, 6)
        self.assertEqual(cfg.hardware.leds_per_string, 50)
        self.assertEqual(cfg.hardware.pin, "D18")
        self.assertEqual(cfg.hardware.backend, "pi5")
        self.assertEqual(len(cfg.animations), 14)
        self.assertIn("custom_tree", cfg.palettes)
        self.assertEqual(len(resolve_palette("custom_tree")), 4)

    def test_load_custom_yaml_with_disabled_animation(self) -> None:
        yaml_text = """
hardware:
  num_pixels: 150
  strings: 3
  leds_per_string: 50
  pin: D13
  brightness: 0.5
  pixel_order: GRB
  backend: mock

runner:
  default_duration_s: 10.0
  transition_fade_s: 0.5
  fps: 20.0

logging:
  level: DEBUG

palettes:
  my_custom:
    - "#ff0000"
    - [0, 255, 0]

animations:
  - name: candy_cane
    duration_s: 12.0
    params:
      stripe_width: 4
  - name: snowfall
    enabled: false
"""
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "lights.yaml"
            p.write_text(yaml_text, encoding="utf-8")
            cfg = load_config(p)
            self.assertEqual(cfg.hardware.num_pixels, 150)
            self.assertEqual(cfg.hardware.pin, "D13")
            self.assertEqual(cfg.hardware.pixel_order, "GRB")
            self.assertEqual(cfg.logging.level, "DEBUG")
            self.assertEqual(len(cfg.animations), 1)
            self.assertEqual(cfg.animations[0].name, "candy_cane")
            self.assertEqual(cfg.animations[0].params["stripe_width"], 4)
            self.assertEqual(resolve_palette("my_custom"), [(255, 0, 0), (0, 255, 0)])

    def test_invalid_brightness_raises(self) -> None:
        with self.assertRaises(ValueError):
            HardwareConfig(
                num_pixels=300,
                strings=6,
                leds_per_string=50,
                pin="D18",
                brightness=1.5,
                pixel_order="RGB",
                backend="mock",
            )


if __name__ == "__main__":
    unittest.main()
