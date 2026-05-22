#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0 OR Commercial
"""Build and self-check the OpenEncoder Origamold launcher."""

from __future__ import annotations

import hashlib
import json
import platform
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROOF_PATH = ROOT / "docs" / "proofs" / "origamold_release_proof.json"
FORBIDDEN_TERMS = ("ioni" + "zer", "gravi" + "tas", "zk" + "voo", "win" + "32", "windows " + "gui")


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
        return ROOT / "zig-out" / "x86_64-linux-gnu" / "openencoder-origamold"
    if system == "windows":
        return ROOT / "zig-out" / "x86_64-windows-gnu" / "openencoder-origamold.exe"
    if system == "darwin":
        return ROOT / "zig-out" / "aarch64-macos" / "openencoder-origamold"
    return ROOT / "zig-out" / "x86_64-linux-gnu" / "openencoder-origamold"


def main() -> int:
    build, build_elapsed = run(["zig", "build"])
    binary = built_binary()
    self_check, self_check_elapsed = run([str(binary), "--self-check"]) if binary.exists() else (
        subprocess.CompletedProcess([str(binary), "--self-check"], 127, "", "built binary not found"),
        0.0,
    )
    combined_text = "\n".join(
        [
            build.stdout,
            build.stderr,
            self_check.stdout,
            self_check.stderr,
            str(ROOT / "src" / "openencoder_origamold.zig"),
            str(ROOT / "build.zig"),
        ]
    ).lower()
    leakage_findings = [term for term in FORBIDDEN_TERMS if term in combined_text]
    proof = {
        "schema_version": "openencoder-origamold-release-proof-v1",
        "command": "zig build",
        "build_returncode": build.returncode,
        "build_elapsed_seconds": round(build_elapsed, 6),
        "self_check_returncode": self_check.returncode,
        "self_check_elapsed_seconds": round(self_check_elapsed, 6),
        "binary": str(binary.relative_to(ROOT)) if binary.exists() else str(binary),
        "binary_sha256": sha256_file(binary) if binary.exists() else None,
        "source_sha256": sha256_file(ROOT / "src" / "openencoder_origamold.zig"),
        "build_file_sha256": sha256_file(ROOT / "build.zig"),
        "self_check_stdout": self_check.stdout.splitlines(),
        "self_check_stderr": self_check.stderr.splitlines(),
        "self_check_output": (self_check.stdout + self_check.stderr).splitlines(),
        "forbidden_language_findings": leakage_findings,
        "proof_passed": build.returncode == 0
        and self_check.returncode == 0
        and binary.exists()
        and not leakage_findings,
    }
    PROOF_PATH.write_text(json.dumps(proof, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(proof, indent=2, sort_keys=True))
    return 0 if proof["proof_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
