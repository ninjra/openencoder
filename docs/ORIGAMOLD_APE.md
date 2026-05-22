# OpenEncoder Origamold Launcher

SPDX-License-Identifier: Apache-2.0 OR Commercial

Origamold is the optional native launcher surface for OpenEncoder release
commands. The Python encoder remains the source of truth.

```text
+-----------------------+------------------------------------------------------+
| Surface               | Boundary                                             |
+-----------------------+------------------------------------------------------+
| openencoder_origamold | native launcher and release self-check               |
| client_field_encoder  | encode, emit, decode, requirements, verify, Tk GUI   |
| build.zig             | multi-OS launcher build matrix                       |
| proof script          | build, self-check, hash, and leakage audit           |
+-----------------------+------------------------------------------------------+
```

Build:

```bash
zig build
```

Self-check:

```bash
zig-out/x86_64-linux-gnu/openencoder-origamold --self-check
```

Proof:

```bash
python3 scripts/prove_origamold_release.py
```

The proof writes `docs/proofs/origamold_release_proof.json`.

The launcher must not contain donor-project names, hidden service names,
alternate protocol names, or stale GUI references. The release proof scans the
launcher build output and self-check transcript for those terms.
