# 桌面版 1.1 验证记录

环境：Python 3.13.9；numpy 2.5.4；reedsolo 1.7.0；matplotlib 3.11.2；
PySide6 Essentials 6.12.0。桌面端使用 Qt Widgets，不运行 HTTP 服务。

## 自动化检查

```sh
python -m unittest discover -s tests -v
```

17 项测试分为：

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
最终结果见 [test-results.txt](../evidence/test-results.txt)。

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
个人扩展、学校 GitLab CI 和个人/小组反思不在本次界面重构范围内。

## 黑白灰主题更新

桌面改为白底、黑色主按钮和灰色分隔线，Qt 原生控件调色板同步为灰阶。
8 项现有界面与保存对话框测试通过，结果见
[monochrome-tests.txt](../evidence/monochrome-tests.txt)。
本页的桌面截图已更新为当前主题，检查了成功、错误、Information 与最小窗口状态。
二维码编码和图片内容未修改。
