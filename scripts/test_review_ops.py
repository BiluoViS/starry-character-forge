#!/usr/bin/env python3
"""Anonymous ledger/batch/gate contracts, not roleplay or a semantic accuracy test."""
import copy
import hashlib
import json
import tempfile
import subprocess
import sys
import unittest
from pathlib import Path
import zipfile
from semantic_review import audit, initialize, impact, sha, targets, save_new
from batch_ops import archive_versions, snapshot, compare_snapshot, batch_build

NOW = "2026-11-17T00:00:00+08:00"


def ledger_for(source):
    ledger = initialize(source)
    for index, (p, text) in enumerate(targets(source).items()):
        ledger["coverage"].append({"pointer": p, "target_sha256": sha(text), "status": "reviewed",
            "atomization_note": "anonymous synthetic text only", "reviewer": "synthetic", "reviewed_at": NOW})
        ledger["claims"].append({"id": "claim-" + str(index), "statement": text,
            **{k: "not applicable in synthetic original" for k in ("speaker", "actor", "object", "timeline", "condition",
                "quantifier", "causality", "epistemic_status", "event_key", "branch", "action_state")},
            "adjudication": "original", "reading_ids": [], "counter_reading_ids": [],
            "counter_decision": {"search_scope": "synthetic original", "action": "retain", "reason": "not canon"},
            "mentions": [{"pointer": p, "start": 0, "end": len(text), "text": text,
                "target_sha256": sha(text), "status": "reviewed", "finding": "synthetic integrity only",
                "reviewer": "synthetic", "reviewed_at": NOW}]})
    ledger["entry_review"] = {"status": "reviewed", "reviewer": "synthetic", "reviewed_at": NOW,
        **{k: "synthetic check only" for k in ("history_basis", "no_reintroduction", "no_replayed_event", "user_agency", "occupation_not_only_entry")}}
    return ledger


class SemanticContracts(unittest.TestCase):
    def setUp(self):
        self.source = json.loads((Path(__file__).resolve().parents[1] /
                                  "assets/minimal-runnable-example.json").read_bytes())
        self.source["evidence"] = [{"id": "e-test", "excerpt": "匿名合成文本"}]
        self.ledger = ledger_for(self.source)

    def codes(self, ledger=None, source=None, before=None, roots=()):
        return {x["code"] for x in audit(source or self.source, ledger or self.ledger, before, roots)["findings"]}

    def test_full_synthetic_coverage_passes(self):
        self.assertEqual(audit(self.source, self.ledger)["status"], "passed")

    def test_init_never_claims_review(self):
        self.assertIn("coverage-missing", self.codes(initialize(self.source)))

    def test_real_public_identity_conditions_and_worldbook_targets(self):
        inventory = targets(self.source)
        paths = {
            "/brief/name", "/brief/work", "/units/duty/scope",
            "/card/data/name", "/conditions/trust-stage-2/label",
            "/conditions/trust-stage-2/requires", "/worldbooks/0/data/name",
            "/worldbooks/0/data/description",
            "/worldbooks/0/data/entries/0/comment",
            "/worldbooks/0/data/entries/0/keys/0",
        }
        self.assertTrue(paths <= inventory.keys(), paths - inventory.keys())
        self.assertNotIn("/worldbooks/0/data/entries/0/content/$ref", inventory)
        self.assertNotIn("/evidence/0/excerpt", inventory)
        self.assertNotIn("/profile/note", inventory)

    def test_omitted_public_fields_do_not_pass_full_review(self):
        prefixes = ("/conditions/", "/worldbooks/")
        ledger = copy.deepcopy(self.ledger)
        ledger["target_inventory"] = {
            p: digest for p, digest in ledger["target_inventory"].items()
            if not p.startswith(prefixes)}
        ledger["coverage"] = [row for row in ledger["coverage"]
                              if not row["pointer"].startswith(prefixes)]
        ledger["claims"] = [claim for claim in ledger["claims"]
                            if not claim["mentions"][0]["pointer"].startswith(prefixes)]
        self.assertIn("inventory-incomplete", self.codes(ledger=ledger))
        self.assertEqual(self.codes(), set())

    def test_condition_text_drift_not_hidden_by_source_hash(self):
        self.source["conditions"]["trust-stage-2"]["requires"] += " new"
        self.ledger["source_sha256"] = sha(self.source)
        self.assertIn("target-stale", self.codes())
    def test_missing_target_fails(self):
        self.ledger["target_inventory"].pop(next(iter(self.ledger["target_inventory"])))
        self.ledger["coverage"].pop(0)
        self.assertIn("inventory-incomplete", self.codes())

    def test_fragment_coverage_fails(self):
        self.ledger["claims"][0]["mentions"][0]["end"] -= 1
        self.ledger["claims"][0]["mentions"][0]["text"] = self.ledger["claims"][0]["mentions"][0]["text"][:-1]
        self.assertIn("uncovered-text", self.codes())

    def test_stale_source_not_hidden_by_ledger_hash(self):
        self.source["units"]["duty"]["text"] += " change"
        self.ledger["source_sha256"] = sha(self.source)
        self.assertIn("target-stale", self.codes())

    def test_unreviewed_mention_fails(self):
        self.ledger["claims"][0]["mentions"][0]["status"] = "pending"
        self.assertIn("mention-pending", self.codes())

    def test_unknown_reading_rejected(self):
        self.ledger["claims"][0]["reading_ids"] = ["unknown"]
        with self.assertRaises(ValueError):
            self.codes()

    def test_real_quote_file_and_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "raw.txt"
            path.write_text("匿名合成文本", encoding="utf-8")
            self.ledger["readings"] = [{"id": "reading", "evidence_id": "e-test",
                "evidence_sha256": sha(self.source["evidence"][0]), "file": str(path),
                "file_sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "read_scope": "line1",
                "status": "reviewed", "reviewer": "synthetic", "read_at": NOW}]
            self.ledger["claims"][0].update(adjudication="supported", reading_ids=["reading"])
            self.assertIn("reading-file-unverified", self.codes())
            self.assertEqual(self.codes(roots=[Path(tmp)]), set())
            path.write_text("changed", encoding="utf-8")
            self.assertIn("reading-file-unverified", self.codes(roots=[Path(tmp)]))

    def test_unknown_pointer_or_range_rejected(self):
        self.ledger["claims"][0]["mentions"][0]["pointer"] = "/unknown"
        with self.assertRaises(ValueError):
            self.codes()

    def test_counter_pending_blocks(self):
        self.ledger["claims"][0]["counter_decision"]["action"] = "pending"
        self.assertIn("counterdecision-pending", self.codes())

    def test_entry_joint_review_required(self):
        self.ledger["entry_review"] = {"status": "not_executed"}
        self.assertIn("entry-review-pending", self.codes())

    def test_semantic_group_reaches_unlinked_mirror(self):
        before = copy.deepcopy(self.source)
        a, b = "/units/duty/text", "/units/card-personality/text"
        claim_a = next(c for c in self.ledger["claims"] if c["mentions"][0]["pointer"] == a)
        claim_b = next(c for c in self.ledger["claims"] if c["mentions"][0]["pointer"] == b)
        claim_a["mentions"] += claim_b["mentions"]
        self.source["units"]["duty"]["text"] += " new"
        result = impact(before, self.source, self.ledger)
        self.assertIn(b, result["required_review_targets"])
        self.assertTrue({"conditions", "worldbooks"} <= set(result["required_search_domains"]))
        self.assertIn("semantic-sweep-missing", self.codes(before=before))

    def test_pointer_escape_supported(self):
        self.source["units"]["a/b~c"] = copy.deepcopy(self.source["units"]["duty"])
        ledger = ledger_for(self.source)
        self.assertIn("/units/a~1b~0c/text", ledger["target_inventory"])
        self.assertEqual(audit(self.source, ledger)["status"], "passed")

    def test_new_report_never_overwrites(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.json"
            save_new(path, {"a": 1})
            with self.assertRaises(ValueError):
                save_new(path, {"a": 2})

class BatchContracts(unittest.TestCase):
    def test_empty_baseline_cannot_certify_protection(self):
        with self.assertRaises(ValueError):
            compare_snapshot({"schema": "forge_protection_v1", "roots": {}})

    def test_incomplete_batch_keeps_orphan_zip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = root / "role.zip"
            package.write_bytes(b"preserve")
            with self.assertRaisesRegex(ValueError, "incomplete previous"):
                batch_build({"roles": [{"id": "role"}]}, root)
            self.assertEqual(package.read_bytes(), b"preserve")

    def test_archive_readback_preserves_originals_and_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a = root / "a"
            a.mkdir()
            (a / "one.txt").write_text("中文", encoding="utf-8")
            before = snapshot({"roots": [str(a)]})
            spec = {"groups": [{"label": "v1", "roots": [{"name": "a", "directory": str(a), "role_id": "test"}]},
                               {"label": "v2", "roots": [{"name": "a", "directory": str(a), "role_id": "test"}]}]}
            out = root / "versions.zip"
            result = archive_versions(spec, out)
            self.assertEqual((result["members"], result["unique_roles"], result["role_directory_snapshots"]), (2, 1, 2))
            self.assertEqual(compare_snapshot(before)["status"], "passed")
            with self.assertRaises(ValueError):
                archive_versions(spec, out)

    def test_file_directory_member_conflict_is_rejected_before_publish(self):
        for directory_name in ("card", "CARD"):
            with self.subTest(directory_name=directory_name), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                a, b = root / "a", root / "b"
                a.mkdir()
                (a / "card").write_bytes(b"ordinary file")
                (b / directory_name).mkdir(parents=True)
                (b / directory_name / "entry").write_bytes(b"ordinary entry")
                before = snapshot({"roots": [str(a), str(b)]})
                spec = {"groups": [{"label": "v1", "roots": [
                    {"name": "role", "directory": str(a)},
                    {"name": "role", "directory": str(b)}]}]}
                output = root / "bad.zip"
                with self.assertRaisesRegex(ValueError, "file/directory"):
                    archive_versions(spec, output)
                self.assertFalse(output.exists())
                self.assertEqual(compare_snapshot(before)["status"], "passed")

    def test_shared_directory_members_restore_and_preserve_originals(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a, b = root / "a", root / "b"
            for folder, name, data in ((a, "one", b"first"), (b, "two", b"second")):
                (folder / "card").mkdir(parents=True)
                (folder / "card" / name).write_bytes(data)
            before = snapshot({"roots": [str(a), str(b)]})
            spec = {"groups": [{"label": "v1", "roots": [
                {"name": "role", "directory": str(a)},
                {"name": "role", "directory": str(b)}]}]}
            output = root / "good.zip"
            self.assertEqual(archive_versions(spec, output)["status"], "passed")
            restored = root / "restored"
            with zipfile.ZipFile(output) as archive:
                archive.extractall(restored)
            self.assertEqual((restored / "v1/role/card/one").read_bytes(), b"first")
            self.assertEqual((restored / "v1/role/card/two").read_bytes(), b"second")
            self.assertEqual(compare_snapshot(before)["status"], "passed")

    def archive_cli(self, command, manifest, output, report=None):
        script = Path(__file__).with_name("batch_ops.py")
        args = [sys.executable, "-B", str(script), command, "--manifest", str(manifest),
                "--output", str(output)]
        if report is not None:
            args += ["--report", str(report)]
        return subprocess.run(args, capture_output=True, text=True, encoding="utf-8")

    def test_archive_report_cannot_change_protected_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            source.mkdir()
            (source / "one.txt").write_bytes(b"ordinary")
            before = snapshot({"roots": [str(source)]})
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps({"groups": [{"label": "v1", "roots": [
                {"name": "role", "directory": str(source)}]}]}), encoding="utf-8")
            output, report = root / "archive.zip", source / "report.json"
            result = self.archive_cli("archive", manifest, output, report)
            self.assertNotEqual(result.returncode, 0,
                                (result.stdout, compare_snapshot(before), output.exists()))
            self.assertIn("historical source", result.stdout)
            self.assertFalse(output.exists())
            self.assertFalse(report.exists())
            self.assertEqual(compare_snapshot(before)["status"], "passed")

    def test_archive_report_same_destination_rejected_before_publish(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            source.mkdir()
            (source / "one.txt").write_bytes(b"ordinary")
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps({"groups": [{"label": "v1", "roots": [
                {"name": "role", "directory": str(source)}]}]}), encoding="utf-8")
            output = root / "archive.zip"
            result = self.archive_cli("archive", manifest, output, output)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(output.exists(), result.stdout)

    def test_snapshot_and_protection_reports_cannot_change_protected_source(self):
        for command in ("snapshot", "check-protection"):
            for protected_output in ("output", "report"):
                with self.subTest(command=command, protected_output=protected_output), tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    source = root / "source"
                    source.mkdir()
                    (source / "one.txt").write_bytes(b"ordinary")
                    before = snapshot({"roots": [str(source)]})
                    manifest = root / "manifest.json"
                    spec = before if command == "check-protection" else {"roots": [str(source)]}
                    manifest.write_text(json.dumps(spec), encoding="utf-8")
                    output = (source if protected_output == "output" else root) / "result.json"
                    report = (source if protected_output == "report" else root) / "report.json"
                    result = self.archive_cli(command, manifest, output, report)
                    self.assertNotEqual(result.returncode, 0,
                                        (result.stdout, compare_snapshot(before)))
                    self.assertFalse(output.exists())
                    self.assertFalse(report.exists())
                    self.assertEqual(compare_snapshot(before)["status"], "passed")

    def test_protection_external_outputs_and_source_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            source.mkdir()
            (source / "one.txt").write_bytes(b"ordinary")
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps({"roots": [str(source)]}), encoding="utf-8")
            baseline, report = root / "baseline.json", root / "snapshot-report.json"
            result = self.archive_cli("snapshot", manifest, baseline, report)
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertEqual(json.loads(baseline.read_bytes()), json.loads(report.read_bytes()))
            checked, checked_report = root / "check.json", root / "check-report.json"
            result = self.archive_cli("check-protection", baseline, checked, checked_report)
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertEqual(json.loads(checked.read_bytes())["status"], "passed")
            self.assertEqual(json.loads(checked.read_bytes()), json.loads(checked_report.read_bytes()))
            self.assertEqual(compare_snapshot(json.loads(baseline.read_bytes()))["status"], "passed")
    def test_archive_external_report_and_source_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            source.mkdir()
            (source / "one.txt").write_bytes(b"ordinary")
            before = snapshot({"roots": [str(source)]})
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps({"groups": [{"label": "v1", "roots": [
                {"name": "role", "directory": str(source)}]}]}), encoding="utf-8")
            output, report = root / "archive.zip", root / "report.json"
            result = self.archive_cli("archive", manifest, output, report)
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertEqual(json.loads(report.read_bytes())["status"], "passed")
            with zipfile.ZipFile(output) as archive:
                self.assertEqual(archive.read("v1/role/one.txt"), b"ordinary")
            self.assertEqual(compare_snapshot(before)["status"], "passed")
    def test_collision_checked_before_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "raw.txt").write_text("x", encoding="utf-8")
            row = {"name": "same", "directory": str(root)}
            spec = {"groups": [{"label": "v1", "roots": [row, row]}]}
            out = root / "bad.zip"
            with self.assertRaises(ValueError):
                archive_versions(spec, out)
            self.assertFalse(out.exists())

    def test_traversal_rejected_before_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            spec = {"groups": [{"label": "../bad", "roots": [{"name": "x", "directory": str(root)}]}]}
            with self.assertRaises(ValueError):
                archive_versions(spec, root / "bad.zip")

    def test_protection_detects_added_or_changed_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "raw.txt").write_text("x", encoding="utf-8")
            before = snapshot({"roots": [str(root)]})
            (root / "raw.txt").write_text("y", encoding="utf-8")
            self.assertEqual(compare_snapshot(before)["status"], "failed")

    def test_archive_cannot_write_inside_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "raw.txt").write_text("x", encoding="utf-8")
            spec = {"groups": [{"label": "v1", "roots": [{"name": "a", "directory": str(root)}]}]}
            with self.assertRaises(ValueError):
                archive_versions(spec, root / "wrong.zip")
            self.assertFalse((root / "wrong.zip").exists())

    def test_draft_drift_and_batch_resume(self):
        from forge import native
        assets = Path(__file__).resolve().parents[1] / "assets"
        source = assets / "minimal-runnable-example.json"
        cases = assets / "minimal-trigger-cases.json"
        spec = {"roles": [{"id": json.loads(source.read_bytes())["brief"]["id"],
                           "source": str(source), "cases": str(cases)}]}
        with tempfile.TemporaryDirectory() as tmp:
            draft = Path(tmp) / "draft"
            native("draft", "--source", source, "--cases", cases, "--output", draft)
            native("verify-draft", draft)
            (draft / "unplanned.starry").write_bytes(b"extra")
            with self.assertRaises(ValueError):
                native("verify-draft", draft)
            output = Path(tmp) / "batch"
            self.assertFalse(batch_build(spec, output)["roles"][0]["resumed"])
            report = batch_build(spec, output)
            self.assertTrue(report["roles"][0]["resumed"])
            self.assertEqual(report["trigger_cases"], 4)
            self.assertEqual(report["exact_cases"] + report["constraints_cases"], 4)
            self.assertEqual(report["roles"][0]["character_model_review"]["status"], "failed")
            self.assertIn("model_roleplay", report["not_executed"])
            next(output.glob("*.zip")).write_bytes(b"broken")
            with self.assertRaises(zipfile.BadZipFile) as failure:
                batch_build(spec, output)
            self.assertIn("zip", str(failure.exception).lower())


if __name__ == "__main__":
    unittest.main()
