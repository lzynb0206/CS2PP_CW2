# QR 工作台 · 版本 1.7.1

CS2PP Python Application Group Project 的 PySide6 桌面基础版。
启动时主窗口自动最大化，使用当前屏幕可用区域，保留系统菜单栏和任务栏。
二维码预览与编码详情随窗口扩展；仍可还原窗口、手动缩放和移动到其他显示器。
命令行与桌面共用 Version 1/2、L/M/Q/H 编码核心。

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
2. 版本和纠错默认自动，也可手动选择；容量随设置更新。点击「生成二维码」，右侧显示二维码，下方显示编码日志和数字矩阵。
3. 点击「保存 PNG」或「导出日志」，通过文件对话框选择保存位置。
4. 输入、版本、纠错等级或掩码改变时清除旧结果；无效输入保留错误日志，并禁用图片保存。
5. 点击右上角「历史与统计」，查看持久保存的生成记录、纠错等级次数和每日成功／失败趋势。
6. 「外观与无障碍」调整二维码配色、尺寸、留白、外边框和界面字号；生成后可「放大预览」。
7. 左侧「图片解码…」→「导入图片…」，恢复本项目规格的二维码原文，可复制、保存或查看解码日志。
8. 右上角「English / 中文」按钮实时切换界面语言；菜单、弹窗、状态、错误、历史表头和解码日志同步切换，当前输入、结果与历史数据保持原样。语言设置在本次运行生效，重新启动默认中文。
9. 「Information」解释输入处理、数据表示、隐私与二维码风险。

支持 ISO-8859-1 文字，保留空格与换行。规格为 Version 1/2、ECC L/M/Q/H、Byte Mode；
所选组合容量为 7–32 字节，默认版本和纠错自动，最大 32 字节。掩码默认自动选择，也可手动选 0–7。无网络请求；每次生成会自动保存使用历史。
保存的图片和日志可能包含输入内容，分享前请检查；二维码不会验证 URL 安全。
菜单支持生成、保存、关闭和说明；保存使用系统标准快捷键。文件与颜色选择器使用 Qt 窗口，使英文模式不受操作系统语言影响。
英文模式导出的编码/解码日志使用英文说明；用户原文、文件路径、原始记录和命令行默认输出保持原样。

## 命令行与测试

```sh
python main.py --cli
python main.py --text known --output output/known.png --log output/known.txt
python main.py --text known --mask 3
python main.py --text known --qr-version 2 --ecc H
python main.py --demo --mask auto
python main.py --decode image.png --decoded-output decoded.txt --log decode_log.txt
python -m unittest discover -s tests -v
```

`--demo-dir` 可更改样例输出目录（默认 `output/demos`）；`--version` 显示版本。
`--qr-version auto`（默认）或 `1`/`2`，`--ecc auto`（默认）或 `L`/`M`/`Q`/`H` 可选规格。
`--mask auto`（默认）或 `--mask 0` 至 `--mask 7` 对 GUI、CLI、演示模式均生效。
`--history-file /path/to/history.csv` 可指定历史文件，对 GUI、CLI、演示模式均有效。
`--web`、`--port`、`--open-browser` 已移除。
默认自动规格下四个样例生成 PNG（25 字节样例自动使用 V2-L）；希腊字母样例报告编码错误。
使用 `--demo --qr-version 1 --ecc L --mask 0` 可复现基础阶段三成功/两失败的范围。
[demos](demos) 保留 1.0 的掩码 0 图片和日志参考；本版新生成的日志另含全部掩码评分。

## 生成历史与统计扩展

GUI、CLI 和五样例演示每次请求都使用 pandas 写入项目目录下的
`data/generation_history.csv`。路径相对于项目固定，不随启动目录改变。
首次请求自动创建文件；关闭再打开会读取历史。`data/` 已被 Git 忽略，实际使用记录不会提交到 GitHub。

每条记录包含带时区时间、UUID、**输入原文**、请求版本、ECC 等级、掩码、
JSON 选项、成功标记、可编码时的输入字节数及失败原因。成功记录实际采用的版本、ECC 和掩码；
选项记录来源（桌面／CLI／演示）、编码模式和实际渲染设置，CLI 另存用户指定的输出路径。
失败请求同样记录；尚未完成矩阵生成时掩码留空。自动规格未确定时对应版本/ECC 留空，手动请求保留选定值。JSON 选项保存版本/ECC 的原始请求、最终容量、码字数量、请求掩码、最低罚分掩码和八组评分。旧版 CSV 无需迁移。编辑文字、查看历史、导出文件和清除输入不算新的生成请求。

「历史与统计」提供总请求／成功／失败数量、ECC 请求次数柱状图、按记录时本地日期
分组的成功／失败折线图，以及可选择查看完整内容的历史表格。图表统计全部已保存记录；未确定 ECC 的失败请求单列为 Unresolved；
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

## 外观与无障碍定制

右上角「外观与无障碍」提供 4 种带文字说明的预设：

| 预设 | 配色 | 导出尺寸 | 用途说明 |
|---|---|---|---|
| 黑白高对比度 | 黑 / 白 | 464 × 464 | 优先用于旧设备、低屏幕亮度和一般扫描 |
| 大尺寸 · 宽留白 | 黑 / 白 | 1056 × 1056 | 较大模块和清晰边界；屏幕上可配合放大预览 |
| 浅暖底 · 深灰 | 深灰 / 浅暖色 | 792 × 792 | 提供不同白底观感；舒适度因人而异 |
| 深蓝 · 白底 | 深蓝 / 白 | 696 × 696 | 通过明暗差异区分，不依赖红绿辨色 |

表中为 V1 导出尺寸；V2 在相同外观设置下每边增加 4 个模块，界面按实际规格显示尺寸。

可用原生颜色选择器或 `#RRGGBB` 输入自定义配色；尺寸为每模块 4–64 像素，
留白 4–12 模块。可选边框位于留白之外，并另隔一个空白模块，避免侵占二维码。
模块保持完整方形、定位图案和编码矩阵不变，不提供覆盖 Logo、模糊滤镜或非方形模块。
作业中的 colours / shapes / frames / sizes / filters / logos 是定制示例，本实现选择颜色、尺寸与边框。

反色、同色、亮度对比低于 4.5:1 会禁用应用并显示原因；4.5–7:1、背景偏暗和较小
图片给出具体风险提示。4.5/7 是本程序参考相对亮度作出的保守提示阈值，
**不是 QR 标准的合规阈值，也不保证所有扫码器成功**。打印尺寸、设备、距离和环境仍影响扫描。

「界面大字模式」放大主界面和 Qt 表单文字，日志字号同步增大；控件可键盘导航，
提示有文字说明。放大预览按整数模块缩放，保持边界清晰。导出分辨率不等于屏幕显示大小。
主界面仍保持黑白灰，只有二维码颜色按选项变化。

有生成结果时，设置窗口实时预览当前矩阵；取消不影响原结果；应用外观改动会清除旧结果，
重新点击生成后才记录一次新请求并允许保存。历史记录保存真实颜色、尺寸、留白、边框和大字选项。
设置只在本次运行有效；CLI 与演示模式继续使用默认黑白配色。

没有新增应用依赖。二维码图片扫描验证使用 macOS 系统 Vision，仅为开发验证工具。
详见 [外观设置截图](evidence/appearance-settings.png) 和 [扫码验证记录](evidence/appearance-scan.txt)。

## 八种掩码与最佳选择

左侧「掩码」默认自动；生成时对全部 8 个候选写入各自的格式信息，计算四项罚分，
选总分最小者。同分取较小编号。手动选择仍会计算和报告全部候选，实际输出尊重手动选择。
掩码仅翻转数据/ECC 模块，不翻转功能图案；两份格式位均与最终选择对应。

「掩码评分」标签显示 N1、N2、N3、N4、总分及采用/最低标记；「展开评分」可查看完整表格。
每次生成的编码日志和 pandas 历史都保存选项及评分，改变选择会禁用旧结果保存。

| 评分 | 本程序使用的计算约定 |
|---|---|
| N1 | 横向、纵向同色连续至少 5 格罚 3 分，之后每格加 1 |
| N2 | 每个同色 2 × 2 方块加 3 分，重叠也计算 |
| N3 | 类似定位图案的 1:1:3:1:1 连续段比例，含放大比例；四倍浅色边界满足的方向各加 40，矩阵外视为浅色 |
| N4 | 深色比例处于含端点的 45%–55% 时为 0；向外每扩展 5 个百分点加 10 |

评分使用写入格式位后的完整 21 × 21 或 25 × 25 矩阵；外观颜色、留白和装饰边框不参与四项罚分。
N3 的矩阵外浅色只影响该规则；N1/N2/N4 不把输出留白计入面积。
此处采用 Project Nayuki 的连续段/边界解释，不能把仅搜索矩阵内部 11 位串所得分数混作同一基准。

独立冻结基准 [mask_reference.json](tests/mask_reference.json) 包含 5 种输入 × 8 种掩码的
矩阵和总分，附来源和源码 SHA-256。全部 40 个矩阵/总分与本实现一致，5 个自动选择一致。
参考实现仅在临时目录用于生成基准，未安装到应用；正常测试只读 JSON，应用和测试无需 QR 库。
开发者可从作者官方仓库单独取得参考源码，然后运行
`python -m tools.build_mask_reference /path/to/qrcodegen.py` 复现冻结基准。

`known` 的默认结果为掩码 7、1085 分；`--mask 0` 仍可复现 PDF 示例矩阵及原始 PNG。
最低罚分是图案优化指标，不是对任意扫码设备的成功保证。

## 版本与纠错等级

左侧新增「版本」「纠错」选择，默认自动；手动固定设置会被保留。
自动版本从 V1 开始，容量不足才选 V2；自动 ECC 按作业原文取能容纳输入的**最低等级**，
因此本范围内有效输入选 L，不会自动提升到最高纠错等级。

| 二维码规格 | L | M | Q | H |
|---|---:|---:|---:|---:|
| V1 · 21 × 21 | 17 | 14 | 11 | 7 |
| V2 · 25 × 25 | 32 | 26 | 20 | 14 |

表中为单个 ISO-8859-1 Byte 段的最大字节数。界面实时报告容量，装不下时明确提示；
生成日志和历史记录最终规格。V2 加入 (18,18) 校正图案与 7 个余数位，预览/外观/导出/解码同步适配。
详情见 [版本/ECC 规则与验证](docs/version_ecc.md)。

## 图片反向解码

新增「图片解码」窗口和 `--decode` 命令行入口，自行完成定位、模块采样、格式恢复、
撤销掩码、提取码字、Reed–Solomon 纠错与原文恢复。没有新增依赖或使用 QR 识别库。

支持 PNG/JPEG/BMP 中单个正视的 **Version 1/2 / ECC L/M/Q/H / Byte / ISO-8859-1** 二维码，
覆盖全部八种掩码和四个直角方向。不支持透视、镜像、Version 3 及以上或 ECI 等编码模式。
成功显示原文、规格、纠错数量与日志；失败清除旧结果，说明原因。复制/导出保留原始字符，
导出为 UTF-8；解码不会计入生成历史，也不修改生成界面输入。

详情见 [解码流程、使用与边界](docs/decoding.md)、[实际窗口](evidence/decode-success.png)、
[三码字纠错示例](evidence/decode-corrected.png)。

## 目录与职责

```text
main.py                       启动入口
qr_app/
  app.py                      参数解析：默认桌面，显式 CLI/演示模式
  cli.py                      命令行输入与五个样例导出
  core/
    encoder.py                编码、候选矩阵、格式位与日志
    specification.py          八种规格参数、容量与自动选择规则
    codewords.py              RS 分块、交织和解交织纠错
    masking.py                八种掩码、四项罚分和最低分选择
    detection.py              NumPy 定位图案、网格检测与模块采样
    decoder.py                格式恢复、反掩码、码字纠错与 Byte 解码
    appearance.py             外观参数、预设、亮度对比和校验
    render.py                 matplotlib 生成方形模块、留白与可选外边框 PNG
  services/
    generation.py             组织生成结果、图片、错误和日志
    decoding.py               Qt 图片读取适配、解码结果与错误日志
    files.py                  原子保存图片/日志
    history.py                pandas CSV 读写、校验、写入锁和统计汇总
  gui/
    application.py            QApplication 与主题初始化
    window.py                 窗口布局、菜单和控件
    controller.py             输入、生成、保存、清除等事件
    preview.py                保留白边、按整数模块缩放预览
    dialogs.py                Information 与系统保存对话框
    history.py                历史表格、详情与 matplotlib 统计图
    masks.py                  掩码评分表与完整展开窗口
    decoding.py               图片导入、解码原文、复制和导出窗口
    appearance.py             外观编辑、风险提示和放大预览
    resources/theme.qss       黑白灰桌面主题
```

```mermaid
flowchart LR
    CLI[CLI: text] --> Service[services: generate]
    Window[Qt window: text and actions] --> Controller[Qt controller]
    Controller --> Service
    Service --> Encoder[core.encoder: numpy + reedsolo]
    Encoder --> Matrix[21 x 21 or 25 x 25 matrix and trace]
    Matrix --> Render[core.render: matplotlib PNG]
    Render --> Preview[Qt image preview]
    Service --> Export[services.files: explicit PNG/log export]
    Service --> History[services.history: pandas CSV]
    History --> Analytics[Qt history table and matplotlib charts]
```

`core` 和生成服务不导入 Qt；`services/decoding.py` 使用 QtGui 读取图片像素，
界面不实现二维码算法。已完成生成历史与使用统计、外观与无障碍定制、
八种掩码与最佳选择、图片反向解码、版本/ECC 选择五项扩展。剩余方向为可视化分步讲解。

## 验证与范围

[验证记录](docs/verification.md) 和 [83 项测试结果](evidence/specification-tests.txt)
覆盖核心矩阵、GUI 交互、错误恢复、文件保存与 CLI。
当前截图见 [桌面工作台](evidence/desktop-success.png)。
历史网页版本的证据归档在 [evidence/v1](evidence/v1)，不作为当前 GUI 证据。

`encoder.generate_qr` 支持 V1/V2 和 L/M/Q/H，默认自动版本/ECC/掩码，也可分别手动指定。桌面生成在主线程执行，适用于
当前的小规模输入，不提供长任务或批处理。保存错误会提示且保留当前结果。
尚无手机扫码/实验室演示、其他个人扩展、GitLab CI、真实小组/个人反思与提交信息。
GitHub 是开发副本；学校 CSGitLab 提交及课程要求仍需完成。

## 资料与来源

- [作业原文](docs/assignment_original.txt) 与 [基础阶段原文](docs/v1_requirements_original.txt)。
- [Thonky QR Tutorial](https://www.thonky.com/qr-code-tutorial/)：编码规则参考。
- [Thonky 掩码公式](https://www.thonky.com/qr-code-tutorial/mask-patterns)：八个掩码坐标规则。
- [Project Nayuki](https://www.nayuki.io/page/qr-code-generator-library)：评分边界解释和独立冻结测试基准。
- [reedsolo](https://pypi.org/project/reedsolo/)：纠错库接口。
- [pandas CSV I/O](https://pandas.pydata.org/docs/user_guide/io.html)：历史读写与数据整理。
- [Matplotlib Qt embedding](https://matplotlib.org/stable/gallery/user_interfaces/embedding_in_qt_sgskip.html)：原生统计图。
- [DENSO WAVE 留白说明](https://www.qrcode.com/en/howto/code.html)：四周至少四模块留白。
- [DENSO WAVE 模块尺寸](https://www.qrcode.com/en/howto/cell.html)：设备能力和模块尺寸影响读取。
- [W3C 相对亮度与对比度](https://www.w3.org/WAI/WCAG21/Understanding/contrast-minimum.html)：可读性指标参考，不作为 QR 扫描认证。
- [Qt for Python](https://doc.qt.io/qtforpython-6/)：原生桌面控件和 QtTest。
- 1.0 的 `known` 参考矩阵来自用户提供 PDF 的第 13 页。
- AI 来源：Codex 生成了基础版及本次重构、文档和验证。未将其表述为学生独立
  完成的作业；原文第 12 页的 AI 使用限制仍适用于最终课程提交。

## 中英文切换（1.7）

翻译目录为 `qr_app/locales/en.json`，消息在 `qr_app/i18n.py` 中保留原文和参数，
由 `qr_app/gui/localization.py` 更新已标记的控件。切换不重新编码、不重建窗口、不新增历史。
用户输入、解码内容、CSV 原文与路径不参与翻译；旧历史的已知错误信息只在展示时翻译。
截图中的主界面链接/敏感信息提醒已移除。没有新增第三方依赖。

验证：`tests/test_localization.py` 检查实时切换、输入/选择/结果/历史保持、
窗口与错误翻译、日志导出、原文复制和关闭窗口后的切换；原有回归测试继续覆盖二维码算法。
`tools/capture_localization.py` 使用临时历史与图片，生成 `evidence/language-*.png`。
