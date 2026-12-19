# 车载智能座舱 ADB + uiautomator 多语种自动化 QA 测试框架

[English](README.md) | [简体中文](README.zh-CN.md)

> **脱敏说明**：本仓库已隐去车企内部固件文案、内部测试机域名与实车标识。`src/adb_ui_auditor.py` 完整还原了 3 年车载智能座舱测试（C673 / S07 海外出口平台）中基于 Python + ADB + `uiautomator` 的多语种 UI 自动化核验核心逻辑。

## 1. 工程痛点与系统架构

出海智能座舱（Android Automotive 车机台架）需要同步适配**丹麦语、俄语、英语、德语等海外四国语言**，外语译文普遍比中文长 30%–60%。每个固件版本靠人工逐页核对翻译漏翻、错翻与截断溢出耗时巨大且极易漏测。

```mermaid
flowchart LR
    B["车载 Android 座舱硬件台架"] -->|"adb shell uiautomator dump"| X["UI 控件树 XML"]
    B -->|"adb shell screencap -p"| P["同帧屏幕截图 PNG"]
    X --> PARSE["XML 控件与坐标解析器 (src/adb_ui_auditor.py)"]
    G["官方四国本地化翻译表 CSV"] --> AUDIT["错漏翻与文本截断自动核验引擎"]
    PARSE --> AUDIT
    AUDIT --> RPT["结构化 JSON 缺陷报告 + 截图证据包"]
```

---

## 2. 核心实现步骤拆解（`src/adb_ui_auditor.py`）

1. **自动化拉取控件树与同帧截图**：通过 `adb -s <serial>` 连接车机台架，成对拉取 `/sdcard/window_dump.xml` 与 `/sdcard/screen_audit.png`，确保缺陷与视觉证据一一对应。
2. **控件坐标与文本提取**：解析全部含可见文案的 `<node>`，正则提取精确像素边界 `[x1,y1][x2,y2]` 并计算控件可用宽高。
3. **四国翻译表自动比对**：加载 UTF-8 翻译对照表 CSV，按 `resource-id` 精准比对实机渲染文案与预期译文，自动定位 `MISMATCH` 与未翻译回退文案。
4. **文本截断与越界检测**：同时捕获省略号截断（`...` / `…`）与基于控件宽度的字符溢出预警（`len(text) * avg_char_px > bounds.width * 1.15`）。
5. **可复现缺陷导出**：输出带控件 ID、像素坐标、实测/预期文案的结构化 JSON 报告，极大缩短研发定位周期。

---

## 3. 仓库目录结构

```text
automotive-cockpit-adb-qa/
├── README.md                  # 英文文档
├── README.zh-CN.md            # 中文文档
└── src/
    └── adb_ui_auditor.py      # ADB + uiautomator XML 解析与多语种核验脚本
```
