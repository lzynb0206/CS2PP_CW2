# QR 工作台 · 版本 1.1

CS2PP Python Application Group Project 的 PySide6 桌面基础版。
运行程序直接打开窗口；命令行与桌面共用 Version 1-L 编码核心。

## 启动

这台 Mac 上双击 **`启动二维码.command`** 即可。
Windows 使用 **`启动二维码.bat`**（先创建环境）。
PyCharm 将解释器选择为项目 `.venv` 中的 Python，运行根目录 `main.py`。

新电脑使用 **Python 3.13.9**：

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

Windows 创建环境可使用 `py -3.13 -m venv .venv`，随后
`.venv\Scripts\activate`。也支持 `python -m qr_app`。

应用依赖为 numpy、reedsolo、matplotlib 和 **PySide6**。
安装使用 `PySide6-Essentials`，包含本项目需要的 QtCore、QtGui、QtWidgets、
QtTest；Python 导入名称仍是 `PySide6`。Qt 自带的 QSS 样式不需要浏览器。
`requirements.txt` 固定本机验证的版本，安装器会处理这些包自身的依赖。
PySide6 是按用户要求新增的桌面库，课程是否允许仍需确认。
教学实验室的 Anaconda 2025.12-2 环境尚待实际验证。

## 使用

1. 左侧输入文字或短网址，也可载入五个作业指定样例。
2. 点击「生成二维码」，右侧显示二维码，下方显示编码日志和数字矩阵。
3. 点击「保存 PNG」或「导出日志」，通过系统文件对话框选择保存位置。
4. 输入改变时清除旧结果；无效输入保留错误日志，并禁用图片保存。
5. 「Information」解释输入处理、数据表示、隐私与二维码风险。

支持 1–17 字节 ISO-8859-1 文字，保留空格与换行。规格固定为 Version 1、
ECC L、Byte Mode、Mask 0。无网络请求或自动历史存储。
保存的图片和日志可能包含输入内容，分享前请检查；二维码不会验证 URL 安全。
菜单支持生成、保存、关闭和说明；保存使用系统标准快捷键。

## 命令行与测试

```sh
python main.py --cli
python main.py --text known --output output/known.png --log output/known.txt
python main.py --demo
python -m unittest discover -s tests -v
```

`--demo-dir` 可更改样例输出目录；`--version` 显示版本。
`--web`、`--port`、`--open-browser` 已移除。
三个有效样例生成 PNG；希腊字母样例报告编码错误；25 字节样例报告容量错误。
五份指定日志保存在 [demos](demos)。

## 目录与职责

```text
main.py                       启动入口
qr_app/
  app.py                      参数解析：默认桌面，显式 CLI/演示模式
  cli.py                      命令行输入与五个样例导出
  core/
    encoder.py                编码、纠错、矩阵、掩码、格式位与日志
    render.py                 matplotlib 生成带白边的 PNG
  services/
    generation.py             组织生成结果、图片、错误和日志
    files.py                  原子保存图片/日志
  gui/
    application.py            QApplication 与主题初始化
    window.py                 窗口布局、菜单和控件
    controller.py             输入、生成、保存、清除等事件
    preview.py                保留白边、按整数模块缩放预览
    dialogs.py                Information 与系统保存对话框
    resources/theme.qss       桌面工作台主题
```

```mermaid
flowchart LR
    CLI[CLI: text] --> Service[services: generate]
    Window[Qt window: text and actions] --> Controller[Qt controller]
    Controller --> Service
    Service --> Encoder[core.encoder: numpy + reedsolo]
    Encoder --> Matrix[21 x 21 matrix and trace]
    Matrix --> Render[core.render: matplotlib PNG]
    Render --> Preview[Qt image preview]
    Service --> Export[services.files: explicit PNG/log export]
```

`core` 和 `services` 不导入 Qt；界面不实现二维码算法。后续个人扩展可接入
服务层，避免将业务逻辑塞入窗口。当前没有声称完成任何个人扩展。

## 验证与范围

[验证记录](docs/verification.md) 和 [测试结果](evidence/test-results.txt)
覆盖核心矩阵、GUI 交互、错误恢复、文件保存与 CLI。
当前截图见 [桌面工作台](evidence/desktop-success.png)。
历史网页版本的证据归档在 [evidence/v1](evidence/v1)，不作为当前 GUI 证据。

`encoder.generate_qr` 仅支持 V1-L/Mask 0。桌面生成在主线程执行，适用于
当前的小规模输入，不提供长任务或批处理。保存错误会提示且保留当前结果。
尚无手机扫码/实验室演示、个人扩展、GitLab CI、真实小组/个人反思与提交信息。
GitHub 是开发副本；学校 CSGitLab 提交及课程要求仍需完成。

## 资料与来源

- [作业原文](docs/assignment_original.txt) 与 [基础阶段原文](docs/v1_requirements_original.txt)。
- [Thonky QR Tutorial](https://www.thonky.com/qr-code-tutorial/)：编码规则参考。
- [reedsolo](https://pypi.org/project/reedsolo/)：纠错库接口。
- [Qt for Python](https://doc.qt.io/qtforpython-6/)：原生桌面控件和 QtTest。
- 1.0 的 `known` 参考矩阵来自用户提供 PDF 的第 13 页。
- AI 来源：Codex 生成了基础版及本次重构、文档和验证。未将其表述为学生独立
  完成的作业；原文第 12 页的 AI 使用限制仍适用于最终课程提交。
