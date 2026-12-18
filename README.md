# xmaslights

Python library and CLI for cycling festive Christmas light animations on **WS2811** addressable LED strings driven by a **Raspberry Pi 5**.

Designed for **6 × 50-LED WS2811 strings (300 LEDs total)** daisy-chained in series, using the Raspberry Pi 5's PIO hardware via `Adafruit-Blinka-Raspberry-Pi5-Neopixel`, with a built-in ANSI truecolor terminal preview backend so you can develop and test animations on macOS/Linux before deploying to your Pi.

## Built-in Animations (14)

| Animation | Description |
| --- | --- |
| `alternating` | Classic `dmlond`-style alternating color blocks that step and rotate |
| `alternating_fade` | Alternating color blocks with smooth crossfades between shifts |
| `vintage_c9` | Nostalgic multicolor C9 bulbs with gentle warm organic shimmer |
| `candy_cane` | Scrolling red-and-white barber-pole stripes |
| `twinkle` | Random twinkling sparkles fading over a soft dim backdrop |
| `snowfall` | White and ice-blue snowflakes drifting with fading trails |
| `theater_chase` | Classic theater marquee chasing bulbs |
| `breathing` | Smooth sinusoidal breathing fade across holiday colors |
| `color_wipe` | Progressive paint-on wipe across all 300 pixels |
| `rainbow_wave` | Smooth flowing HSV rainbow wave |
| `aurora` | Slow undulating emerald, teal, blue, and violet northern lights |
| `fireplace` | Cozy warm hearth flicker with glowing embers and flames |
| `icicle_comet` | Icy blue-white comets with glowing fading tails |
| `string_segments` | Alternates and rotates colors per 50-LED physical string (6 segments) |

## Hardware Notes (6 × 50 WS2811 on Raspberry Pi 5)

1. **Power Supply & Injection**: 300 WS2811 LEDs draw significant current (up to ~18A at 5V or ~9A at 12V at full white—never power them from the Pi's 5V header). Use an external power supply matching your strings' voltage (5V or 12V), connect **power supply GND to a Raspberry Pi GND pin**, and inject power every 2–3 strings (e.g., at pixel 0 and pixel 150) to prevent voltage drop / color shifting at the far end.
2. **Data Pin**: Connect the first string's `DIN` to **GPIO 18** (`board.D18`, physical pin 12). A 3.3V-to-5V logic level shifter (e.g., `74AHCT125`) and a 330Ω–470Ω series resistor on the data line are recommended for clean signal integrity.
3. **Color Order**: Most WS2811 bullet/fairy string lights use `RGB` (the default here). If red and green appear swapped, change `"pixel_order"` to `"GRB"` in your config.
4. **Pi 5 PIO Kernel Support**: Ensure `/dev/pio0` exists on your Raspberry Pi 5:
   ```bash
   sudo apt update && sudo apt upgrade -y
   sudo rpi-eeprom-update -a
   sudo reboot
   ls -l /dev/pio0
   ```

## Installation (pyenv + Poetry)

### Local development (macOS / Linux)
```bash
pyenv install 3.11
pyenv local 3.11
poetry env use "$(pyenv which python)"
poetry install
```

### Raspberry Pi 5 deployment
```bash
sudo apt install -y swig liblgpio-dev
pyenv install 3.11
pyenv local 3.11
poetry env use "$(pyenv which python)"
poetry install --extras pi5
```

## Usage

### List animations & palettes
```bash
poetry run xmaslights list
```

### Preview in your terminal (no Raspberry Pi required)
```bash
poetry run xmaslights run --backend terminal --duration 5
poetry run xmaslights play candy_cane --backend terminal --duration 10
```

### Run on Raspberry Pi 5
Edit `config.yaml` as needed (brightness, pin, pixel order, palettes, playlist order, or `enabled: false` to skip animations), then run:
```bash
sudo -E env PATH="$PATH" poetry run xmaslights run --config config.yaml
```

### Turn LEDs off
```bash
sudo -E env PATH="$PATH" poetry run xmaslights off --config config.yaml
```

### Use as a Python library
```python
from xmaslights import LightRunner, create_strip, load_config

config = load_config("config.yaml")
strip = create_strip(config.hardware)
runner = LightRunner(strip=strip, config=config)
runner.install_signal_handlers()
runner.run_forever()
```

### Auto-start with `systemd`
1. Find your Poetry virtualenv path on the Pi:
   ```bash
   poetry env info --path
   ```
2. Update `ExecStart` and `ExecStop` in `systemd/xmaslights.service` with that path and your config location.
3. Install and enable the service:
   ```bash
   sudo cp systemd/xmaslights.service /etc/systemd/system/xmaslights.service
   sudo systemctl daemon-reload
   sudo systemctl enable --now xmaslights.service
   journalctl -u xmaslights.service -f
   ```

### Auto-update from GitHub (`systemd` timer)
To periodically pull the latest `main` branch from GitHub (every 5 minutes), reinstall dependencies if `pyproject.toml`/`poetry.lock` changed, and restart `xmaslights.service` **only when new commits arrive**:
```bash
sudo cp systemd/xmaslights-update.service systemd/xmaslights-update.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now xmaslights-update.timer
systemctl list-timers xmaslights-update.timer
journalctl -u xmaslights-update.service -f
```

## Linting, Formatting & Tests
```bash
poetry run ruff check .
poetry run ruff format --check .
poetry run pytest
```
