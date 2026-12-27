#!/usr/bin/env python3
"""Anonymous ledger/batch/gate contracts, not roleplay or a semantic accuracy test."""
import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from semantic_review import audit, initialize, impact, sha, targets, save_new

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


if __name__ == "__main__":
    unittest.main()
