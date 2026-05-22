# OpenEncoder Origamold APE

SPDX-License-Identifier: Apache-2.0 OR Commercial

The release launcher is a single OpenEncoder-specific Origamold APE artifact. It
wraps platform payloads that dispatch the OpenEncoder Python workflow; the Python
encoder remains the source of truth.

```text
+-------------------------------+------------------------------------------------------+
| Surface                       | Boundary                                             |
+-------------------------------+------------------------------------------------------+
| bin/openencoder-origamold.ape | multi-OS Origamold APE release launcher             |
| embedded Linux payload        | OpenEncoder CLI dispatch for Ubuntu/Linux hosts      |
| embedded Windows payload      | OpenEncoder CLI dispatch for Windows hosts           |
| embedded macOS payload        | OpenEncoder CLI dispatch for macOS hosts             |
| proof script                  | build, wrap, self-check, extract, hash, string audit |
+-------------------------------+------------------------------------------------------+
```

Build and prove locally:

```bash
python3 scripts/prove_origamold_ape.py
```

Direct self-check on WSL or normal Linux shell:

```bash
sh bin/openencoder-origamold.ape --self-check
```

Direct host-dispatch smoke on Ubuntu:

```bash
sh bin/openencoder-origamold.ape
```

The proof writes `docs/proofs/origamold_ape_proof.json`.

Release APE rules:

```text
+-----------------------+------------------------------------------------------+
| Rule                  | Requirement                                          |
+-----------------------+------------------------------------------------------+
| Source of truth       | Dispatch OpenEncoder Python commands                |
| Embedded data         | No corpora, answer keys, or private source text      |
| Local paths           | No maintainer workstation paths                      |
| Runtime surface       | No network or unrelated runtime logic                |
| Build hygiene         | Proof artifact records payload hashes and scans      |
+-----------------------+------------------------------------------------------+
```
