#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0 OR Commercial
"""Fail closed on private paths, contacts, and internal-only terms in release files."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT_SUFFIXES = {".json", ".md", ".py", ".zig", ".toml", ".yml", ".yaml", ".txt", ".cfg", ".ini"}
TEXT_NAMES = {"LICENSE", "LICENSE-COMMERCIAL", "CHANGELOG", "CONTRIBUTING", "SECURITY"}
BINARY_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
BINARY_PATHS = {"bin/openencoder-origamold.ape"}
PRIVATE_TERMS = [
    "/home/" + "jus" + "ti",
    "Users\\" + "jus" + "ti",
    "wsl." + "local" + "host",
    "00301-" + "Ram",
    "PCT " + "Request",
    "signed_" + "asfiled",
    "patent-attorney-" + "freeze",
    "encoder-patent-attorney-" + "freeze",
    "open" + "gravi" + "tas",
    "ioni" + "zer",
    "gravi" + "tas",
    "zk" + "voo",
    "ll" + "m-",
    "Q" + "wen",
    "Har" + "rier",
    "127.0." + "0.1",
    "local" + "host",
    "win" + "32",
    "windows " + "gui",
]
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
ALLOWED_BINARY_EMAILS = {"millert" + "@openbsd.org", "H@t" + ".IIEA"}


def git_files() -> list[Path]:
    completed = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return [ROOT / line for line in completed.stdout.splitlines() if line.strip()]


def is_binary_release_artifact(path: Path) -> bool:
    try:
        rel = path.relative_to(ROOT).as_posix()
    except ValueError:
        return False
    return rel in BINARY_PATHS or path.suffix.lower() in BINARY_SUFFIXES


def should_scan(path: Path) -> bool:
    if ".git" in path.parts:
        return False
    if path.suffix in TEXT_SUFFIXES or path.name in TEXT_NAMES:
        return True
    return is_binary_release_artifact(path)


def scan_text(path: Path, text: str) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    terms = PRIVATE_TERMS
    if is_binary_release_artifact(path):
        # Compilers and standard libraries may embed generic networking strings;
        # binary release gates focus on project/private identifiers and paths.
        terms = [term for term in PRIVATE_TERMS if term not in {"127.0." + "0.1", "local" + "host", "win" + "32"}]
    for term in terms:
        if term in text:
            findings.append({"path": str(path.relative_to(ROOT)), "pattern": term})
    emails = set(EMAIL_RE.findall(text))
    if is_binary_release_artifact(path):
        emails = emails - ALLOWED_BINARY_EMAILS
    if emails:
        findings.append({"path": str(path.relative_to(ROOT)), "pattern": "email_address"})
    return findings


def main() -> int:
    findings: list[dict[str, str]] = []
    scanned = 0
    for path in git_files():
        if not path.is_file() or not should_scan(path):
            continue
        scanned += 1
        raw = path.read_bytes()
        text = raw.decode("utf-8", errors="ignore")
        findings.extend(scan_text(path, text))
    payload = {
        "schema_version": "openencoder-release-privacy-scan-v1",
        "scanned_file_count": scanned,
        "finding_count": len(findings),
        "findings": findings,
        "passed": not findings,
    }
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0 if not findings else 1


if __name__ == "__main__":
    raise SystemExit(main())
