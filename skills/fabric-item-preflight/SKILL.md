---
name: fabric-item-preflight
description: Check a local Microsoft Fabric Git checkout before a PR. Detect malformed .platform or legacy metadata, duplicate logical IDs, invalid report definitions and potential inline secrets without connecting to a workspace.
---

# Check Fabric source before a pull request

Point the repository's [validator](../../scripts/validate_fabric_repository.py) at the checkout under review. Use a trusted copy of the validator. A workspace, credentials and Azure CLI are unnecessary.

1. Confirm the checkout root, branch and revision. Note uncommitted changes that would make the working tree differ from that revision.
2. From this toolkit, run `python scripts/validate_fabric_repository.py --root <checkout> --require-fabric-items` for a solution with a `fabric/` directory. Omit the flag only to inspect the empty starter kit. A successful template check cannot qualify a solution for release.
3. On a duplicate identity, distinguish a rename from a copied item. Preserve identity on a rename. For a new item, use the supported authoring workflow to create a distinct identity. Never regenerate IDs in bulk.
4. For a malformed definition, report the relative path and field, omitting values and source lines. For a possible credential, stop sharing the artifact and follow the [security policy](../../SECURITY.md).
5. After repairs, rerun the same check. If authorized to run the checkout's code, run its tests separately. The scan cannot establish DAX correctness, refresh success, data parity or tenant support.

Report the checked revision, mode, number of items, blockers, skipped checks and next verification step. For authoring help consult the [Microsoft skills map](../../docs/microsoft-skills.md). Send a clean result to the [release workflow](../ado-fabric-release/SKILL.md) for review.
