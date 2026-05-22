# OpenEncoder Native Launcher

SPDX-License-Identifier: Apache-2.0 OR Commercial

The native launcher is an optional CLI convenience wrapper over the OpenEncoder
Python workflow. The Python encoder remains the source of truth.

```text
+-----------------------+------------------------------------------------------+
| Surface               | Boundary                                             |
+-----------------------+------------------------------------------------------+
| bin/openencoder       | stripped Linux CLI launcher for release commands     |
| client_field_encoder  | encode, emit, decode, requirements, verify, Tk GUI   |
| build.zig             | native launcher build definition                     |
| proof script          | build, self-check, strip, hash, and string audit     |
+-----------------------+------------------------------------------------------+
```

Build and prove locally:

```bash
python3 scripts/prove_native_launcher.py
```

Direct self-check after proof:

```bash
bin/openencoder --self-check
```

The proof writes `docs/proofs/native_launcher_proof.json`.

Release launcher rules:

```text
+-----------------------+------------------------------------------------------+
| Rule                  | Requirement                                          |
+-----------------------+------------------------------------------------------+
| Source of truth       | Dispatch OpenEncoder Python commands                |
| Embedded data         | No corpora, answer keys, or private source text      |
| Local paths           | No maintainer workstation paths                      |
| Runtime surface       | No network or unrelated runtime logic   |
| Build hygiene         | Stripped release binary with proof artifact          |
+-----------------------+------------------------------------------------------+
```
