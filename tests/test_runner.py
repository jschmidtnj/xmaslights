"""Unit tests for LightRunner cycling, transitions, and CLI."""

import unittest
from pathlib import Path

from xmaslights.cli import main as cli_main
from xmaslights.config import AnimationSpec, AppConfig, HardwareConfig, RunnerConfig
from xmaslights.runner import LightRunner
from xmaslights.strip import MockStrip

REPO_CONFIG = str(Path(__file__).resolve().parent.parent / "config.yaml")


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now

    def sleep(self, dt: float) -> None:
        self.now += dt


class TestRunner(unittest.TestCase):
    def test_runner_cycles_and_closes_strip(self) -> None:
        clock = FakeClock()
        strip = MockStrip(num_pixels=30)
        cfg = AppConfig(
            hardware=HardwareConfig(
                num_pixels=30,
                strings=1,
                leds_per_string=30,
                pin="D18",
                brightness=0.5,
                pixel_order="RGB",
                backend="mock",
            ),
            runner=RunnerConfig(default_duration_s=1.0, transition_fade_s=0.2, fps=10.0),
            animations=[
                AnimationSpec("alternating", duration_s=0.5),
                AnimationSpec("candy_cane", duration_s=0.5),
            ],
        )
        runner = LightRunner(strip=strip, config=cfg, clock=clock, sleep_fn=clock.sleep)
        runner.run_forever(max_cycles=2)

        self.assertTrue(strip.closed)
        self.assertGreater(strip.show_count, 10)
        self.assertEqual(set(strip.pixels), {(0, 0, 0)})

    def test_cli_list_and_mock_run(self) -> None:
        self.assertEqual(cli_main(["list", "--config", REPO_CONFIG]), 0)
        rc = cli_main(
            [
                "run",
                "--config",
                REPO_CONFIG,
                "--backend",
                "mock",
                "--num-pixels",
                "20",
                "--duration",
                "0.05",
                "--fps",
                "20",
                "--cycles",
                "1",
            ]
        )
        self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
