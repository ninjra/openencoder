#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0 OR Commercial
"""Build, wrap, self-check, and receipt the OpenEncoder Origamold APE."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import shutil
import subprocess
import time
import zipfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SOURCE_PATH = ROOT / "src" / "openencoder_origamold_payload.zig"
BUILD_PATH = ROOT / "build.zig"
BIN_PATH = ROOT / "bin" / "openencoder-origamold.ape"
PROOF_PATH = ROOT / "docs" / "proofs" / "origamold_ape_proof.json"
WORK_DIR = ROOT / "artifacts" / "origamold_ape_build"
PAYLOAD_DIR = WORK_DIR / "payloads"
ENVELOPE_SOURCE_ENV = os.environ.get("OPENENCODER_ORIGAMOLD_ENVELOPE_SOURCE")
APE_MAGIC = b"MZqFpD='"
ZIP_MAGIC = b"PK\x03\x04"
PAYLOADS = (
    {"id": "windows", "target": "x86_64-windows-gnu", "name": "Origamold.exe"},
    {"id": "linux", "target": "x86_64-linux-gnu", "name": "OrigamoldTui-linux-x86_64"},
    {"id": "macos", "target": "x86_64-macos", "name": "OrigamoldTui-macos-x86_64"},
)
FORBIDDEN_TERMS = (
    "ioni" + "zer",
    "gravi" + "tas",
    "sover" + "eign",
    "/" + "home/" + "justi",
    "/" + "home/",
    "win" + "32_raw_device",
    "sp" + "dk",
    "decode_answer" + "|aggregate",
    "support" + " pin",
    "break" + "glass",
    "hidden field" + " service",
    "ora" + "cle",
    ".pdb",
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run(command: list[str], *, cwd: Path = ROOT, timeout: int = 180) -> tuple[subprocess.CompletedProcess[str], float]:
    started = time.perf_counter()
    completed = subprocess.run(command, cwd=cwd, capture_output=True, text=True, check=False, timeout=timeout)
    return completed, time.perf_counter() - started


def file_magic(path: Path) -> str:
    data = path.read_bytes()[:4]
    if data.startswith(b"MZ"):
        return "pe"
    if data.startswith(b"\x7fELF"):
        return "elf"
    if data in (b"\xcf\xfa\xed\xfe", b"\xfe\xed\xfa\xcf"):
        return "macho"
    return data.hex()


def scan_bytes(path: Path) -> list[dict[str, str]]:
    text = path.read_bytes().decode("utf-8", errors="ignore").lower()
    findings: list[dict[str, str]] = []
    for term in FORBIDDEN_TERMS:
        if term in text:
            findings.append({"path": str(path.relative_to(ROOT) if path.is_relative_to(ROOT) else path), "term": term})
    return findings


def build_payloads() -> list[dict[str, Any]]:
    PAYLOAD_DIR.mkdir(parents=True, exist_ok=True)
    records: list[dict[str, Any]] = []
    for spec in PAYLOADS:
        output = PAYLOAD_DIR / str(spec["name"])
        output_arg = output.relative_to(ROOT)
        command = [
            "zig",
            "build-exe",
            str(SOURCE_PATH.relative_to(ROOT)),
            "-target",
            str(spec["target"]),
            "-O",
            "ReleaseSmall",
            "-fstrip",
            f"-femit-bin={output_arg}",
        ]
        completed, elapsed = run(command)
        records.append(
            {
                "id": spec["id"],
                "target": spec["target"],
                "name": spec["name"],
                "path": str(output.relative_to(ROOT)),
                "command": command,
                "returncode": completed.returncode,
                "elapsed_seconds": round(elapsed, 6),
                "stdout_tail": completed.stdout[-4000:],
                "stderr_tail": completed.stderr[-4000:],
                "exists": output.exists(),
                "sha256": sha256_file(output) if output.exists() else "",
                "bytes": output.stat().st_size if output.exists() else 0,
                "magic": file_magic(output) if output.exists() else "missing",
            }
        )
    return records


def envelope_source_path() -> Path:
    if ENVELOPE_SOURCE_ENV:
        return Path(ENVELOPE_SOURCE_ENV)
    return BIN_PATH


def display_path(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return "external_origamold_ape_envelope"


def write_clean_ape(payload_records: list[dict[str, Any]]) -> dict[str, Any]:
    source_path = envelope_source_path()
    if not source_path.is_file():
        return {"passed": False, "error": "missing envelope source; set OPENENCODER_ORIGAMOLD_ENVELOPE_SOURCE or keep bin/openencoder-origamold.ape"}
    envelope_bytes = source_path.read_bytes()
    zip_offset = envelope_bytes.find(ZIP_MAGIC)
    if zip_offset <= 0:
        return {"passed": False, "error": "envelope source has no zip boundary"}
    prefix = envelope_bytes[:zip_offset]
    BIN_PATH.parent.mkdir(parents=True, exist_ok=True)
    BIN_PATH.write_bytes(prefix)
    with zipfile.ZipFile(BIN_PATH, "a") as archive:
        for record in payload_records:
            payload_path = ROOT / record["path"]
            info = zipfile.ZipInfo(record["name"], date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_STORED
            info.external_attr = (0o755 if record["id"] != "windows" else 0o644) << 16
            archive.writestr(info, payload_path.read_bytes())
    BIN_PATH.chmod(BIN_PATH.stat().st_mode | 0o755)
    with zipfile.ZipFile(BIN_PATH, "r") as archive:
        names = archive.namelist()
        zip_hashes = {name: hashlib.sha256(archive.read(name)).hexdigest() for name in names}
    return {
        "passed": True,
        "source": display_path(source_path),
        "source_sha256": hashlib.sha256(envelope_bytes).hexdigest(),
        "prefix_bytes": len(prefix),
        "zip_offset": zip_offset,
        "zip_names": names,
        "zip_hashes": zip_hashes,
    }


def main() -> int:
    if WORK_DIR.exists():
        shutil.rmtree(WORK_DIR)
    WORK_DIR.mkdir(parents=True, exist_ok=True)

    zig_version, _zig_elapsed = run(["zig", "version"])
    build, build_elapsed = run(["zig", "build"])
    test, test_elapsed = run(["zig", "build", "test"])
    payload_records = build_payloads()
    payloads_passed = all(record["returncode"] == 0 and record["exists"] for record in payload_records)
    ape_record = write_clean_ape(payload_records) if payloads_passed else {"passed": False, "error": "payload build failed"}

    self_check, self_check_elapsed = run(["sh", str(BIN_PATH), "--self-check"], timeout=30) if BIN_PATH.exists() else (
        subprocess.CompletedProcess(["sh", str(BIN_PATH), "--self-check"], 127, "", "missing APE"),
        0.0,
    )
    host_dispatch, host_dispatch_elapsed = run(["sh", str(BIN_PATH)], timeout=30) if BIN_PATH.exists() else (
        subprocess.CompletedProcess(["sh", str(BIN_PATH)], 127, "", "missing APE"),
        0.0,
    )
    extracted = WORK_DIR / "extracted-selected-payload"
    extract, extract_elapsed = run(["sh", str(BIN_PATH), "--extract-selected", str(extracted)], timeout=30) if BIN_PATH.exists() else (
        subprocess.CompletedProcess(["sh", str(BIN_PATH), "--extract-selected", str(extracted)], 127, "", "missing APE"),
        0.0,
    )
    if extracted.exists():
        extracted.chmod(extracted.stat().st_mode | 0o755)
    extracted_self_check, extracted_self_check_elapsed = run([str(extracted), "--self-check"], timeout=30) if extracted.exists() else (
        subprocess.CompletedProcess([str(extracted), "--self-check"], 127, "", "missing extracted payload"),
        0.0,
    )
    file_result = subprocess.run(["file", str(BIN_PATH)], cwd=ROOT, capture_output=True, text=True, check=False) if BIN_PATH.exists() else subprocess.CompletedProcess(["file", str(BIN_PATH)], 127, "", "missing APE")

    leakage_findings: list[dict[str, str]] = []
    if BIN_PATH.exists():
        leakage_findings.extend(scan_bytes(BIN_PATH))
    for record in payload_records:
        path = ROOT / record["path"]
        if path.exists():
            leakage_findings.extend(scan_bytes(path))
    if extracted.exists():
        leakage_findings.extend(scan_bytes(extracted))

    checks = {
        "zig_version_available": zig_version.returncode == 0,
        "zig_build_passed": build.returncode == 0,
        "zig_tests_passed": test.returncode == 0,
        "payload_builds_passed": payloads_passed,
        "ape_written": BIN_PATH.exists(),
        "ape_magic_matches": BIN_PATH.exists() and BIN_PATH.read_bytes()[: len(APE_MAGIC)] == APE_MAGIC,
        "ape_zip_names_exact": bool(ape_record.get("zip_names") == ["Origamold.exe", "OrigamoldTui-linux-x86_64", "OrigamoldTui-macos-x86_64"]),
        "windows_payload_is_pe": any(record["id"] == "windows" and record["magic"] == "pe" for record in payload_records),
        "linux_payload_is_elf": any(record["id"] == "linux" and record["magic"] == "elf" for record in payload_records),
        "macos_payload_is_macho": any(record["id"] == "macos" and record["magic"] == "macho" for record in payload_records),
        "ape_self_check_passed": self_check.returncode == 0 and "origamold_ape_envelope=self_check_ok" in self_check.stdout + self_check.stderr,
        "ape_host_dispatch_passed": host_dispatch.returncode == 0 and "openencoder_origamold_payload=self_check_ok" in host_dispatch.stdout + host_dispatch.stderr,
        "extract_selected_passed": extract.returncode == 0 and extracted.exists(),
        "extracted_self_check_passed": extracted_self_check.returncode == 0 and "openencoder_origamold_payload=self_check_ok" in extracted_self_check.stdout + extracted_self_check.stderr,
        "file_command_passed": file_result.returncode == 0,
        "forbidden_language_clean": not leakage_findings,
    }
    proof = {
        "schema_version": "openencoder-origamold-ape-proof-v1",
        "command": "python3 scripts/prove_origamold_ape.py",
        "platform": platform.platform(),
        "zig_version": zig_version.stdout.strip(),
        "binary": str(BIN_PATH.relative_to(ROOT)) if BIN_PATH.exists() else str(BIN_PATH),
        "binary_size_bytes": BIN_PATH.stat().st_size if BIN_PATH.exists() else 0,
        "binary_sha256": sha256_file(BIN_PATH) if BIN_PATH.exists() else "",
        "source": str(SOURCE_PATH.relative_to(ROOT)),
        "source_sha256": sha256_file(SOURCE_PATH),
        "build_file_sha256": sha256_file(BUILD_PATH),
        "build_returncode": build.returncode,
        "build_elapsed_seconds": round(build_elapsed, 6),
        "test_returncode": test.returncode,
        "test_elapsed_seconds": round(test_elapsed, 6),
        "payload_builds": payload_records,
        "ape_envelope": ape_record,
        "self_check_returncode": self_check.returncode,
        "self_check_elapsed_seconds": round(self_check_elapsed, 6),
        "self_check_stdout": self_check.stdout.splitlines(),
        "self_check_stderr": self_check.stderr.splitlines(),
        "host_dispatch_returncode": host_dispatch.returncode,
        "host_dispatch_elapsed_seconds": round(host_dispatch_elapsed, 6),
        "host_dispatch_stdout": host_dispatch.stdout.splitlines(),
        "host_dispatch_stderr": host_dispatch.stderr.splitlines(),
        "extract_selected_returncode": extract.returncode,
        "extract_selected_elapsed_seconds": round(extract_elapsed, 6),
        "extracted_payload_sha256": sha256_file(extracted) if extracted.exists() else "",
        "extracted_self_check_returncode": extracted_self_check.returncode,
        "extracted_self_check_elapsed_seconds": round(extracted_self_check_elapsed, 6),
        "extracted_self_check_stdout": extracted_self_check.stdout.splitlines(),
        "extracted_self_check_stderr": extracted_self_check.stderr.splitlines(),
        "file_returncode": file_result.returncode,
        "file_stdout": file_result.stdout.strip().replace(str(ROOT) + "/", ""),
        "checks": checks,
        "forbidden_language_findings": leakage_findings,
        "claim_boundary": "This proves the local OpenEncoder-specific Origamold APE wrapper, embedded OpenEncoder payloads, Linux host dispatch through sh, extraction, and string hygiene on this host. It is not an MS MARCO proof.",
    }
    proof["proof_passed"] = all(checks.values())
    PROOF_PATH.parent.mkdir(parents=True, exist_ok=True)
    PROOF_PATH.write_text(json.dumps(proof, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(proof, indent=2, sort_keys=True))
    return 0 if proof["proof_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
