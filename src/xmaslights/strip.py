"""LED strip hardware abstraction with Pi 5 PIO, terminal preview, and mock backends."""

from __future__ import annotations

import shutil
import sys
from collections.abc import Sequence
from typing import Protocol

from xmaslights.config import HardwareConfig
from xmaslights.palettes import OFF, RGB, clamp_rgb, scale_color


class PixelStrip(Protocol):
    """Protocol implemented by all LED strip backends."""

    @property
    def num_pixels(self) -> int: ...

    def __len__(self) -> int: ...

    def __getitem__(self, index: int) -> RGB: ...

    def __setitem__(self, index: int, color: RGB) -> None: ...

    def fill(self, color: RGB) -> None: ...

    def set_pixels(self, colors: Sequence[RGB]) -> None: ...

    def show(self) -> None: ...

    def clear(self) -> None: ...

    def close(self) -> None: ...


class Pi5NeoPixelStrip:
    """Raspberry Pi 5 PIO NeoPixel backend via Adafruit-Blinka-Raspberry-Pi5-Neopixel."""

    def __init__(
        self,
        num_pixels: int = 300,
        pin: str = "D18",
        brightness: float = 0.4,
        pixel_order: str = "RGB",
    ) -> None:
        try:
            import board  # type: ignore[import-not-found]
            import neopixel  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError(
                f"Failed to import Raspberry Pi 5 NeoPixel libraries ({exc}). "
                "Install them on your Pi 5 with: sudo apt install -y swig liblgpio-dev && "
                "poetry install --extras pi5"
            ) from exc

        if not hasattr(board, pin):
            raise ValueError(f"Unknown board pin '{pin}' (expected e.g. 'D18', 'D13', 'D12')")

        board_pin = getattr(board, pin)
        order_const = getattr(neopixel, pixel_order.upper(), pixel_order.upper())

        self._num_pixels = num_pixels
        self._buffer: list[RGB] = [OFF] * num_pixels
        self._pixels = neopixel.NeoPixel(
            board_pin,
            num_pixels,
            brightness=brightness,
            auto_write=False,
            pixel_order=order_const,
        )

    @property
    def num_pixels(self) -> int:
        return self._num_pixels

    def __len__(self) -> int:
        return self._num_pixels

    def __getitem__(self, index: int) -> RGB:
        return self._buffer[index]

    def __setitem__(self, index: int, color: RGB) -> None:
        rgb = clamp_rgb(color)
        self._buffer[index] = rgb
        self._pixels[index] = rgb

    def fill(self, color: RGB) -> None:
        rgb = clamp_rgb(color)
        self._buffer = [rgb] * self._num_pixels
        self._pixels.fill(rgb)

    def set_pixels(self, colors: Sequence[RGB]) -> None:
        limit = min(self._num_pixels, len(colors))
        for i in range(limit):
            rgb = clamp_rgb(colors[i])
            self._buffer[i] = rgb
            self._pixels[i] = rgb

    def show(self) -> None:
        self._pixels.show()

    def clear(self) -> None:
        self.fill(OFF)
        self.show()

    def close(self) -> None:
        self.clear()
        if hasattr(self._pixels, "deinit"):
            self._pixels.deinit()


class MockStrip:
    """In-memory LED strip backend for unit tests and dry runs."""

    def __init__(self, num_pixels: int = 300, brightness: float = 1.0) -> None:
        self._num_pixels = num_pixels
        self.brightness = brightness
        self.pixels: list[RGB] = [OFF] * num_pixels
        self.show_count: int = 0
        self.closed: bool = False

    @property
    def num_pixels(self) -> int:
        return self._num_pixels

    def __len__(self) -> int:
        return self._num_pixels

    def __getitem__(self, index: int) -> RGB:
        return self.pixels[index]

    def __setitem__(self, index: int, color: RGB) -> None:
        self.pixels[index] = clamp_rgb(color)

    def fill(self, color: RGB) -> None:
        rgb = clamp_rgb(color)
        self.pixels = [rgb] * self._num_pixels

    def set_pixels(self, colors: Sequence[RGB]) -> None:
        limit = min(self._num_pixels, len(colors))
        for i in range(limit):
            self.pixels[i] = clamp_rgb(colors[i])

    def show(self) -> None:
        self.show_count += 1

    def clear(self) -> None:
        self.fill(OFF)
        self.show()

    def close(self) -> None:
        self.clear()
        self.closed = True


class TerminalPreviewStrip(MockStrip):
    """ANSI 24-bit truecolor terminal preview for testing animations off-Pi."""

    def __init__(
        self,
        num_pixels: int = 300,
        brightness: float = 1.0,
        columns: int | None = None,
    ) -> None:
        super().__init__(num_pixels=num_pixels, brightness=brightness)
        self._columns = columns
        self.label: str = ""

    def show(self) -> None:
        super().show()
        term_width = self._columns or max(
            40, min(100, shutil.get_terminal_size((80, 24)).columns - 2)
        )
        step = max(1.0, self._num_pixels / term_width)
        cells: list[str] = []
        count = min(term_width, self._num_pixels)
        for col in range(count):
            idx = min(self._num_pixels - 1, int(col * step))
            r, g, b = scale_color(self.pixels[idx], max(0.35, self.brightness))
            cells.append(f"\033[38;2;{r};{g};{b}m●")
        prefix = f"[{self.label:<18}] " if self.label else ""
        sys.stdout.write(f"\r{prefix}{''.join(cells)}\033[0m")
        sys.stdout.flush()

    def close(self) -> None:
        super().close()
        sys.stdout.write("\n")
        sys.stdout.flush()


def create_strip(config: HardwareConfig) -> PixelStrip:
    """Instantiate the configured PixelStrip backend."""
    if config.backend == "pi5":
        return Pi5NeoPixelStrip(
            num_pixels=config.num_pixels,
            pin=config.pin,
            brightness=config.brightness,
            pixel_order=config.pixel_order,
        )
    if config.backend == "terminal":
        return TerminalPreviewStrip(
            num_pixels=config.num_pixels,
            brightness=config.brightness,
        )
    if config.backend == "mock":
        return MockStrip(
            num_pixels=config.num_pixels,
            brightness=config.brightness,
        )
    raise ValueError(f"Unsupported backend: {config.backend}")
