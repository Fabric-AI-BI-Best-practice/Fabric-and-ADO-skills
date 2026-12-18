---
name: fabric-release-verify
description: Verify Microsoft Fabric releases with reproducible evidence. Use after a Fabric Git synchronization, deployment-pipeline promotion, semantic-model update, notebook or pipeline change, or when a user asks to prove that a Fabric deployment completed safely and matches the approved commit.
---

# Fabric release verify

Verify the outcome independently of the deployment command.

## Required evidence

Read ../../common/release-evidence-contract.md. Collect:

1. Environment, workspace ID, branch, and intended commit.
2. Fabric Git status before and after sync.
3. Fabric operation ID and terminal state.
4. Repository validation and test outcomes.
5. Relevant smoke, parity, schema, refresh, or semantic checks.
6. Azure DevOps environment approval and pipeline run links.

## Verification rules

- Require both the remote commit and workspace head to match the approved commit, with no unresolved changes.
- Fail verification if the Fabric operation is not in a successful terminal state.
- Escalate if a smoke check is unavailable for a high-risk change.
- Treat RLS, OLS, identities, data-source changes, refresh schedules, and schema deletions as explicit checks, not assumptions.
- Do not mark a release successful merely because the pipeline command exited successfully.

## Output

Preserve the original record. In a new evidence revision, record the actual approval references, named checks, their results and sanitized evidence. Require `python scripts/validate_release_evidence.py --file <revision.json> --require-verified` for a completed Git release. A pending attempt may pass the default structural check. The stricter check tests consistency only. Confirm approvals and results at their source.

Report the outcome, remaining uncertainty and recovery owner. Route an operational issue to [support triage](../support-incident-triage/SKILL.md).
