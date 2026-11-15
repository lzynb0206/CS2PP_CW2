# 桌面版 1.6 验证记录

环境：Python 3.13.9；numpy 2.5.4；reedsolo 1.7.0；matplotlib 3.11.2；
PySide6 Essentials 6.12.0；pandas 3.0.6。桌面端使用 Qt Widgets，不运行 HTTP 服务。

## 自动化检查

```sh
python -m unittest discover -s tests -v
```

原有 17 项回归测试涵盖：

- `test_qr.py`：PDF 参考矩阵逐格比对、有效载荷恢复、边界与错误日志、
  格式位、PNG 像素和四模块白边。
- `test_services.py`：成功/失败导出、原子写入失败时保留旧文件、CLI 返回码、
  手动掩码 0 的有效样例图片与 1.0 完全一致；新日志额外报告掩码评分。
- `test_desktop.py`：实际 Qt 按钮点击、生成、旧结果失效、无效输入和恢复、
  保留 ISO-8859-1 不换行空格、PNG/日志保存、取消/写入失败、清除、样例和 Information。
- `test_dialogs.py`：Qt 文件对话框默认扩展名与取消。自动化时使用 Qt 的
  非原生对话框，实际应用默认使用系统原生对话框。

GUI 测试使用 Qt 自带 QtTest 和 offscreen 平台，不依赖浏览器或额外测试框架。
保存动作测试只替换路径选择，实际文件写入仍执行；测试文件写入临时目录。
当前完整回归共 83 项，全部通过，结果见 [specification-tests.txt](../evidence/specification-tests.txt)。

## 界面证据

使用 `python -m tools.capture_desktop` 生成以下当前版本证据：

- [桌面工作台](../evidence/desktop-success.png)
- [数字矩阵](../evidence/desktop-matrix.png)
- [Information 对话框](../evidence/desktop-information.png)
- [无效输入与部分日志](../evidence/desktop-error.png)
- [最小窗口布局](../evidence/desktop-compact.png)
- [实际预览控件截图](../evidence/desktop-preview.png)

macOS Vision 已将实际桌面预览控件的截图解码回 `known`，结果见
[desktop-scan.txt](../evidence/desktop-scan.txt)。可选复现命令：
`swift tools/verify_preview.swift evidence/desktop-preview.png`。
该工具使用系统框架，Python 应用不依赖 Swift 或 Vision。

## 历史与实际限制

1.0 的浏览器、CLI 和 macOS Vision 解码记录移至 [evidence/v1](../evidence/v1)，
明确属于历史版本。当前回归测试确认手动掩码 0 的有效样例 PNG 与历史图片逐字节一致。
外部 Vision 工具仍只用于验证；1.5 的应用图片解码使用独立 NumPy 算法和已有 reedsolo。

上述证据不代替手机扫描屏幕、教学实验室电脑上的运行和现场讲解。
PySide6 是用户指定的新界面依赖，尚未据此宣称获得课程批准。
目前完成历史统计、外观无障碍、八掩码、图片解码、版本/ECC 五项扩展；分步演示、学校 GitLab CI 和个人/小组反思仍待完成。

## 黑白灰主题更新

桌面改为白底、黑色主按钮和灰色分隔线，Qt 原生控件调色板同步为灰阶。
8 项现有界面与保存对话框测试通过，结果见
[monochrome-tests.txt](../evidence/monochrome-tests.txt)。
本页的桌面截图已更新为当前主题，检查了成功、错误、Information 与最小窗口状态。
二维码编码和图片内容未修改。


## 生成历史与统计扩展

作业原文第 5 页要求的字段全部由 `services/history.py` 保存：timestamp、unique ID、
text content、version、error correction level、mask pattern、user-selected options、
generation success。另存输入字节数和失败原因；不支持 ISO-8859-1 的输入没有字节数。
1.2/1.3 的 V1/L/0 记录保持原样。1.4 记录实际最终掩码，生成矩阵前失败则留空；版本和纠错等级仍固定。

新增测试覆盖：

- pandas CSV 重读后原文一致（空字符串、NA、前导零、逗号、引号、换行、Unicode、NUL）。
- 请求 ID 唯一、带时区时间、成功和失败都记录；渲染失败同样计入。
- 原子替换失败保留原文件；锁冲突明确报错；损坏文件不被覆盖。
- 多日期和不同 ECC 的聚合结果及空历史；人工构造多 ECC 测试数据不代表生成器支持选择。
- GUI 窗口关闭重建后读取历史、柱状图和折线图数值、实时刷新、明细和错误恢复。
- CLI、演示请求使用同一持久化服务；原有五个样例 PNG 与编码日志保持一致。

运行 `python -m tools.capture_history` 生成真实 Qt 控件截图，临时写入 8 条演示请求
（6 成功、2 失败），关闭窗口重建后读取，并检查空状态、图表和记录明细。
所有截图演示数据均位于临时目录，测试不使用真实 `data/` 历史。
图表的英文标题配中文说明，避免缺失中文绘图字体影响跨平台显示。

- [统计图](../evidence/history-statistics.png)
- [历史明细](../evidence/history-records.png)
- [空历史](../evidence/history-empty.png)

本次只在 macOS 本机验证；Windows 文件锁分支和教学实验室环境未实测。


## 外观与无障碍扩展

新增 `test_appearance.py` 和 `test_appearance_desktop.py` 共 10 项测试，覆盖
颜色/尺寸校验、反色/低对比度拦截、各预设及边框的每个像素和模块、透明度、
失败/成功请求的真实外观记录、设置取消与应用、保存结果、大字和键盘焦点、
输入改变后关闭旧放大预览。在 1.3 中原有 27 项测试通过，默认样例 PNG 与日志仍逐字节相同。1.4 默认掩码改为自动，并保留手动 0 的图片兼容检查。

界面与图像样本由 `python -m tools.capture_appearance` 生成，全部使用临时输入 known：

- [外观设置和实时预览](../evidence/appearance-settings.png)
- [低对比度警告](../evidence/appearance-warning.png)
- [大字模式最小窗口](../evidence/appearance-large-text.png)
- [放大预览](../evidence/appearance-large-preview.png)

`swift tools/verify_appearance.swift evidence/appearance-scan` 使用独立 macOS Vision
解码四种预设 × 有/无边框 × 原图/降亮度灰度缩小图，共 16 个导出样本，另测
实际 Qt 放大预览截图。降级图将 RGB 转灰度、像素值乘 0.55、宽高各减半。
该模拟不等同真实低亮度屏幕、色觉缺陷或旧硬件验证；没有据此宣称通用扫描保证。
实际结果见 [appearance-scan.txt](../evidence/appearance-scan.txt)。

保留至少四模块静区、完整方形模块、不透明深前景/浅背景。亮度对比阈值属于
本程序策略，参考 W3C 可读性公式，不能替代 QR 标准符合性测试。
大字、键盘导航和最小窗口布局已检查；未做屏幕阅读器或真实视障用户测试。


## 八种掩码与四项评分扩展

新增 11 项检查，验证八种公式的手算真值表、功能区保护和二次 XOR 恢复、N1 长连续段、
N2 重叠方块、N3 放大比例/两侧与矩阵边界、N4 整数边界、同分取小编号。
对每种掩码读取两份格式位并反掩码还原原文；检查手动选择、自动选择、UI 评分、
展开窗口、旧结果失效、CLI 参数、CSV 实际掩码和评分、旧历史兼容。

Project Nayuki 官方仓库参考源码通过 GitHub 内容 API 读取到临时目录，
冻结文件记录源码 SHA-256。应用代码未导入参考实现，测试无需联网/安装参考库。
5 条独立输入 × 8 种掩码的 40 个最终矩阵及总分全部一致，自动选择结果也一致。
N3 使用连续段比例与矩阵外浅色解释；评分候选含对应格式位，未用简化 11 位子串近似。

运行 `python -m tools.capture_masks`，再运行
`swift tools/verify_appearance.swift evidence/mask-scan` 检查已生成的 known 图片。
样本包含 8 种掩码 × 黑白/浅暖底带边框、自动结果及 2 张实际 Qt 预览截图。
截图和验证使用临时历史，不会写入真实使用记录。

- [自动选择](../evidence/mask-automatic.png)
- [手动选择](../evidence/mask-manual.png)
- [完整评分表](../evidence/mask-scores.png)
- [扫码结果](../evidence/mask-scan.txt)

本次仍未增加版本/纠错等级选择；扫码验证是系统软件解码，不能代替现场目标硬件试扫。


## 图片反向解码扩展

1.5 新增 20 项测试，当时全量回归 68 项通过；[解码实现与测试范围](decoding.md) 记录细节。
原有 40 个独立矩阵分别以四个直角方向栅格化，160 次图片解码全部恢复原文及掩码。
1.5 的 9 个边界向量在 1.6 增至 10 个：新增 V3 拒绝；V2 和其他 ECC 随规格扩展改为成功。
测试同时覆盖真实图片 I/O、BCH/RS 修复、无效输入、CLI、Qt 导入/复制/保存/取消/错误恢复。

使用 `python -m tools.capture_decode` 生成原生 Qt 图片解码证据：

- [解码原文](../evidence/decode-success.png)
- [三码字纠错](../evidence/decode-corrected.png)
- [解码日志](../evidence/decode-trace.png)
- [不支持 V3 的提示](../evidence/decode-unsupported.png)
- [最小窗口](../evidence/decode-compact.png)
- [复现用图片](../evidence/decode-samples)

该扩展实现限定规格的图片反向流程；不将它描述成通用相机/透视二维码扫描器。
原有 macOS Vision 证据继续作为外部生成验证。没有新增应用依赖，真实历史没有被测试写入。


## 版本与纠错等级扩展

1.6 新增 15 项测试，完整回归 83 项通过。参数与行为详见 [版本/ECC 说明](version_ecc.md)。
八种版本/ECC 组合各使用 known 与含 Latin-1/控制字符的满容量输入，再分别生成八个掩码，
128 个矩阵及总分、16 个自动选择与独立 Project Nayuki 基准一致。
对应图片四方向共 512 次解码全部成功，且每种组合均验证其 RS 纠错上限样本。

V2 辅助定位图案、7 个余数位、不同格式位坐标和容量+1 边界均有检查。
原来固定 V1-L 的基础阶段失败测试改为显式指定 V1-L；默认 25 字节样例现在成功生成 V2-L。
历史成功记录真实规格；自动选择前失败的未定字段为空并计入 Unresolved，旧 CSV 可继续读取。

`python -m tools.capture_specification` 检查原生 Qt 选择、自动升级、容量失败、V2 外观与解码，
用临时历史记录 12 次请求（10 成功、2 失败），图表数据为 L=3/M=2/Q=2/H=4/Unresolved=1。

- [自动使用 V2](../evidence/specification-auto-v2.png)
- [手动 V2-H](../evidence/specification-manual-v2h.png)
- [容量不足](../evidence/specification-capacity-error.png)
- [V2 外观尺寸](../evidence/specification-appearance.png)
- [解码 V2-H](../evidence/specification-decode-v2h.png)
- [混合规格统计](../evidence/specification-history.png)
- [完整测试结果](../evidence/specification-tests.txt)
- [独立系统扫描结果](../evidence/specification-scan.txt)

所有新增规格均由独立 macOS Vision 从 PNG 恢复 known（8/8）。应用不依赖此系统扫描工具。
这项完成后，六个功能扩展方向已实现五个，尚未实现可视化分步讲解；学校提交材料仍单独跟进。
