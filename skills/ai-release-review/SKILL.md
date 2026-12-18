---
name: ai-release-review
description: Independently review a sanitized Microsoft Fabric or Azure DevOps release plan, compare reviewer findings and flag missing proof. Use for an advisory review, separate from running deployment or approving a release.
---

# AI release review

Use models as independent reviewers of sanitized evidence, never as release authorities.

## Prepare the review packet

Read ../../common/ai-governance.md and ../../common/release-evidence-contract.md. Provide only:

1. Change plan and risk level.
2. Sanitized diff summary and affected artifact metadata.
3. Deterministic validation results.
4. Release evidence and stated approval policy.
5. Specific review questions.

Use ../../templates/ai-review/request.example.json. Do not send secrets, data rows, workspace exports, unredacted logs, or credentials.

## Check the evidence first

Run `python scripts/validate_release_evidence.py --file <record.json>` on a local release record. Distinguish a valid plan from a completed deployment. A pending approval, missing parity result or unresolved conflict must remain visible in the review.

## Compare reviewers when requested

Assign distinct author and reviewer roles. Do not let the reviewer see only a prior model verdict. Ask each reviewer to return structured findings with evidence, confidence, and a verdict of approve, revise, or escalate.

Only send a packet to an approved reviewer with authorization for the specific content. Otherwise review locally and identify any missing independent assessment. This repository does not call external models.

## Resolve findings

1. Compare findings against deterministic evidence and policy.
2. Require a human to decide whether a finding changes the release plan.
3. Record the decision and rationale in the evidence package.
4. Do not use a model verdict to override a failed check, approval, conflict, or production gate.

Return a concise reviewer comparison and an explicit statement that deployment authority remains with the protected Azure DevOps environment and named human approvers.
