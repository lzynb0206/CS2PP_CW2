"""Native export dialogs and user-facing information; no browser components."""

from pathlib import Path
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout

from qr_app.gui.localization import QDialog, QFileDialog, QPlainTextEdit, QPushButton
from qr_app.i18n import message as tr

INFORMATION = tr("""使用方法
在左侧输入文字，点击「生成二维码」，随后可保存 PNG 图片或编码日志。
选择作业样例并点击「载入」，会自动生成二维码，无需再次点击「生成二维码」。
载入会使用当前版本、纠错、掩码和外观设置；不支持的字符或容量不足会显示错误。
修改输入后，旧结果会清空，避免误存。
点击预览区右上角的语言按钮，可在中英文之间切换，不会清除当前结果。

数据表示
支持二维码 Version 1/2、L/M/Q/H 级纠错和 Byte Mode。默认评估八种掩码后选取最低罚分，
也可在左侧手动选 0–7。四项评分与最终掩码见「掩码评分」和编码日志。
同分时自动采用较小编号；手动设置不会被自动覆盖。更换掩码后需要重新生成。
ISO-8859-1 字符集，Version 1 为 21 × 21、Version 2 为 25 × 25 模块。
V1 的 L/M/Q/H 容量分别为 17/14/11/7 字节；V2 为 32/26/20/14 字节。
默认选择能容纳输入的最小版本，并按作业要求选最低纠错等级 L。
手动设置版本或纠错等级会被保留；装不下时报错，不会自动改变手动设置。
左侧实时显示容量与结果规格；较高纠错等级会减少文字容量。
改变版本、纠错等级或掩码后须重新生成。在数字矩阵中，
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
方形模块的 Version 1/2 / ECC L/M/Q/H / Byte 模式二维码，字符集 ISO-8859-1，掩码 0–7。
可识别 90° 整倍数旋转；不支持镜像、透视、Version 3 及以上、ECI 或其他编码模式。
窗口显示原文、识别模块、格式位恢复、反掩码、码字提取和纠错日志。
可复制原文、保存 UTF-8 文本、导出日志；复制/保存按解码结果保留控制字符与空格。
导入失败会清空旧原文并说明原因；取消文件选择保留当前结果。
解码不会新增生成历史，不修改主窗口输入，也不会自动访问识别出的链接。
单边最多 4096 像素，总像素最多 1600 万，文件最多 32 MiB。

隐私与安全
全部计算在本机完成；程序不连接网络。每次生成（包括失败）都会使用 pandas
在本地 CSV 中保存时间、唯一 ID、输入原文、版本、纠错等级、掩码、选项和结果。
点击「历史与统计」查看记录、保存位置、纠错等级次数和每日成功/失败趋势。
自动选择前失败的请求，未确定的版本/ECC 留空，图表显示 Unresolved；手动请求仍记录所选值。
历史会在重启后保留；清除输入或关闭窗口不会删除历史文件。
历史、编码日志和二维码图片可能包含敏感信息，分享前请检查。
二维码可能指向钓鱼网站。扫码后请先检查链接；本程序不验证链接安全性。

版本范围
本版本不支持 Version 3 及以上、覆盖 Logo 或模糊滤镜。
命令行：python main.py --cli --qr-version auto --ecc auto --mask auto
手动规格：python main.py --text known --qr-version 2 --ecc H
图片解码：python main.py --decode qr.png --decoded-output decoded.txt --log decode_log.txt
""")


class InformationDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr('Information · 使用与数据说明'))
        self.resize(760, 620)
        self.setMinimumSize(520, 400)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(14)
        self.text = QPlainTextEdit()
        self.text.setReadOnly(True)
        self.text.setAccessibleName(tr("Information · 使用说明"))
        self.text.setPlainText(INFORMATION)
        layout.addWidget(self.text)
        buttons = QHBoxLayout()
        buttons.addStretch()
        self.close_button = QPushButton(tr("关闭"))
        self.close_button.clicked.connect(self.reject)
        buttons.addWidget(self.close_button)
        layout.addLayout(buttons)


def choose_export_path(parent, image: bool) -> Path | None:
    """Qt supplies suffix handling and an overwrite confirmation before accepting."""
    dialog = QFileDialog(parent, tr('保存二维码图片') if image else tr('保存编码日志'))
    dialog.setAcceptMode(QFileDialog.AcceptSave)
    dialog.setFileMode(QFileDialog.AnyFile)
    dialog.setNameFilter(tr('PNG 图片 (*.png)') if image else tr('文本日志 (*.txt)'))
    dialog.setDefaultSuffix("png" if image else "txt")
    dialog.selectFile("qr.png" if image else "qr_log.txt")
    if dialog.exec() != QDialog.Accepted:
        return None
    return Path(dialog.selectedFiles()[0])
