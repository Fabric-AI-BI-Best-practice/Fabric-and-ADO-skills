---
name: fabric-git-sync
description: Plan or run a controlled Update From Git for an already connected Microsoft Fabric workspace. Check the branch, repository, remote SHA and workspace changes. Use for Git sync and conflicts, excluding native deployment-pipeline stage promotions.
---

# Fabric Git sync

Synchronize a Fabric workspace only when the source branch, target workspace, identity, and expected commit are explicit.

## Preconditions

Read ../../common/environment-contract.md and ../../docs/fabric-git-release-flow.md. Confirm:

1. The workspace is connected to the intended branch.
2. The caller has the supported Fabric permissions and Git credentials.
3. The expected commit is the full remote commit SHA.
4. The target Azure DevOps environment has completed its required resource checks.

Do not configure a new Git connection or initialize one during a release unless the change plan explicitly authorizes setup work.

## Safe sync sequence

1. Resolve the full ref, repository, approved commit and workspace. Check the organization, project and linked directory against the approved mapping.
2. Plan first with the [read-only command](../../docs/fabric-git-release-flow.md#plan-a-sync). It checks the connection and status. A plan reads the service. For a local-only request, use [item preflight](../fabric-item-preflight/SKILL.md).
3. Stop for a mismatched target, conflict, uncommitted workspace change or unknown result. Preserve the operation ID. On timeout, inspect that operation before retrying.
4. Proceed only when the release and incoming changes are authorized. Execution rechecks status, skips an unchanged workspace, and polls accepted operations before verifying the head. Never use an alternate CLI to work around a blocked check.
5. Send the sanitized result to [release verification](../fabric-release-verify/SKILL.md). A clean Git state still needs workload-specific tests.

## Conflict handling

Do not auto-resolve a conflict. Stop, identify the workspace and remote changes, determine the source of truth through a pull request or approved recovery decision, and rerun the plan. A remote override is an explicit action, never a default.

## Output

Report the workspace ID, branch, expected commit, Git status summary, operation ID, final state, and recovery owner. Do not include access tokens, connection details, raw data, or unredacted logs.
