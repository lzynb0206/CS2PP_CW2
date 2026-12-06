"""QR display settings and conservative readability checks (not scan certification)."""

from dataclasses import asdict, dataclass
import re

from qr_app.i18n import message as tr


def rgb(hex_color: str) -> tuple[int, int, int]:
    if not isinstance(hex_color, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", hex_color):
        raise ValueError(tr('颜色需要使用 #RRGGBB 格式，例如 #000000。'))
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
            raise ValueError(tr('反色或同色会降低扫描可靠性；请使用深色模块、浅色背景。'))
        if self.contrast < 4.5:
            raise ValueError(tr('对比度过低（{p0:.2f}:1）；请加深模块或调亮背景，达到本程序的 4.5:1 下限。', p0=self.contrast))
        if type(self.scale) is not int or not 4 <= self.scale <= 64:
            raise ValueError(tr('导出尺寸应为每模块 4–64 像素。'))
        if type(self.quiet_zone) is not int or not 4 <= self.quiet_zone <= 12:
            raise ValueError(tr('二维码四周必须保留 4–12 个模块的空白边界。'))
        if type(self.frame) is not bool:
            raise ValueError(tr('外边框选项必须为布尔值。'))

    def warnings(self) -> list[str]:
        self.validate()
        messages = []
        if self.contrast < 7:
            messages.append(tr('对比度低于 7:1，低屏幕亮度、视力较弱或旧扫码器场景建议改用黑白高对比度。'))
        if luminance(self.background) < 0.75:
            messages.append(tr('背景偏暗，降低屏幕亮度或打印后可能难以扫描，建议使用白色背景。'))
        if self.scale < 8:
            messages.append(tr('导出图片较小，远距离、旧设备或缩印时可能扫描失败，建议增大尺寸。'))
        if self.frame:
            messages.append(tr('边框位于留白之外；裁切、截图或排版时请保留完整边界。'))
        return messages

    def options(self) -> dict:
        return {**asdict(self), "module_shape": "square"}


@dataclass(frozen=True)
class Preset:
    name: str
    description: str
    appearance: Appearance


PRESETS = {
    "standard": Preset(tr('黑白高对比度'), tr('黑色方形模块、白色背景。以明暗区分，不依赖辨色；优先用于旧设备、低亮度屏幕和一般扫描。'), Appearance()),
    "large": Preset(tr('大尺寸 · 宽留白'), tr('黑白配色、每模块 32 像素、6 模块留白。适合需要更大图片或更清晰边界的场景；屏幕上可配合「放大预览」。'), Appearance(scale=32, quiet_zone=6)),
    "warm": Preset(tr('浅暖底 · 深灰'), tr('浅暖背景搭配深灰模块，减少纯白观感，仍以明暗区分。实际舒适度因人而异，低亮度或旧设备优先使用黑白。'), Appearance("#202020", "#fff8e7", 24, 6)),
    "navy": Preset(tr('深蓝 · 白底'), tr('深蓝模块与白色背景保持较大亮度差，不依赖红绿区别。使用前仍应在目标设备上试扫。'), Appearance("#142b49", "#ffffff", 24)),
}
