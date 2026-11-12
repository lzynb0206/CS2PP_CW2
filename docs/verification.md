# 桌面版 1.3 验证记录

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
  五个样例的日志及图片与 1.0 完全一致。
- `test_desktop.py`：实际 Qt 按钮点击、生成、旧结果失效、无效输入和恢复、
  保留 ISO-8859-1 不换行空格、PNG/日志保存、取消/写入失败、清除、样例和 Information。
- `test_dialogs.py`：Qt 文件对话框默认扩展名与取消。自动化时使用 Qt 的
  非原生对话框，实际应用默认使用系统原生对话框。

GUI 测试使用 Qt 自带 QtTest 和 offscreen 平台，不依赖浏览器或额外测试框架。
保存动作测试只替换路径选择，实际文件写入仍执行；测试文件写入临时目录。
当前完整回归共 37 项，全部通过，结果见 [appearance-tests.txt](../evidence/appearance-tests.txt)。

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
明确属于历史版本。当前回归测试确认五个样例输出与这些历史图片逐字节一致。
外部 Vision 解码工具用于验证，不属于应用中的图片解码扩展。

上述证据不代替手机扫描屏幕、教学实验室电脑上的运行和现场讲解。
PySide6 是用户指定的新界面依赖，尚未据此宣称获得课程批准。
生成历史与使用统计扩展现已实现；其他扩展、学校 GitLab CI 和个人/小组反思仍待完成。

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
当前固定的 V1/L/0 如实记录为请求参数，未宣称实现版本、纠错等级或掩码选择扩展。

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
输入改变后关闭旧放大预览。原有 27 项测试继续通过，默认样例 PNG 与日志仍逐字节相同。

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
