# Microsoft skills for Fabric and Azure DevOps

Start with the task. This repository checks release evidence and protects an existing Git connection. Microsoft's skills can help author items, inspect builds and manage Fabric. They are optional. No upstream skill is bundled or invoked automatically.

## Choose a workflow

| Request | Microsoft skill to consult | What to capture for this kit |
| --- | --- | --- |
| Design Bronze, Silver and Gold layers | [e2e-medallion-architecture][medallion] | Business grain, keys, freshness and the [parity checks](../templates/medallion-validation-matrix.md) each layer must pass |
| Change DAX, TMDL, roles or model bindings | [semantic-model-authoring][model] | Affected measures, report dependencies, test identities and comparison totals |
| Change a Power BI report or PBIR project | [powerbi-report-cli][report] | Affected pages, visual dependencies, model binding and any license or approval required for a new custom visual |
| Change a Fabric Map | [fabric-map-cli][map] | Layer sources and permission checks. Verify source access with an intended viewer |
| Connect a workspace or inspect Git configuration | [git-integration-operations-cli][git] | Approved repository, branch and folder. For an existing connection use [controlled sync](../skills/fabric-git-sync/SKILL.md) |
| Promote between native Fabric stages | [deployment-pipelines-authoring-cli][pipeline] | Stage IDs, selected items, bindings and the native operation record. The Git sync helper only handles a connected branch |
| Investigate a failed Azure Pipelines run | [pipelines-build-summary][build] | Run ID, stage, failed task and a redacted symptom. Keep raw logs in Azure DevOps |
| Trace a change to a Boards ticket | [boards-work-item-summary][work] | Work item ID, scope and acceptance checks. Keep private comments in the original work item |

## A report change from planning to verification

1. An accounting team needs to change the fiscal calendar. Use the semantic model skill for the date table and the report skill for filters, labels and visuals.
2. Check the branch with [item preflight](../skills/fabric-item-preflight/SKILL.md). A copied report with a reused logical ID must be resolved before sync.
3. In the protected environment, match the Git commit to the reviewed change. Keep the environment approval reference with the release.
4. Reconcile the same transactions over the same date range under both calendars. Period totals can move. The full-range amount must still meet the agreed tolerance. Separately verify access and report bindings.
5. Record the comparison result in a new evidence revision. If the data cannot be checked, leave verification pending. See the [release contract](../common/release-evidence-contract.md).

## Catalog snapshot

Reviewed on 2026-12-18 against [Skills for Fabric 0.3.26](https://github.com/microsoft/skills-for-fabric/blob/0936348f57666d979a39c6635394b2aa96378486/CHANGELOG.md) and [Azure DevOps Skills](https://github.com/microsoft/azure-devops-skills/tree/b418a6c8fa9fd622274882a1378e664df746f356/.github/skills). The links below pin the revisions reviewed here. Consult the [current Fabric catalog](https://learn.microsoft.com/en-us/fabric/fundamentals/skills-for-fabric-discover) and [Azure DevOps repository](https://github.com/microsoft/azure-devops-skills) for later changes.

Microsoft distributes Power BI authoring separately from the main Fabric bundle. See the [installation options](https://learn.microsoft.com/en-us/fabric/fundamentals/skills-for-fabric-install). Azure DevOps skills use an authorized MCP connection. The local checks in this repository need neither plugin.

[medallion]: https://github.com/microsoft/skills-for-fabric/blob/0936348f57666d979a39c6635394b2aa96378486/skills/e2e-medallion-architecture/SKILL.md
[model]: https://github.com/microsoft/skills-for-fabric/blob/0936348f57666d979a39c6635394b2aa96378486/skills/semantic-model-authoring/SKILL.md
[report]: https://github.com/microsoft/skills-for-fabric/blob/0936348f57666d979a39c6635394b2aa96378486/skills/powerbi-report-cli/SKILL.md
[map]: https://github.com/microsoft/skills-for-fabric/blob/0936348f57666d979a39c6635394b2aa96378486/skills/fabric-map-cli/SKILL.md
[git]: https://github.com/microsoft/skills-for-fabric/blob/0936348f57666d979a39c6635394b2aa96378486/skills/git-integration-operations-cli/SKILL.md
[pipeline]: https://github.com/microsoft/skills-for-fabric/blob/0936348f57666d979a39c6635394b2aa96378486/skills/deployment-pipelines-authoring-cli/SKILL.md
[build]: https://github.com/microsoft/azure-devops-skills/blob/b418a6c8fa9fd622274882a1378e664df746f356/.github/skills/pipelines-build-summary/SKILL.md
[work]: https://github.com/microsoft/azure-devops-skills/blob/b418a6c8fa9fd622274882a1378e664df746f356/.github/skills/boards-work-item-summary/SKILL.md
