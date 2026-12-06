"""QR display settings and conservative readability checks (not scan certification)."""

from dataclasses import asdict, dataclass
import re



def rgb(hex_color: str) -> tuple[int, int, int]:
    if not isinstance(hex_color, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", hex_color):
        raise ValueError('Use #RRGGBB for colours, for example #000000.')
    return tuple(int(hex_color[i:i + 2], 16) for i in (1, 3, 5))


def luminance(hex_color: str) -> float:
    channels = [value / 255 for value in rgb(hex_color)]
    linear = [value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4
              for value in channels]
    return sum(value * weight for value, weight in zip(linear, (0.2126, 0.7152, 0.0722)))


@dataclass(frozen=True)
class Appearance:
    foreground: str = "#000000"
    background: str = "#ffffff"
    scale: int = 16
    quiet_zone: int = 4
    frame: bool = False

    @property
    def modules(self) -> int:
        return self.modules_for(21)

    def modules_for(self, symbol_size: int) -> int:
        """Return the symbol width in modules, including the quiet zone and optional frame."""
        return symbol_size + 2 * self.quiet_zone + (4 if self.frame else 0)

    def pixels_for(self, symbol_size: int) -> int:
        return self.modules_for(symbol_size) * self.scale

    @property
    def pixels(self) -> int:
        return self.modules * self.scale

    @property
    def contrast(self) -> float:
        light, dark = sorted((luminance(self.foreground), luminance(self.background)), reverse=True)
        return (light + 0.05) / (dark + 0.05)

    def validate(self) -> None:
        foreground, background = luminance(self.foreground), luminance(self.background)
        if foreground >= background:
            raise ValueError('Inverted or identical colours reduce scan reliability. Use dark modules on a light background.')
        if self.contrast < 4.5:
            raise ValueError(f"Contrast is too low ({self.contrast:.2f}:1). Darken the modules or lighten the background to meet the app's 4.5:1 minimum.")
        if type(self.scale) is not int or not 4 <= self.scale <= 64:
            raise ValueError('Export resolution must be 4–64 pixels per module.')
        if type(self.quiet_zone) is not int or not 4 <= self.quiet_zone <= 12:
            raise ValueError('Keep a quiet zone of 4–12 modules on every side.')
        if type(self.frame) is not bool:
            raise ValueError('The outer frame setting must be a boolean.')

    def warnings(self) -> list[str]:
        self.validate()
        messages = []
        if self.contrast < 7:
            messages.append('Contrast is below 7:1. Choose black and white for dim screens, low vision or older scanners.')
        if luminance(self.background) < 0.75:
            messages.append('The background is dark and may be difficult to scan in low light or in print. A white background is recommended.')
        if self.scale < 8:
            messages.append('The exported image is small. Increase its size for scanning at a distance, on older devices or after printing at reduced size.')
        if self.frame:
            messages.append('The frame is outside the quiet zone. Keep the entire border when cropping, capturing or arranging the image.')
        return messages

    def options(self) -> dict:
        return {**asdict(self), "module_shape": "square"}


@dataclass(frozen=True)
class Preset:
    name: str
    description: str
    appearance: Appearance


PRESETS = {
    "standard": Preset('High-contrast black & white', 'Black square modules on white. Uses brightness rather than colour differences; recommended for older devices, dim screens and general scanning.', Appearance()),
    "large": Preset('Large · wide quiet zone', 'Black and white, 32 pixels per module and a 6-module quiet zone. For larger images and clearer borders; use Enlarge preview on screen.', Appearance(scale=32, quiet_zone=6)),
    "warm": Preset('Warm background · dark grey', 'Dark grey modules on a light warm background reduce the pure-white appearance. Comfort varies; prefer black and white in low light or on older devices.', Appearance("#202020", "#fff8e7", 24, 6)),
    "navy": Preset('Navy · white background', 'Navy modules on white provide a large brightness difference without relying on red/green discrimination. Test on the target device before use.', Appearance("#142b49", "#ffffff", 24)),
}
