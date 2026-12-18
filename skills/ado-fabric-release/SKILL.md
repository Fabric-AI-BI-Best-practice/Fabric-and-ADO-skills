---
name: ado-fabric-release
description: Build or operate governed Azure DevOps pipelines that validate and promote Microsoft Fabric changes. Use when a user asks to create, review, run, or troubleshoot Azure Pipelines for Fabric CI/CD, branch progression, deployment approvals, service connections, release evidence, or rollback controls.
---

# Azure DevOps Fabric release

Use this workflow for Azure Pipelines and Git-connected workspaces. For a native Fabric stage promotion or a read-only build summary, see the [Microsoft skills map](../../docs/microsoft-skills.md).

## Release design

Read ../../common/environment-contract.md, ../../common/release-evidence-contract.md, and ../../docs/fabric-git-release-flow.md.

Separate validation from deployment:

1. Validate pull requests and artifacts before merge.
2. Synchronize Dev only from the approved Dev branch.
3. Promote through protected Test and Prod environments.
4. Verify after each target update.

Use a deployment job that targets a named Azure DevOps environment. Configure approvals, branch control, exclusive locks, required templates, and service-connection checks on the protected resource outside YAML.

## Identity and secrets

Use an approved Entra-backed service connection or managed identity. Obtain short-lived Fabric access tokens during the job where possible. Keep service-connection references explicit and protected. Never place a token, secret, client credential, or connection string in YAML, evidence, pull requests, or model prompts.

## Pipeline execution

Start with the templates in ../../templates/azure-pipelines. Before a run:

1. For Azure Repos Git, confirm the validation pipeline is a branch build policy. Check the full ref even on manual runs.
2. Confirm that the protected variable group identifies one workspace and the service connection belongs to that environment.
3. Run [item preflight](../fabric-item-preflight/SKILL.md) and both offline test suites. Preserve the validation record.
4. Require resource checks before the [Git update](../fabric-git-sync/SKILL.md). Copy the shared stages template with the chosen entry point.
5. Publish the validated evidence file only. Require an actual approval reference for Test and Prod, then [verify](../fabric-release-verify/SKILL.md) before promotion.

## Failure behavior

Do not retry an unknown or timed-out Fabric operation blindly. First inspect the operation and workspace Git status. Preserve the failed evidence, contain the impact, and follow the recovery plan.
