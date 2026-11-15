# 图片反向解码扩展 · 1.6

本功能对应作业第 5 页的 Challenging reverse-process 选项，读取图片中的像素，
检测模块、提取位并恢复文字。按作业的 group-implemented specification 范围，
支持本项目已实现的 **Version 1/2 / ECC L/M/Q/H / Byte / ISO-8859-1 / 全部八种掩码**。
没有调用二维码生成/识别库，也没有调用 macOS Vision、摄像头或网络服务。
本次实现与文档为 Codex 辅助编写，新增模块及现有文件接入处有相应注释。

## 使用

主窗口左侧「图片解码…」打开独立解码窗口，然后「导入图片…」。文件菜单也可打开，
标准 Open 快捷键在 macOS 为 ⌘O、Windows 为 Ctrl+O。

成功后可查看解码原文、识别出的 21 × 21 或 25 × 25 模块、详细过程日志和纠错信息；
「复制原文」与「保存原文」使用实际解码字符串，保留空格、CR/LF、NBSP、NUL 等字节对应的字符。
文本框对部分控制字符的视觉显示会规范化，因此完整内容也以 repr/hex 记入日志。
导出的文本为 UTF-8，无额外换行；如需比较编码前的字节，使用日志里的 ISO-8859-1 十六进制。

导入失败清除旧原文和矩阵、禁用复制/保存原文，仍可导出部分错误日志。
取消选择不改变当前结果。此窗口不修改主窗口生成输入/结果，不向 pandas 生成历史添加记录，
不自动打开网址。关闭再打开解码窗口保留本次运行的结果。

```sh
python main.py --decode image.png
python main.py --decode image.png --decoded-output decoded.txt --log decode_log.txt
```

CLI 成功返回 0、标准输出仅含原文；识别失败返回 2，原因写入标准错误。
`--log` 可保存成功或失败的过程。`--decoded-output` 仅适用于 `--decode`。
`--history-file` 对解码没有影响，因其不是生成请求。

## 流程及模块职责

| 步骤 | 实现 |
|---|---|
| 图片读取 | `services/decoding.py` 用已有 PySide6 的 QImageReader 读 PNG/JPEG/BMP；检查尺寸，透明像素合成白底，计算灰度 |
| 二值化与定位 | `core/detection.py` 用灰度范围中点阈值分离明暗；搜索横向 1:1:3:1:1 连续段，纵向交叉检查，再验证完整 7 × 7 定位图案 |
| 网格恢复 | 三个定位中心推算模块间距、边界和版本；采样模块中心附近九点投票；检查固定图案并规范化 0°/90°/180°/270° 方向 |
| 格式恢复 | `core/decoder.py` 读取两份 15 位格式信息，分别与 32 种有效 BCH 格式码比较；每份最多恢复 3 位，两个有效结果相互矛盾时拒绝 |
| 撤销掩码 | 只对数据/ECC 单元再次 XOR 对应掩码，功能图案不变 |
| 码字提取 | 按两列之字形逆序读位；V1 为 26 码字，V2 为 44 码字和 7 个余数位，再按规格分离数据/ECC |
| 纠错 | 按规格解交织/分块，复用已有 reedsolo，GF(256)、0x11D、generator=2、fcr=0；报告修复的码字位置，再检查纠错码 |
| 恢复原文 | 读取 Byte 段及 8 位长度、检查容量、终止/补齐/EC-11 填充，按 ISO-8859-1 解码；也接受多个连续 Byte 段 |
| 交互 | `gui/decoding.py` 提供纯文本结果、状态、日志、模块、原图预览与显式复制/导出 |

图像读取使用 Qt，但 Qt 不负责二维码识别。核心算法只依赖 numpy 和已有 reedsolo。
解码器复用编码器的规格常量、功能图案和遍历规则；独立来源的矩阵用来避免仅做自编码/自解码循环测试。
原有 `requirements.txt` 没有改动。

## 支持边界

- 单个、正视、深色方形模块和浅色背景的 QR；支持直角旋转、不同尺寸、不同边距和非正方形画布。
- 标准黑白图是要求范围；现有四种高对比预设、有/无边框和透明白底输入也通过测试。
- 文件最多 32 MiB；每边 21–4096 像素；总像素最多 1600 万。优先使用清晰 PNG；JPEG 的压缩损伤可能造成失败。
- 不实现透视矫正、任意角度倾斜、镜像、反色、Logo 遮挡、多个二维码的选择、模糊相机照片识别。
- Version 3 及以上、Numeric/Alphanumeric/Kanji/ECI 等编码不属于当前支持范围，会报错；不猜测无 ECI 数据的 UTF-8 字符集。
- 定位/时序等固定图案须完整。每块最多修复 floor(ECC码字数/2) 个未知错误码字；当前八种规格为 3–14 个，不等于随意遮盖某个面积。
- 超出纠错能力的部分损坏可检测并拒绝，但 Reed–Solomon 不能保证识别所有超界损坏；纠错不是内容真实性验证。
- 当前有界图片同步处理，未实现批量导入或后台任务；没有声称达到通用手机扫码器的适用范围。

## 验证

1.5 新增 20 项测试，1.6 随版本/ECC 扩展增加跨规格回归，见 `tests/test_decoder.py` 和 `tests/test_decode_desktop.py`：

- 独立的 5 段文字 × 8 种掩码，每个再按四个直角方向读取，共 **160 次图片解码**。
- 10 个独立边界向量：控制字符、多 Byte 段、V2 和 M/Q/H 可解码；V3、数字、字母数字、ECI 仍明确拒绝。
- 1/2/3 个错误码字恢复；指定 4 码字损坏的失败样本；两份格式各 3 位损伤恢复、单份不可恢复回退及矛盾拒绝。
- 自洽 RS 码但错误的长度/终止/填充、空白/损坏文件、随机噪声、镜像/反色、多码、尺寸限制。
- PNG/JPEG/BMP、透明底、非方画布、不同比例、四预设/边框，以及最大允许的应用导出尺寸。
- 实际 Qt 按钮导入、复制/保存的控制字符完整性、取消、保存失败、旧结果清除与恢复、窗口复用、CLI 和生成历史隔离。

正常测试仅读取冻结 JSON，不需要下载或安装参考 QR 库：

```sh
python -m unittest discover -s tests -v
python -m tools.capture_decode
```

`tests/mask_reference.json` 来自前次独立掩码验证；`tests/decode_reference.json` 边界向量。另有 specification_reference.json 的 128 个矩阵，按四个方向读取共 512 次，覆盖八种版本/ECC 组合。
两者记录 Project Nayuki 官方源码 URL 和 SHA-256。开发者可单独取得参考源码后用
`python -m tools.build_decode_reference /path/to/qrcodegen.py` 重建新增 JSON；参考实现不随应用分发。
实际窗口截图和示例文件见 `evidence/decode-*`；截图导入使用临时目录，不接触真实历史。

## 实现参考

- [ZXing FormatInformation](https://github.com/zxing/zxing/blob/master/core/src/main/java/com/google/zxing/qrcode/decoder/FormatInformation.java)：格式信息的 Hamming 距离容错思路；未调用或移植该库。
- [ZXing DecodedBitStreamParser](https://github.com/zxing/zxing/blob/master/core/src/main/java/com/google/zxing/qrcode/decoder/DecodedBitStreamParser.java)：编码模式、长度字段与 ECI 范围核对。
- [reedsolo 作者文档](https://github.com/tomerfiliba-org/reedsolomon)：decode 返回值、错误位置和超界纠错限制。
- [Qt QImageReader](https://doc.qt.io/qtforpython-6/PySide6/QtGui/QImageReader.html)：格式读取和尺寸查询。
- [Project Nayuki](https://github.com/nayuki/QR-Code-generator/blob/master/python/qrcodegen.py)：仅用于开发阶段生成独立测试向量。
