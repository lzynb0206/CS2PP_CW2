# Version 1/2 与 L/M/Q/H 扩展 · 1.6

本项对应作业第 4 页的版本/ECC 扩展。核心参数与选择策略位于独立模块
`qr_app/core/specification.py`，分块、交织和逆向纠错位于 `core/codewords.py`。
编码、解码、外观、历史、GUI 与 CLI 接入处由 Codex 辅助实现。没有增加应用依赖。

## 容量和纠错参数

| 规格 | 模块 | Byte 最大字节数 | 数据码字 | ECC 码字 | 块数 | 每块最多纠正的未知错误码字 |
|---|---|---:|---:|---:|---:|---:|
| V1-L | 21×21 | 17 | 19 | 7 | 1 | 3 |
| V1-M | 21×21 | 14 | 16 | 10 | 1 | 5 |
| V1-Q | 21×21 | 11 | 13 | 13 | 1 | 6 |
| V1-H | 21×21 | 7 | 9 | 17 | 1 | 8 |
| V2-L | 25×25 | 32 | 34 | 10 | 1 | 5 |
| V2-M | 25×25 | 26 | 28 | 16 | 1 | 8 |
| V2-Q | 25×25 | 20 | 22 | 22 | 1 | 11 |
| V2-H | 25×25 | 14 | 16 | 28 | 1 | 14 |

这里的版本是 QR 规格，与软件版本 1.6 无关。纠错能力以码字为单位，不能当成任意面积的遮挡保证。
**这八种规格全部为单个 RS 块**；V2-Q 和 V2-H 不能错误地拆成两个块。
交织模块按规格的块列表执行；当前单块时交织序列自然等于数据码字后接 ECC。
Byte 模式使用 4 位模式和 8 位字节数，容量为 floor((数据码字×8−12)/8)。

## 默认与手动策略

版本默认自动：按 V1、V2 顺序找能放下输入的最小版本。
纠错默认自动：按 L、M、Q、H 顺序找能放下输入的**最低纠错等级**，与作业原文一致。
同一版本下 L 的容量最大，因此有效自动 ECC 请求都会取 L；没有加入自动升级至最高 ECC 的行为。

手动指定某一项时，该项固定，只有另一自动项可选择。例如：

- 默认：17 字节 → V1-L；18–32 字节 → V2-L；33 字节 → 容量错误。
- ECC 手动 H、版本自动：7 字节 → V1-H；8–14 字节 → V2-H；15 字节 → 容量错误。
- 版本手动 V1、ECC 自动：18 字节会报错，不能擅自升至 V2。
- 两项都手动：严格检查该组合容量，即使其他组合能放下也不自动覆盖。

左侧容量随文字和设置实时更新，并说明当前规格、自动升到 V2 或容量不足。
较高纠错等级提示文字容量减少。切换版本/ECC 清除旧结果和评分，关闭旧放大预览；
下一次生成成功才允许保存。清除内容保留选择，不新增生成历史。

```sh
python main.py --text known --qr-version 2 --ecc H
python main.py --text 'abcdefghijklmnopqrstuvwxyz' --qr-version auto --ecc auto
python main.py --gui --qr-version 2 --ecc Q --mask 4
```

`--version` 仍显示软件版本，`--qr-version` 才选择二维码规格。
默认五个样例现在四成功、一失败（希腊字母不支持）；25 字节样例会自动使用 V2-L。
`--demo --qr-version 1 --ecc L --mask 0` 保留基础阶段的三成功/两失败验证范围。

## 底层与功能整合

- 动态矩阵尺寸、右上/左下定位图案、格式位第二副本、时序图案和深色模块坐标。
- V2 在零起始坐标 (18,18) 添加 5×5 校正图案；44 码字后追加 7 个 0 余数位，再一起应用数据掩码。
- 数据填充、ECC 数量和 RS 参数跟随规格。八个掩码仍全部评估，分别写入实际 ECC/掩码格式位后评分。
- 日志记录请求、允许容量、最终规格、剩余容量、块数据/ECC、交织流、余数位、矩阵和评分。
- PNG、主预览、放大预览、外观预览及尺寸说明均按实际 21/25 模块计算，留白/边框保持完整。
- 图片解码支持同样的八种规格：识别尺寸和格式、撤销掩码、检查余数位、解交织/纠错、恢复原文。
- pandas 成功记录最终版本/ECC；生成矩阵后渲染失败也保留实际规格。自动选择前失败的未确定字段留空，手动选项仍保留。JSON 另存原始请求和成功时的容量/码字信息。
- 图表将未确定 ECC 的失败请求列为 Unresolved；旧 CSV 无需迁移，不改写历史旧值。

## 验证证据

新增 15 项测试：`tests/test_specification.py` 与 `tests/test_specification_desktop.py`。
完整回归共 83 项，见 [运行结果](../evidence/specification-tests.txt)。

`tests/specification_reference.json` 来自单独取得的 Project Nayuki 官方源码，附 SHA-256。
参考代码不随项目分发/安装，普通测试只读冻结文件。覆盖 8 种规格 × 2 种输入
（known 和含控制字符/Latin-1 的满容量输入）× 8 个掩码，共 **128 个独立矩阵和总分**，
以及 16 个自动掩码；全部与本编码器逐格一致。对应图片按四个方向解码，共 **512 次**恢复正确。

额外验证包括八组容量边界+1、自动/手动策略、V2 校正图案/余数位/格式位、
每种规格的纠错上限样本、实际 Qt 选择/失效/容量错误/恢复、V2 外观和导出、CLI 参数、
自动长样例、历史准确性及未确定请求统计。

原生窗口证据由 `python -m tools.capture_specification` 生成：
自动升 V2、手动 V2-H、容量不足、解码 V2-H 和真实八种规格的统计图。
独立系统扫描用 `swift tools/verify_appearance.swift evidence/specification-scan` 验证八种 known PNG。
这些测试不代替真实手机、打印、实验室或现场演示。

## 资料

- [作业原文](assignment_original.txt)：默认 lowest level of error correction that can fit 的要求。
- [DENSO WAVE 版本与容量](https://www.qrcode.com/en/about/version.html)：版本、尺寸和容量关系。
- [DENSO WAVE 纠错说明](https://www.qrcode.com/en/about/error_correction.html)：码字层面的纠错与容量取舍。
- [Project Nayuki 官方实现](https://github.com/nayuki/QR-Code-generator/blob/master/python/qrcodegen.py)：规格表和独立基准来源。
