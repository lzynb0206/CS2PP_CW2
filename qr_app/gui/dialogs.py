"""Native export dialogs and user-facing information; no browser components."""

from pathlib import Path

from PySide6.QtWidgets import QDialog, QDialogButtonBox, QFileDialog, QTextBrowser, QVBoxLayout

INFORMATION = """使用方法
在左侧输入文字，点击「生成二维码」，随后可保存 PNG 图片或编码日志。
也可从下拉列表载入作业指定样例。修改输入后，旧结果会清空，避免误存。

数据表示
本版本固定使用 Version 1、L 级纠错和 Byte Mode。默认评估八种掩码后选取最低罚分，
也可在左侧手动选 0–7。四项评分与最终掩码见「掩码评分」和编码日志。
同分时自动采用较小编号；手动设置不会被自动覆盖。更换掩码后需要重新生成。
ISO-8859-1 默认字符集，每条内容最多 17 字节。21 × 21 数字矩阵中，
0 是浅色，1 是深色。图片周围保留至少 4 个模块宽度的空白边界以便扫描。

外观与无障碍
点击「外观与无障碍」选择黑白、大尺寸、浅暖底或深蓝预设，也可自定义颜色、
导出尺寸、留白和外边框。每种预设均有文字说明。大字模式放大界面文字，
「放大预览」便于在屏幕上查看和试扫；导出尺寸和窗口预览大小相互独立。
颜色反转或对比度低于本程序 4.5:1 下限的设置不能应用；中等对比度、暗背景、
小尺寸会提示风险。对比度指标不是扫码认证，旧设备和低亮度优先选择黑白。
二维码模块保持完整方形；边框在留白之外。应用外观修改后须重新生成。
外观设置仅在本次运行生效，实际生成时会记入历史；取消设置不会修改原结果。

输入处理与完整性
输入中的空格和换行原样保留，不会自动删除或替换文字。
空输入、不能用 ISO-8859-1 编码的字符（例如中文、希腊字母）和超长输入
都会明确报错。失败时仍可查看和保存已经完成的编码步骤。
界面将输入和日志作为纯文本处理，不会执行输入内容。
Reed–Solomon 纠错用于恢复扫码时的部分损坏，不是数据加密或真实性验证。

图片反向解码
点击左侧「图片解码」→「导入图片」，选择 PNG、JPEG 或 BMP。支持单个正视、
方形模块的 Version 1 / ECC L / Byte 模式二维码，字符集 ISO-8859-1，掩码 0–7。
可识别 90° 整倍数旋转；不支持镜像、透视、其他版本/ECC、ECI 或其他编码模式。
窗口显示原文、识别模块、格式位恢复、反掩码、码字提取和纠错日志。
可复制原文、保存 UTF-8 文本、导出日志；复制/保存按解码结果保留控制字符与空格。
导入失败会清空旧原文并说明原因；取消文件选择保留当前结果。
解码不会新增生成历史，不修改主窗口输入，也不会自动访问识别出的链接。
单边最多 4096 像素，总像素最多 1600 万，文件最多 32 MiB。

隐私与安全
全部计算在本机完成；程序不连接网络。每次生成（包括失败）都会使用 pandas
在本地 CSV 中保存时间、唯一 ID、输入原文、版本、纠错等级、掩码、选项和结果。
点击「历史与统计」查看记录、保存位置、纠错等级次数和每日成功/失败趋势。
历史会在重启后保留；清除输入或关闭窗口不会删除历史文件。
历史、编码日志和二维码图片可能包含敏感信息，分享前请检查。
二维码可能指向钓鱼网站。扫码后请先检查链接；本程序不验证链接安全性。

版本范围
本版本不支持版本/纠错等级切换、覆盖 Logo 或模糊滤镜。
命令行可使用：python main.py --cli --mask auto（或 0–7）
图片解码：python main.py --decode qr.png --decoded-output decoded.txt --log decode_log.txt
"""


class InformationDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Information · 使用与数据说明")
        self.resize(680, 570)
        layout = QVBoxLayout(self)
        self.text = QTextBrowser()
        self.text.setPlainText(INFORMATION)
        self.text.setOpenExternalLinks(False)
        layout.addWidget(self.text)
        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)


def choose_export_path(parent, image: bool) -> Path | None:
    """Qt supplies suffix handling and an overwrite confirmation before accepting."""
    dialog = QFileDialog(parent, "保存二维码图片" if image else "保存编码日志")
    dialog.setAcceptMode(QFileDialog.AcceptSave)
    dialog.setFileMode(QFileDialog.AnyFile)
    dialog.setNameFilter("PNG 图片 (*.png)" if image else "文本日志 (*.txt)")
    dialog.setDefaultSuffix("png" if image else "txt")
    dialog.selectFile("qr.png" if image else "qr_log.txt")
    if dialog.exec() != QDialog.Accepted:
        return None
    return Path(dialog.selectedFiles()[0])
