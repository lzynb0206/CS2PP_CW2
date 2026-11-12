# QR 工作台 · 版本 1.2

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

应用依赖为 numpy、reedsolo、matplotlib、pandas 和 **PySide6**。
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
5. 点击右上角「历史与统计」，查看持久保存的生成记录、纠错等级次数和每日成功／失败趋势。
6. 「Information」解释输入处理、数据表示、隐私与二维码风险。

支持 1–17 字节 ISO-8859-1 文字，保留空格与换行。规格固定为 Version 1、
ECC L、Byte Mode、Mask 0。无网络请求；每次生成会自动保存使用历史。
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
`--history-file /path/to/history.csv` 可指定历史文件，对 GUI、CLI、演示模式均有效。
`--web`、`--port`、`--open-browser` 已移除。
三个有效样例生成 PNG；希腊字母样例报告编码错误；25 字节样例报告容量错误。
五份指定日志保存在 [demos](demos)。

## 生成历史与统计扩展

GUI、CLI 和五样例演示每次请求都使用 pandas 写入项目目录下的
`data/generation_history.csv`。路径相对于项目固定，不随启动目录改变。
首次请求自动创建文件；关闭再打开会读取历史。`data/` 已被 Git 忽略，实际使用记录不会提交到 GitHub。

每条记录包含带时区时间、UUID、**输入原文**、请求版本、ECC 等级、掩码、
JSON 选项、成功标记、可编码时的输入字节数及失败原因。当前编码器固定为 V1/L/0；
选项记录来源（桌面／CLI／演示）、编码模式和实际渲染设置，CLI 另存用户指定的输出路径。
失败请求同样记录；编辑文字、查看历史、导出文件和清除输入不算新的生成请求。

「历史与统计」提供总请求／成功／失败数量、ECC 请求次数柱状图、按记录时本地日期
分组的成功／失败折线图，以及可选择查看完整内容的历史表格。图表统计全部已保存记录；
折线图展示有请求的日期，横向间隔反映日期距离。点击「刷新记录」可读取另一窗口或 CLI 新增的数据。

写入采用临时文件替换，并用系统文件锁避免两个进程同时改写丢失记录。
写入失败会明确显示“历史未保存”，二维码仍可保存；损坏的历史不会自动覆盖。
可关闭应用、备份原 CSV，再修复或移走损坏文件；下次请求会重新创建历史。
此实现面向课程规模，读取与统计全量 CSV，尚未针对大型历史文件做性能优化。

历史包含完整输入，不属于匿名统计；清除输入不会删除 CSV。
CSV 原样保留文本，包括可能以 `=` 等符号开头的内容，建议在本程序中查看，
如在电子表格软件打开需将文本列按纯文本导入。
只读写文件需要 pandas，图表复用已有 matplotlib；没有新增 QR 生成库。
截图使用临时演示记录，与真实使用历史隔离。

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
    history.py                pandas CSV 读写、校验、写入锁和统计汇总
  gui/
    application.py            QApplication 与主题初始化
    window.py                 窗口布局、菜单和控件
    controller.py             输入、生成、保存、清除等事件
    preview.py                保留白边、按整数模块缩放预览
    dialogs.py                Information 与系统保存对话框
    history.py                历史表格、详情与 matplotlib 统计图
    resources/theme.qss       黑白灰桌面主题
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
    Service --> History[services.history: pandas CSV]
    History --> Analytics[Qt history table and matplotlib charts]
```

`core` 和 `services` 不导入 Qt；界面不实现二维码算法。后续个人扩展可接入
服务层，避免将业务逻辑塞入窗口。本次完成生成历史与使用统计扩展。

## 验证与范围

[验证记录](docs/verification.md) 和 [27 项测试结果](evidence/history-tests.txt)
覆盖核心矩阵、GUI 交互、错误恢复、文件保存与 CLI。
当前截图见 [桌面工作台](evidence/desktop-success.png)。
历史网页版本的证据归档在 [evidence/v1](evidence/v1)，不作为当前 GUI 证据。

`encoder.generate_qr` 仅支持 V1-L/Mask 0。桌面生成在主线程执行，适用于
当前的小规模输入，不提供长任务或批处理。保存错误会提示且保留当前结果。
尚无手机扫码/实验室演示、其他个人扩展、GitLab CI、真实小组/个人反思与提交信息。
GitHub 是开发副本；学校 CSGitLab 提交及课程要求仍需完成。

## 资料与来源

- [作业原文](docs/assignment_original.txt) 与 [基础阶段原文](docs/v1_requirements_original.txt)。
- [Thonky QR Tutorial](https://www.thonky.com/qr-code-tutorial/)：编码规则参考。
- [reedsolo](https://pypi.org/project/reedsolo/)：纠错库接口。
- [pandas CSV I/O](https://pandas.pydata.org/docs/user_guide/io.html)：历史读写与数据整理。
- [Matplotlib Qt embedding](https://matplotlib.org/stable/gallery/user_interfaces/embedding_in_qt_sgskip.html)：原生统计图。
- [Qt for Python](https://doc.qt.io/qtforpython-6/)：原生桌面控件和 QtTest。
- 1.0 的 `known` 参考矩阵来自用户提供 PDF 的第 13 页。
- AI 来源：Codex 生成了基础版及本次重构、文档和验证。未将其表述为学生独立
  完成的作业；原文第 12 页的 AI 使用限制仍适用于最终课程提交。
