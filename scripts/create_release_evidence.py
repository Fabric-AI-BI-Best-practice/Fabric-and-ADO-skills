#!/usr/bin/env python3
"""Create a release-evidence record without embedding secrets or raw logs."""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from validate_release_evidence import OPERATION_STATUSES, validate


def _load_sync_result(path: Path | None, workspace: str, commit: str, branch: str) -> dict[str, Any]:
    if path is None:
        return {
            "operationId": None,
            "status": "not-run",
            "details": "No Fabric sync result was supplied.",
        }
    result = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(result, dict):
        raise ValueError("Expected a sync object.")
    if str(result.get("workspaceId", "")).casefold() != workspace.casefold():
        raise ValueError("Sync result does not match the evidence workspace.")
    if str(result.get("remoteCommitHash", "")).casefold() != commit.casefold():
        raise ValueError("Sync result does not match the evidence commit.")
    if "expectedRemoteCommit" in result and str(result["expectedRemoteCommit"]).casefold() != commit.casefold():
        raise ValueError("Expected commit does not match the evidence commit.")
    if result.get("sourceBranch") != branch:
        raise ValueError("Sync result does not match the evidence branch.")
    count = result.get("changeCount")
    if type(count) is not int or count < 0:
        raise ValueError("Invalid sync change count.")
    mode = result.get("mode")
    if mode not in ("planned", "executed", "unchanged"):
        raise ValueError("Invalid sync mode.")
    status = str(result.get("operationStatus", "unknown")).lower()
    if status == "completed":
        status = "succeeded"
    if status not in OPERATION_STATUSES:
        status = "unknown"
    if mode == "planned" and status != "planned":
        raise ValueError("A plan cannot attest to an executed operation.")
    if status == "succeeded" and str(result.get("workspaceHead")).casefold() != commit.casefold():
        raise ValueError("The workspace head does not match the evidence commit.")
    if mode == "unchanged" and (count or status != "succeeded" or result.get("operationId")):
        raise ValueError("Invalid unchanged workspace result.")
    return {
        "operationId": result.get("operationId"),
        "status": status,
        "details": (
            f"Mode={mode}; remoteCommitHash={commit}; changeCount={count}"
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release-id", required=True)
    parser.add_argument("--environment", required=True)
    parser.add_argument("--workspace-id", required=True)
    parser.add_argument("--source-branch", required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--risk-level", required=True, choices=("low", "moderate", "high"))
    parser.add_argument("--change-summary", required=True)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--pipeline-run", default="")
    parser.add_argument("--sync-result", type=Path)
    parser.add_argument("--sync-incomplete", action="store_true",
                        help="Record a blocked or interrupted attempt without claiming a known Fabric state.")
    parser.add_argument("--operation-id", help="Operation ID captured before an interrupted sync.")
    parser.add_argument("--validation-name", default="pipeline-validation")
    parser.add_argument(
        "--validation-status",
        default="pending",
        choices=("pending", "passed", "failed", "skipped"),
    )
    parser.add_argument("--approval-kind", default="environment-gate")
    parser.add_argument(
        "--approval-status",
        default="pending",
        choices=("pending", "approved", "rejected", "not-required"),
    )
    parser.add_argument("--recovery-plan", default="Stop promotion and follow the approved recovery owner.")
    args = parser.parse_args()
    if args.sync_incomplete and args.sync_result:
        parser.error("Supply either a sync result or --sync-incomplete.")
    if args.operation_id and not args.sync_incomplete:
        parser.error("--operation-id requires --sync-incomplete.")
    try:
        operation = _load_sync_result(args.sync_result, args.workspace_id, args.commit, args.source_branch)
    except (OSError, ValueError) as exc:
        parser.error(f"Cannot use sync result: {exc}")
    if args.sync_incomplete:
        operation = {"operationId": args.operation_id, "status": "unknown",
                     "details": "Sync did not complete. Inspect the pipeline and Fabric state before retrying."}

    record: dict[str, Any] = {
        "releaseId": args.release_id,
        "timestampUtc": datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "environment": args.environment,
        "workspaceId": args.workspace_id,
        "sourceBranch": args.source_branch,
        "commit": args.commit,
        "riskLevel": args.risk_level,
        "changeSummary": args.change_summary,
        "validations": [
            {
                "name": args.validation_name,
                "status": args.validation_status,
                "evidence": "See the associated Azure DevOps pipeline run.",
            }
        ],
        "approvals": [
            {
                "kind": args.approval_kind,
                "status": args.approval_status,
                **({"reference": args.pipeline_run} if args.pipeline_run else {}),
            }
        ],
        "fabricOperation": operation,
        "verification": {
            "status": "pending",
            "checks": [
                {
                    "name": "post-deploy-verification",
                    "status": "pending",
                    "evidence": "Complete the change-specific smoke and parity checks.",
                }
            ],
        },
        "recoveryPlan": args.recovery_plan,
    }
    if args.pipeline_run:
        record["pipelineRun"] = args.pipeline_run

    errors = validate(record)
    if errors:
        parser.error("Refusing to write invalid release evidence: " + ", ".join(errors))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(f"[PASS] Wrote release evidence: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
