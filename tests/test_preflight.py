"""Exercise the public CLIs against synthetic data. These tests never need a tenant."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
ITEM = {"metadata": {"type": "Report", "displayName": "Sales"},
        "config": {"version": "2.0", "logicalId": "sample-sales"}}
COMMIT = "a" * 40
WORKSPACE = "00000000-0000-0000-0000-000000000001"


class Sandbox(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.output = self.root / "record.json"

    def write(self, relative, value):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value if isinstance(value, str) else json.dumps(value), encoding="utf-8")
        return path

    def cli(self, command, *args, error=None):
        proc = subprocess.run([sys.executable, str(SCRIPTS / command), *map(str, args)],
                              capture_output=True, text=True, timeout=30)
        report = proc.stdout + proc.stderr
        self.assertNotIn("Traceback", report)
        if error:
            self.assertNotEqual(0, proc.returncode, report)
            self.assertIn(error, report)
        else:
            self.assertEqual(0, proc.returncode, report)
        return report


class ItemTests(Sandbox):
    def check(self, error=None):
        return self.cli("validate_fabric_repository.py", "--require-fabric-items",
                        "--root", self.root, error=error)

    def test_arbitrary_files_are_not_items(self):
        self.write("fabric/empty.bin", "")
        self.write("fabric/out/excluded/.platform", ITEM)
        self.check("no valid")

    def test_nested_platform_and_legacy_pair(self):
        self.write("fabric/team/Sales.Report/.platform", ITEM)
        self.write("fabric/team/Sales.Report/definition.pbir", {"version": "4.0"})
        self.write("fabric/other/item.config.json", {"version": "1.0", "logicalId": "legacy"})
        self.write("fabric/other/item.metadata.json", ITEM["metadata"])
        self.assertIn("Fabric items: 2", self.check())

    def test_platform_dotfile_requires_json(self):
        self.write("fabric/Report/.platform", "{")
        self.check("invalid JSON")

    def test_mixed_versions_are_rejected(self):
        self.write("fabric/item/.platform", ITEM)
        self.write("fabric/item/item.config.json", ITEM["config"])
        self.check("cannot mix")

    def test_missing_legacy_partner_is_rejected(self):
        self.write("fabric/item/item.metadata.json", ITEM["metadata"])
        self.check("needs both")

    def test_duplicate_id_after_copy_is_rejected(self):
        self.write("fabric/a/.platform", ITEM)
        self.write("fabric/b/.platform", ITEM)
        self.check("duplicate logicalId")

    def test_one_valid_item_does_not_mask_orphan_report(self):
        self.write("fabric/a/.platform", ITEM)
        self.write("fabric/b/definition.pbir", {})
        self.check("no Git metadata")

    def test_missing_display_name(self):
        self.write("fabric/a/.platform", {"metadata": {"type": "Report"}, "config": ITEM["config"]})
        self.check("displayName")

    def test_malformed_report_definition(self):
        self.write("fabric/a/.platform", ITEM)
        self.write("fabric/a/definition.pbir", "{")
        self.check("invalid JSON")

    def test_json_credential_is_detected_without_echoing_value(self):
        self.write("fabric/a/.platform", ITEM)
        dummy = "synthetic-test-value"
        self.write("fabric/a/file.json", {"clientSecret": dummy})
        self.assertNotIn(dummy, self.check("possible inline secret"))


class EvidenceTests(Sandbox):
    def setUp(self):
        super().setUp()
        self.record = json.loads((ROOT / "examples/release-evidence.example.json").read_text(encoding="utf-8"))

    def verify(self, error=None):
        self.write(self.output, self.record)
        return self.cli("validate_release_evidence.py", "--file", self.output,
                        "--require-verified", error=error)

    def successful(self):
        self.record["fabricOperation"]["status"] = "succeeded"
        self.record["verification"]["status"] = "passed"
        self.record["verification"]["checks"][0]["status"] = "passed"

    def create(self, *args, error=None):
        return self.cli("create_release_evidence.py", "--release-id", "case", "--environment", "test",
                        "--workspace-id", WORKSPACE, "--source-branch", "refs/heads/test",
                        "--commit", COMMIT, "--risk-level", "high", "--out", self.output, *args, error=error)

    def test_pending_record_is_valid_but_not_verified(self):
        self.verify("verified release is required")
        self.cli("validate_release_evidence.py", "--file", self.output)

    def test_planned_sync_cannot_be_marked_verified(self):
        self.record["verification"]["status"] = "passed"
        self.verify("operation has not succeeded")

    def test_pending_checks_block_a_pass(self):
        self.successful()
        self.record["verification"]["checks"][0]["status"] = "pending"
        self.verify("checks must pass")

    def test_failed_validation_blocks_a_pass(self):
        self.successful()
        self.record["validations"][0]["status"] = "failed"
        self.verify("checks must pass")

    def test_protected_environment_needs_approval_with_reference(self):
        self.successful()
        self.record["environment"] = "prod"
        self.verify("missing approval")
        self.record["approvals"] = [{"kind": "environment", "status": "approved"}]
        self.verify("missing approval")
        self.record["approvals"][0]["reference"] = "gate-record-42"
        self.verify()

    def test_wrong_status_type_is_a_validation_error(self):
        self.record["validations"][0]["status"] = ["passed"]
        self.verify("invalid validation status")

    def test_incorrect_sync_target_never_writes_evidence(self):
        result = {"workspaceId": WORKSPACE, "remoteCommitHash": COMMIT, "workspaceHead": COMMIT, "changeCount": 1,
                  "operationStatus": "succeeded", "mode": "executed", "sourceBranch": "refs/heads/test"}
        for key, value in [("workspaceId", "other"), ("remoteCommitHash", "b"*40), ("workspaceHead", "c"*40),
                           ("sourceBranch", "refs/heads/main"), ("mode", "planned")]:
            with self.subTest(key=key):
                path = self.write("sync.json", {**result, key: value})
                self.create("--change-summary", "Review", "--sync-result", path, error="Cannot use sync result")
                self.assertFalse(self.output.exists())

    def test_failed_sync_preserves_operation_id_without_guessing_status(self):
        self.create("--change-summary", "Timeout", "--sync-incomplete", "--operation-id", "operation-1")
        self.record = json.loads(self.output.read_text(encoding="utf-8"))
        self.assertEqual("unknown", self.record["fabricOperation"]["status"])
        self.assertEqual("operation-1", self.record["fabricOperation"]["operationId"])
        self.verify("verified release is required")

    def test_unsafe_record_never_reaches_disk(self):
        sample = "test-string-for-scanner"
        report = self.create("--change-summary", "access" + "_token=" + sample, error="Refusing to write")
        self.assertNotIn(sample, report)
        self.assertFalse(self.output.exists())

    def test_support_metadata_uses_same_screen_as_summary(self):
        report = self.cli("create_support_packet.py", "--incident-id", "case", "--severity", "Sev4",
                          "--workspace-id", WORKSPACE, "--environment", "dev",
                          "--sanitized-summary", "Refresh stopped", "--out", self.output,
                          "--pipeline-run", "https://example.invalid/run?sig=" + "synthetic-example",
                          error="secret-like values")
        self.assertNotIn("synthetic-example", report)
        self.assertFalse(self.output.exists())
