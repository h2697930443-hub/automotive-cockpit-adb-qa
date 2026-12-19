# Industrial Automotive Smart Cockpit ADB + uiautomator QA Automation

[English](README.md) | [简体中文](README.zh-CN.md)

> **Sanitization Notice**: Proprietary OEM firmware strings, internal hostnames, and customer vehicle identifiers have been redacted. `src/adb_ui_auditor.py` demonstrates the core Python + ADB + `uiautomator` localization and UI truncation verification workflow built over 3 years of smart cockpit QA engineering (C673 / S07 export platforms).

## 1. Engineering Problem & Architecture

Export automotive infotainment systems (Android Automotive / smart cockpit benches) ship across multiple overseas languages (such as **Danish, Russian, English, and German**) where translated copy is often 30%–60% longer than source strings. Manually inspecting hundreds of screens per language across every firmware build is slow and error-prone.

```mermaid
flowchart LR
    B["Android Automotive Hardware Bench"] -->|"adb shell uiautomator dump"| X["UI Hierarchy XML"]
    B -->|"adb shell screencap -p"| P["Paired Screen Capture PNG"]
    X --> PARSE["XML Node & Bounds Parser (src/adb_ui_auditor.py)"]
    G["Official Localization Glossary CSV (4 Languages)"] --> AUDIT["Copy Mismatch & Truncation Auditor"]
    PARSE --> AUDIT
    AUDIT --> RPT["Structured JSON / Markdown Defect Report + Evidence PNGs"]
```

---

## 2. Step-by-Step Verification Workflow (`src/adb_ui_auditor.py`)

1. **Automated Hierarchy Dump & Screen Capture**: Connects to the target cockpit hardware serial via `adb -s <serial>` and pulls both `/sdcard/window_dump.xml` and `/sdcard/screen_audit.png` atomically for each screen state.
2. **Widget Bounds & Text Extraction**: Parses every visible `<node>` with non-empty `text` and extracts exact pixel bounding boxes `[x1,y1][x2,y2]` via regex.
3. **Glossary Cross-Check (4 Overseas Languages)**: Loads UTF-8 CSV translation tables keyed by Android `resource-id` and flags any `MISMATCH` or untranslated fallback string.
4. **Automated Truncation & Overflow Detection**: Flags ellipsis clipping (`...` / `…`) as well as heuristic bounding-box width overflows (`len(text) * avg_char_px > bounds.width * 1.15`).
5. **Reproducible Defect Export**: Emits structured JSON defect reports paired with exact widget coordinates and screenshots for fast developer triage.

---

## 3. Repository Structure

```text
automotive-cockpit-adb-qa/
├── README.md                  # English documentation
├── README.zh-CN.md            # Chinese documentation
└── src/
    └── adb_ui_auditor.py      # ADB + uiautomator XML parser & 4-language UI auditor
```
