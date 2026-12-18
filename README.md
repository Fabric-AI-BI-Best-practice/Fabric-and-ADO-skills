# Microsoft Fabric release checks for Azure DevOps

A Fabric workspace can sync successfully while a Power BI report still shows the wrong numbers. This toolkit checks the Git source before sync, verifies the workspace commit afterward and records the data checks a reviewer needs before promotion.

**[Run locally](#run-locally) · [Review a fiscal calendar change](docs/microsoft-skills.md#a-report-change-from-planning-to-verification) · [Inspect the sync tests](tests/test_fabric_sync.ps1) · [Compare Microsoft skills](docs/microsoft-skills.md)**

Independent community project under the [MIT license](LICENSE). No customer data or tenant connection is needed for the examples.

## What can stop a release?

| Stage | Example of a blocked change | Implementation |
| --- | --- | --- |
| Pull request | A copied report reuses another item's logical ID, or a `.platform` file is malformed | [Fabric source validator](scripts/validate_fabric_repository.py) |
| Workspace sync | The workspace points to another branch, contains unpublished edits or has a conflict | [PowerShell sync helper](scripts/sync-fabric-from-git.ps1) |
| Post-sync | An accepted operation fails, times out or leaves a different commit in the workspace | [Offline HTTP scenarios](tests/test_fabric_sync.ps1) |
| Review | A record claims verification while a validation is pending or an approval reference is missing | [Evidence validator](scripts/validate_release_evidence.py) |

## Run locally

Use Python 3.11+ and PowerShell 7.2+ from the repository root. The checks use standard libraries and simulated service responses.

~~~sh
python scripts/validate_fabric_repository.py --root .
python -m unittest discover -s tests -v
pwsh -NoProfile -NonInteractive -File tests/test_fabric_sync.ps1
~~~

The starter contains an empty [fabric directory](fabric). A template-mode warning is expected. To inspect an actual solution, run `python scripts/validate_fabric_repository.py --root <solution> --require-fabric-items`. The validator checks Git metadata and common credential patterns. It cannot establish service compatibility, semantic correctness or the absence of secrets.

### Try a release decision

The [example record](examples/release-evidence.example.json) describes a planned sync. These two commands answer different questions.

~~~sh
python scripts/validate_release_evidence.py --file examples/release-evidence.example.json
python scripts/validate_release_evidence.py --file examples/release-evidence.example.json --require-verified
~~~

The first command succeeds because the record is well formed. The second returns exit code 1 because work is pending. See the [evidence contract](common/release-evidence-contract.md) for the checks behind that decision.

## Follow a change

~~~mermaid
flowchart LR
    source["PR and item checks"] --> gate{"Protected environment"}
    gate -->|Approved| sync["Sync approved commit"]
    sync --> verify["Check Git head and data"]
    verify --> record["Record results"]
    gate -->|Blocked| hold["Hold promotion"]
    verify -->|Mismatch| hold
~~~

A successful sync establishes Git state. The release owner still verifies data quality, report bindings, access and totals against [agreed thresholds](templates/medallion-validation-matrix.md). An AI review can flag missing evidence. Protected resources and authorized people control promotion.

## Choose a skill

Start with [AGENTS.md](AGENTS.md) or read a skill directly. Keep the repository together so the relative references resolve.

| Task | Skill |
| --- | --- |
| Identify affected items, dependencies and recovery steps | [Plan a change](skills/fabric-change-plan/SKILL.md) |
| Check a local checkout without a tenant | [Preflight Fabric items](skills/fabric-item-preflight/SKILL.md) |
| Configure protected stages and evidence collection | [Prepare an Azure DevOps release](skills/ado-fabric-release/SKILL.md) |
| Compare a connected workspace with its branch | [Plan a Git sync](skills/fabric-git-sync/SKILL.md) |
| Verify the commit and business results | [Verify a release](skills/fabric-release-verify/SKILL.md) |
| Record a failure without sharing raw logs | [Triage an incident](skills/support-incident-triage/SKILL.md) |
| Review sanitized evidence and flag uncertainty | [Review a release](skills/ai-release-review/SKILL.md) |

For item authoring, native Fabric deployment pipelines or build diagnostics, see [Microsoft's companion skills](docs/microsoft-skills.md). The [medallion example](docs/medallion-delivery-pattern.md) explains how to design checks for Bronze, Silver and Gold.

## Adopt in Azure DevOps

1. Record the repository, workspace, branch, service identity and recovery owner in the [environment contract](common/environment-contract.md). The sample maps `dev`, `test` and `main` to separate Dev, Test and Prod workspaces. Confirm the mapping before use.
2. Copy `scripts/`, `tests/`, `examples/` and the complete [pipeline template directory](templates/azure-pipelines) into the solution. Keep Fabric Git item directories under `fabric/`. Azure Repos Git requires a branch build-validation policy for [PR validation](templates/azure-pipelines/validate.yml).
3. Configure [protected Azure DevOps resources](docs/azure-devops-governance.md) outside YAML. Set the matching workspace ID, replace the service connection placeholder and test a read-only plan against a nonproduction workspace.
4. Read the [Git sync sequence](docs/fabric-git-release-flow.md) and [onboarding checklist](docs/real-tenant-onboarding.md) before registering any sync entry point. The sync templates can **write to a workspace** after the protected checks allow the job to start.

[Security](SECURITY.md) · [Contributing](CONTRIBUTING.md) · [References and attribution](docs/references-and-attribution.md)
