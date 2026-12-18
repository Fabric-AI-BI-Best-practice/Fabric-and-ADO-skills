# Release a Fabric workspace from Git

Use this workflow for a workspace that already has a Git connection. For native Fabric deployment pipelines, consult the [Microsoft skills map](microsoft-skills.md). Confirm the [environment mapping](../common/environment-contract.md) before accessing any workspace.

## Plan a sync

Use PowerShell 7.2 or later. Supply the actual short-lived token through an approved mechanism. The plan reads the live service and makes no changes. For a fully offline check, run [item preflight](../skills/fabric-item-preflight/SKILL.md) instead.

~~~powershell
$target = @{
    WorkspaceId          = $env:FABRIC_WORKSPACE_ID
    ExpectedRepository   = $env:EXPECTED_REPOSITORY
    ExpectedBranch       = $env:BUILD_SOURCEBRANCH
    ExpectedRemoteCommit = $env:BUILD_SOURCEVERSION
}
& ./scripts/sync-fabric-from-git.ps1 @target -AccessToken $fabricToken
~~~

Pass a full branch ref such as `refs/heads/test` and the full 40-character Git SHA. The branch parameter is required. Supply the short repository name for the additional name check. Review the organization, project and connected directory separately. A repository name alone cannot establish ownership.

## What the helper checks

1. Read the [connection](https://learn.microsoft.com/en-us/rest/api/fabric/core/git/get-connection). Require an initialized connection and an exact branch match.
2. Read [Git status](https://learn.microsoft.com/en-us/rest/api/fabric/core/git/get-status). On HTTP 202, observe the retry interval, wait for terminal success and read the [completed result](https://learn.microsoft.com/en-us/rest/api/fabric/core/long-running-operations/get-operation-result).
3. Stop on a different remote SHA, missing workspace head, conflict, local workspace edit or unknown change. Preserve unpublished work and resolve conflicts through review. The helper never chooses a conflict winner.
4. Return a plan unless both `-Execute` and `-AllowIncomingOverride` are supplied. The protected pipeline supplies both. If the workspace is already clean at the target, execution returns `unchanged` without a write.
5. Submit [Update From Git](https://learn.microsoft.com/en-us/rest/api/fabric/core/git/update-from-git) once using the observed head and approved commit. For an asynchronous update, save the operation ID and wait for success before querying status again. A timed-out or throttled write requires investigation before retrying.
6. Confirm that the final workspace head and remote commit match the expected SHA and no changes remain. A successful response cannot establish report accuracy.

## Release evidence and recovery

Use [validate.yml](../templates/azure-pipelines/validate.yml) for PR validation. The three sync entry points use [shared stages](../templates/azure-pipelines/sync-stages.yml). Each deployment job consumes the matching protected environment and short-lived service token. The job publishes only the validated evidence JSON. Intermediate files stay in the agent's temporary directory.

An interrupted run can leave the service state unknown. Inspect the captured operation ID and authorized run history. Never start a second update while the first might be running. A denied gate, cancelled job or unavailable agent can prevent evidence steps from running. Preserve the Azure DevOps timeline and record the blocked attempt separately.

Keep the original record and add a [verification revision](../common/release-evidence-contract.md) with real approval references. For a model, check refresh, schema and role access. For a report, verify binding and totals. For a notebook or pipeline, check dependencies and execute a bounded smoke test. Use [layer-specific checks](medallion-delivery-pattern.md) for data products.

On failure, hold promotion and notify the recovery owner through the approved incident process. A Git revert can restore a definition. Recovery of data already written requires a separate plan.
