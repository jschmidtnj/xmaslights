"""Animation cycling runner with smooth transitions and clean signal handling."""

from __future__ import annotations

import logging
import random
import signal
import threading
import time
from collections.abc import Callable

from xmaslights.animations import Animation, create_animation
from xmaslights.config import AnimationSpec, AppConfig
from xmaslights.palettes import OFF, RGB, blend_color
from xmaslights.strip import PixelStrip, TerminalPreviewStrip

logger = logging.getLogger(__name__)


class LightRunner:
    """Cycles through a playlist of Christmas animations on a PixelStrip."""

    def __init__(
        self,
        strip: PixelStrip,
        config: AppConfig,
        clock: Callable[[], float] = time.monotonic,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self.strip = strip
        self.config = config
        self._clock = clock
        self._sleep = sleep_fn
        self._stop_event = threading.Event()
        self._last_frame: list[RGB] = [OFF] * strip.num_pixels

    def stop(self) -> None:
        """Request a clean stop of the animation loop."""
        self._stop_event.set()

    def install_signal_handlers(self) -> None:
        """Register SIGINT and SIGTERM handlers to stop cleanly and turn off LEDs."""

        def _handle(signum: int, _frame: object) -> None:
            logger.info("Received signal %s; shutting down lights...", signum)
            self.stop()

        signal.signal(signal.SIGINT, _handle)
        signal.signal(signal.SIGTERM, _handle)

    def _build_entry(self, spec: AnimationSpec) -> tuple[Animation, float]:
        anim = create_animation(spec.name, num_pixels=self.strip.num_pixels, **spec.params)
        duration = (
            spec.duration_s
            if spec.duration_s is not None
            else self.config.runner.default_duration_s
        )
        return anim, duration

    def run_animation(self, anim: Animation, duration_s: float | None = None) -> None:
        """Run a single animation until `duration_s` elapses (or indefinitely if None)."""
        anim.reset()
        if isinstance(self.strip, TerminalPreviewStrip):
            self.strip.label = anim.name

        fps = self.config.runner.fps
        frame_period = 1.0 / fps
        fade_s = self.config.runner.transition_fade_s
        prev_frame = list(self._last_frame)

        start = self._clock()
        logger.info("Starting animation '%s' (duration=%s)", anim.name, duration_s)

        while not self._stop_event.is_set():
            now = self._clock()
            elapsed = now - start
            if duration_s is not None and elapsed >= duration_s:
                break

            frame = anim.render(elapsed)
            if fade_s > 0.0 and elapsed < fade_s:
                t = elapsed / fade_s
                blended = [blend_color(p, c, t) for p, c in zip(prev_frame, frame, strict=True)]
                self.strip.set_pixels(blended)
                self._last_frame = blended
            else:
                self.strip.set_pixels(frame)
                self._last_frame = frame

            self.strip.show()

            render_time = self._clock() - now
            remaining = frame_period - render_time
            if remaining > 0:
                self._sleep(remaining)

    def run_forever(self, max_cycles: int | None = None) -> None:
        """Cycle through the configured animation playlist until stopped or `max_cycles` reached."""
        playlist = list(self.config.animations)
        if not playlist:
            raise ValueError("Animation playlist is empty")

        cycle_limit = max_cycles if max_cycles is not None else self.config.runner.max_cycles
        cycles = 0
        try:
            while not self._stop_event.is_set():
                if cycle_limit is not None and cycles >= cycle_limit:
                    break

                order = list(playlist)
                if self.config.runner.shuffle:
                    random.shuffle(order)

                for spec in order:
                    if self._stop_event.is_set():
                        break
                    anim, duration = self._build_entry(spec)
                    self.run_animation(anim, duration_s=duration)

                cycles += 1
        finally:
            self.strip.close()
