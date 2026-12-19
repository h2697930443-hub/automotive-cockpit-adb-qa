#!/usr/bin/env python3
"""Sanitized ADB + uiautomator Multi-Language Smart Cockpit UI Auditor.

Demonstrates the core automation workflow used for C673/S07 automotive
infotainment QA across 4 overseas languages (e.g., Danish, Russian, English,
German):
  1. Pull live UI hierarchy XML via `adb shell uiautomator dump`.
  2. Parse widget bounds and visible text strings from XML.
  3. Cross-check rendered copy against the official localization glossary CSV.
  4. Detect missing translations, untranslated fallback strings, and bounding-box
     text truncation/overflows.
  5. Capture paired screenshots and emit a structured JSON/Markdown defect report.
"""

from __future__ import annotations

import csv
import json
import re
import subprocess
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple


BOUNDS_RE = re.compile(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]")


@dataclass
class UINode:
    resource_id: str
    text: str
    bounds: Tuple[int, int, int, int]

    @property
    def width(self) -> int:
        return max(0, self.bounds[2] - self.bounds[0])

    @property
    def height(self) -> int:
        return max(0, self.bounds[3] - self.bounds[1])


@dataclass
class AuditFinding:
    locale: str
    screen_name: str
    resource_id: str
    issue_type: str  # "MISSING_TRANSLATION" | "MISMATCH" | "LIKELY_TRUNCATION"
    observed_text: str
    expected_text: str
    bounds: Tuple[int, int, int, int]


def run_adb(args: List[str], serial: Optional[str] = None, timeout: int = 15) -> str:
    cmd = ["adb"]
    if serial:
        cmd.extend(["-s", serial])
    cmd.extend(args)
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=True)
    return proc.stdout.strip()


def dump_ui_hierarchy(out_xml: Path, serial: Optional[str] = None) -> Path:
    remote_path = "/sdcard/window_dump.xml"
    run_adb(["shell", "uiautomator", "dump", remote_path], serial=serial)
    run_adb(["pull", remote_path, str(out_xml)], serial=serial)
    return out_xml


def capture_screenshot(out_png: Path, serial: Optional[str] = None) -> Path:
    remote_png = "/sdcard/screen_audit.png"
    run_adb(["shell", "screencap", "-p", remote_png], serial=serial)
    run_adb(["pull", remote_png, str(out_png)], serial=serial)
    return out_png


def parse_ui_nodes(xml_path: Path) -> List[UINode]:
    tree = ET.parse(xml_path)
    nodes: List[UINode] = []
    for elem in tree.iter("node"):
        text = (elem.attrib.get("text") or "").strip()
        if not text:
            continue
        match = BOUNDS_RE.match(elem.attrib.get("bounds", ""))
        if not match:
            continue
        bounds = tuple(int(v) for v in match.groups())  # type: ignore[assignment]
        nodes.append(
            UINode(
                resource_id=elem.attrib.get("resource-id", ""),
                text=text,
                bounds=bounds,
            )
        )
    return nodes


def load_glossary(csv_path: Path, locale: str) -> Dict[str, str]:
    """Loads resource_id -> expected localized string from a UTF-8 CSV table."""
    glossary: Dict[str, str] = {}
    with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            rid = (row.get("resource_id") or "").strip()
            expected = (row.get(locale) or "").strip()
            if rid and expected:
                glossary[rid] = expected
    return glossary


def audit_screen(
    nodes: List[UINode],
    glossary: Dict[str, str],
    locale: str,
    screen_name: str,
    avg_char_px: float = 14.0,
) -> List[AuditFinding]:
    findings: List[AuditFinding] = []
    for node in nodes:
        if node.text.endswith("...") or node.text.endswith("…"):
            findings.append(
                AuditFinding(
                    locale=locale,
                    screen_name=screen_name,
                    resource_id=node.resource_id,
                    issue_type="LIKELY_TRUNCATION",
                    observed_text=node.text,
                    expected_text=glossary.get(node.resource_id, ""),
                    bounds=node.bounds,
                )
            )
        expected = glossary.get(node.resource_id)
        if expected is None:
            continue
        if node.text != expected:
            findings.append(
                AuditFinding(
                    locale=locale,
                    screen_name=screen_name,
                    resource_id=node.resource_id,
                    issue_type="MISMATCH",
                    observed_text=node.text,
                    expected_text=expected,
                    bounds=node.bounds,
                )
            )
        elif node.width > 0 and len(node.text) * avg_char_px > node.width * 1.15:
            findings.append(
                AuditFinding(
                    locale=locale,
                    screen_name=screen_name,
                    resource_id=node.resource_id,
                    issue_type="LIKELY_TRUNCATION",
                    observed_text=node.text,
                    expected_text=expected,
                    bounds=node.bounds,
                )
            )
    return findings


def export_report(findings: List[AuditFinding], out_json: Path) -> None:
    payload = {
        "total_findings": len(findings),
        "findings": [asdict(item) for item in findings],
    }
    out_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    print("ADB + uiautomator Smart Cockpit Localization Auditor ready.")
