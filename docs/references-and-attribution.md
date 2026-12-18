# References and attribution

This repository is independently authored. It adapts architecture ideas and workflow patterns; it does not vendor upstream code, skills, or text.

## Upstream pattern references

| Source | Used for | License |
| --- | --- | --- |
| https://github.com/chaseai-yt/grill-me-codex | Structured plan, bounded adversarial review, human gates, and evidence logging patterns | MIT |
| https://github.com/RinDig/Interpreted-Context-Methdology | Layered context, staged workspaces, and explicit handoffs | MIT |
| https://github.com/microsoft/skills-for-fabric | Agent, skill, and common-guidance organization patterns | MIT |
| https://github.com/microsoft/azure-devops-skills | Focused skill structure and deterministic Azure DevOps workflows | MIT |

Review the upstream repositories and licenses before copying any material. If future changes vendor code, templates, or substantial text, retain the applicable license and copyright notice in a dedicated NOTICE file.

## Official technical references

The [Microsoft skills map](microsoft-skills.md) records the exact Fabric and Azure DevOps revisions checked and the matching local workflows.

- [Fabric source directory and metadata formats](https://learn.microsoft.com/en-us/fabric/cicd/git-integration/source-code-format)
- [Git connection](https://learn.microsoft.com/en-us/rest/api/fabric/core/git/get-connection) and [Git status](https://learn.microsoft.com/en-us/rest/api/fabric/core/git/get-status)
- [Long-running operation state](https://learn.microsoft.com/en-us/rest/api/fabric/core/long-running-operations/get-operation-state) and [operation result](https://learn.microsoft.com/en-us/rest/api/fabric/core/long-running-operations/get-operation-result)
- [Azure Repos build validation and YAML PR triggers](https://learn.microsoft.com/en-us/azure/devops/pipelines/yaml-schema/pr?view=azure-pipelines)

- https://learn.microsoft.com/fabric/cicd/manage-deployment
- https://learn.microsoft.com/fabric/cicd/git-integration/git-automation
- https://learn.microsoft.com/rest/api/fabric/core/git/update-from-git
- https://learn.microsoft.com/fabric/fundamentals/understand-best-practices-fabric-cicd
- https://learn.microsoft.com/azure/devops/pipelines/process/approvals

These links were reviewed during the initial repository build. Platform behavior and supported Fabric item types can change; verify the current official documentation before enabling production automation.
