#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0 OR Commercial
"""Build, strip, self-check, and receipt the OpenEncoder native launcher."""

from __future__ import annotations

import hashlib
import json
import platform
import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE_PATH = ROOT / "src" / "openencoder_launcher.zig"
BUILD_PATH = ROOT / "build.zig"
BIN_PATH = ROOT / "bin" / "openencoder"
PROOF_PATH = ROOT / "docs" / "proofs" / "native_launcher_proof.json"
FORBIDDEN_TERMS = (
    "ori" + "gamold",
    "ioni" + "zer",
    "gravi" + "tas",
    "zk" + "voo",
    "sover" + "eign",
    "/" + "home/" + "justi",
    "/" + "home/",
    "windows" + " gui",
    "win" + "32_raw_device",
    "sp" + "dk",
    "decode_answer" + "|aggregate",
    "support" + " pin",
    "break" + "glass",
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run(command: list[str]) -> tuple[subprocess.CompletedProcess[str], float]:
    started = time.perf_counter()
    completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
    return completed, time.perf_counter() - started


def built_binary() -> Path:
    system = platform.system().lower()
    if system == "linux":
        return ROOT / "zig-out" / "x86_64-linux-gnu" / "openencoder"
    if system == "windows":
        return ROOT / "zig-out" / "x86_64-windows-gnu" / "openencoder.exe"
    if system == "darwin":
        return ROOT / "zig-out" / "aarch64-macos" / "openencoder"
    return ROOT / "zig-out" / "x86_64-linux-gnu" / "openencoder"


def scan_binary(path: Path) -> list[str]:
    text = path.read_bytes().decode("utf-8", errors="ignore").lower()
    return [term for term in FORBIDDEN_TERMS if term in text]


def main() -> int:
    build, build_elapsed = run(["zig", "build"])
    test, test_elapsed = run(["zig", "build", "test"])
    source_binary = built_binary()

    BIN_PATH.parent.mkdir(parents=True, exist_ok=True)
    copied = False
    strip_result = subprocess.CompletedProcess(["strip"], 127, "", "binary not copied")
    if source_binary.exists():
        shutil.copy2(source_binary, BIN_PATH)
        copied = True
        strip_result = subprocess.run(["strip", "--strip-all", str(BIN_PATH)], cwd=ROOT, capture_output=True, text=True, check=False)

    self_check, self_check_elapsed = run([str(BIN_PATH), "--self-check"]) if BIN_PATH.exists() else (
        subprocess.CompletedProcess([str(BIN_PATH), "--self-check"], 127, "", "staged binary not found"),
        0.0,
    )
    file_result = subprocess.run(["file", str(BIN_PATH)], cwd=ROOT, capture_output=True, text=True, check=False) if BIN_PATH.exists() else subprocess.CompletedProcess(["file", str(BIN_PATH)], 127, "", "staged binary not found")
    leakage_findings = scan_binary(BIN_PATH) if BIN_PATH.exists() else ["missing_binary"]

    proof = {
        "schema_version": "openencoder-native-launcher-proof-v1",
        "command": "python3 scripts/prove_native_launcher.py",
        "build_command": "zig build",
        "test_command": "zig build test",
        "strip_command": "strip --strip-all bin/openencoder",
        "platform": platform.platform(),
        "build_returncode": build.returncode,
        "build_elapsed_seconds": round(build_elapsed, 6),
        "test_returncode": test.returncode,
        "test_elapsed_seconds": round(test_elapsed, 6),
        "copied_to_bin": copied,
        "strip_returncode": strip_result.returncode,
        "self_check_returncode": self_check.returncode,
        "self_check_elapsed_seconds": round(self_check_elapsed, 6),
        "file_returncode": file_result.returncode,
        "file_stdout": file_result.stdout.strip().replace(str(ROOT) + "/", ""),
        "binary": str(BIN_PATH.relative_to(ROOT)) if BIN_PATH.exists() else str(BIN_PATH),
        "binary_size_bytes": BIN_PATH.stat().st_size if BIN_PATH.exists() else None,
        "binary_sha256": sha256_file(BIN_PATH) if BIN_PATH.exists() else None,
        "source": str(SOURCE_PATH.relative_to(ROOT)),
        "source_sha256": sha256_file(SOURCE_PATH),
        "build_file_sha256": sha256_file(BUILD_PATH),
        "self_check_stdout": self_check.stdout.splitlines(),
        "self_check_stderr": self_check.stderr.splitlines(),
        "forbidden_language_findings": leakage_findings,
        "claim_boundary": "This proves only the local OpenEncoder native CLI launcher build, self-check, stripping, and string hygiene on this host. It is not an MS MARCO proof.",
    }
    proof["proof_passed"] = (
        build.returncode == 0
        and test.returncode == 0
        and strip_result.returncode == 0
        and self_check.returncode == 0
        and file_result.returncode == 0
        and BIN_PATH.exists()
        and not leakage_findings
    )
    PROOF_PATH.write_text(json.dumps(proof, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(proof, indent=2, sort_keys=True))
    return 0 if proof["proof_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
