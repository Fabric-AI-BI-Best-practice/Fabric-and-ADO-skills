# Release evidence contract

A release package proves what was proposed, checked, approved, deployed, and observed. It is not a dump of raw logs.

## Minimum evidence

| Field | Why it matters |
| --- | --- |
| releaseId, timestampUtc | Links records across pipeline, work item, and monitoring |
| environment, workspaceId, sourceBranch, commit | Makes the target and source unambiguous |
| riskLevel, changeSummary | Captures change intent and impact |
| validations | Records deterministic check results |
| approvals | Records resource approval or explains why it was not needed |
| fabricOperation | Stores the Fabric operation ID and final status when deployment runs |
| verification | Captures smoke, parity, and semantic checks |
| recoveryPlan | Identifies containment or rollback action |

Use [templates/release-evidence.schema.json](../templates/release-evidence.schema.json) and validate with [scripts/validate_release_evidence.py](../scripts/validate_release_evidence.py).

The contract is intentionally closed: undeclared fields and common credential-bearing values are rejected so an evidence package cannot gradually become a raw-log archive.

## Recording an attempt and verifying a release

The default validator accepts a well-formed attempt, including a blocked release. The Python validator adds consistency and data-handling checks beyond the schema. Creation validates the record before it writes an output file. Never reuse output files from a previous run.

For a completed Git release, validate a new evidence revision with `python scripts/validate_release_evidence.py --file <revision.json> --require-verified`. The operation must have succeeded, validations and verification checks must pass, and required approvals need a reference. Test and Prod always need approval. The verifier checks the recorded claims. A reviewer still needs to match them to the environment checks and the correct release in Azure DevOps.

For an interrupted sync, use `--sync-incomplete` with the creator and include `--operation-id` if Fabric issued one. The status remains unknown until reconciled. Keep the attempt and append a corrected record when the outcome is known.

Upgrade the sync helper and evidence creator together. The creator now requires matching workspace, full source ref and remote commit in a sync result. A successful result must also contain the matching post-sync workspace head. Retain legacy records as historical evidence rather than filling in missing fields by assumption.

## Evidence hygiene

- Replace display names, row-level values, query text, URLs containing credentials, and access tokens with safe identifiers before attaching evidence.
- Link to an authorized internal log location instead of embedding sensitive logs.
- Preserve the original evidence in the authorized system of record; do not alter an approved record without appending a correction.
