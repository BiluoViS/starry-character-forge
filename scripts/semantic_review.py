#!/usr/bin/env python3
"""External semantic review ledger. Integrity and coverage, never automatic truth judgment."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path


import datetime as dt

def timestamp(value):
    try:
        return dt.datetime.fromisoformat(value).utcoffset() is not None
    except (TypeError, ValueError):
        return False


def sha(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":")).encode()).hexdigest()


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save_new(path, value):
    path = Path(path)
    if not path.parent.is_dir() or path.exists():
        raise ValueError("choose a new file under an existing parent")
    with path.open("x", encoding="utf-8", newline="") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def esc(value):
    return str(value).replace("~", "~0").replace("/", "~1")


def targets(source):
    """Current authored text, including undeclared semantic mirrors; raw quotes excluded."""
    result = {}
    skip = {"run", "review", "revision_notes", "open_questions"}
    def walk(value, pointer):
        if isinstance(value, str) and value.strip():
            result[pointer] = value
        elif isinstance(value, dict):
            if "$ref" in value:
                return
            for key, item in value.items():
                if key not in skip and not key.endswith("_ids") and key not in {
                        "id", "schema", "scope", "disposition", "origin", "kind", "purpose",
                        "event_key", "subject_sha256", "version", "review_note", "note", "status", "basis"}:
                    walk(item, pointer + "/" + esc(key))
        elif isinstance(value, list):
            for index, item in enumerate(value):
                walk(item, pointer + "/" + str(index))
    # Enumerate authored semantic surfaces, not container metadata or provenance.
    # A $ref is already represented by its unique source unit above the projection.
    for uid, unit in source["units"].items():
        for field in ("text", "scope"):
            walk(unit.get(field), "/units/" + esc(uid) + "/" + field)
    for field in ("name", "work", "originality_statement", "timeline", "user_identity",
                  "relationship", "shared_history", "experience"):
        walk(source["brief"].get(field), "/brief/" + field)
    for field in ("name", "nickname", "description", "personality", "scenario", "system_prompt",
                  "post_history_instructions", "first_mes", "mes_example", "alternate_greetings",
                  "group_only_greetings", "creator_notes", "tags"):
        walk(source["card"]["data"].get(field), "/card/data/" + field)
    for cid, condition in source.get("conditions", {}).items():
        for field in ("label", "requires"):
            walk(condition.get(field), "/conditions/" + esc(cid) + "/" + field)
    for index, book in enumerate(source.get("worldbooks", [])):
        data = book["data"]
        pointer = "/worldbooks/" + str(index) + "/data"
        for field in ("name", "description"):
            walk(data.get(field), pointer + "/" + field)
        for entry_index, entry in enumerate(data.get("entries", [])):
            entry_pointer = pointer + "/entries/" + str(entry_index)
            for field in ("comment", "keys", "secondary_keys", "content"):
                walk(entry.get(field), entry_pointer + "/" + field)
    walk(source.get("profile", {}), "/profile")
    for field in ("contexts", "patterns", "expression", "tensions", "tests"):
        walk(source.get("modeling", {}).get(field, []), "/modeling/" + field)
    return result


def initialize(source):
    return {"schema": "forge_semantic_ledger_v1", "source_sha256": sha(source),
            "scope": "full", "target_inventory": {p: sha(t) for p, t in targets(source).items()},
            "coverage": [], "claims": [], "readings": [], "sweeps": [],
            "entry_review": {"status": "not_executed"},
            "meaning": "Empty plan; not a semantic review or an automatic atomization result."}


def impact(before, after, ledger=None):
    from tempfile import TemporaryDirectory
    from forge import native
    with TemporaryDirectory(prefix="forge-impact-") as directory:
        a, b = (Path(directory) / name for name in ("before.json", "after.json"))
        save_new(a, before)
        save_new(b, after)
        delta = native("diff", "--before", a, "--after", b)
    old, new = targets(before), targets(after)
    changed = {p for p in old.keys() | new.keys() if old.get(p) != new.get(p)}
    affected = changed | {"/units/" + esc(u) + "/text" for u in delta["impacted_units"]}
    # Authored claim links may join distinct paraphrases without a depends_on edge.
    for claim in (ledger or {}).get("claims", []):
        locations = {m["pointer"] for m in claim.get("mentions", [])}
        if locations & affected:
            affected |= locations
    # Repeat to close overlapping semantic groups.
    while True:
        more = set(affected)
        for claim in (ledger or {}).get("claims", []):
            locations = {m["pointer"] for m in claim.get("mentions", [])}
            if locations & affected:
                more |= locations
        if more == affected:
            break
        affected = more
    groups = [claim["id"] for claim in (ledger or {}).get("claims", [])
              if {m["pointer"] for m in claim.get("mentions", [])} & affected]
    candidates = []
    evidence_ids = set(delta["changed_evidence"])
    for source in (before, after):
        for uid, unit in source["units"].items():
            if "/units/" + esc(uid) + "/text" in affected:
                evidence_ids |= set(unit.get("evidence_ids", []))
    for uid, unit in after["units"].items():
        pointer = "/units/" + esc(uid) + "/text"
        if pointer not in affected and evidence_ids & set(unit.get("evidence_ids", [])):
            candidates.append({"pointer": pointer, "reason": "shared_evidence_not_semantic_equivalence"})
    return {"schema": "forge_semantic_impact_v1", "before_sha256": sha(before),
            "after_sha256": sha(after), "changed_targets": sorted(changed),
            "required_review_targets": sorted(affected & new.keys()),
            "removed_targets": sorted(affected - new.keys()), "semantic_groups": groups,
            "candidates": candidates,
            "required_search_domains": ["units", "brief", "card", "conditions", "worldbooks", "profile", "modeling"],
            "meaning": "Declared dependencies and manual claim groups only. Search all domains for unlinked paraphrases; candidates are not errors."}


def audit(source, ledger, before=None, evidence_roots=()):

    if ledger.get("schema") != "forge_semantic_ledger_v1":
        raise ValueError("unsupported semantic ledger")
    texts = targets(source)
    findings = []
    def gap(code, pointer, reason):
        findings.append({"code": code, "at": pointer, "reason": reason})
    if ledger.get("source_sha256") != sha(source):
        gap("stale-ledger", "/", "Source changed; do not repair by updating its hash alone.")
    inventory = ledger.get("target_inventory", {})
    if not inventory:
        gap("empty-review-scope", "/", "No authored targets selected; cannot claim a completed review.")
    expected = {p: sha(t) for p, t in texts.items()}
    if ledger.get("scope") not in {"full", "targeted"}:
        raise ValueError("scope must be full or targeted")
    if ledger["scope"] == "full" and inventory != expected:
        gap("inventory-incomplete", "/", "Full scope must enumerate every current authored target.")
    for p, digest in inventory.items():
        if expected.get(p) != digest:
            gap("target-stale", p, "Missing target or different current text.")
    readings = {}
    ev = {e["id"]: e for e in source["evidence"]}
    roots = []
    for root in evidence_roots:
        path = Path(root)
        if not path.is_absolute() or not path.is_dir() or path.is_symlink() or getattr(path, "is_junction", lambda: False)():
            raise ValueError("explicit real absolute evidence directory required")
        roots.append(path.resolve(strict=True))
    for reading in ledger.get("readings", []):
        rid = reading["id"]
        if rid in readings:
            raise ValueError("duplicate reading id")
        readings[rid] = reading
        if reading.get("status") != "reviewed":
            gap("reading-pending", rid, "Record actual reading scope and conclusion.")
            continue
        if not reading.get("reviewer") or not timestamp(reading.get("read_at")) or not reading.get("read_scope"):
            gap("reading-incomplete", rid, "Reviewer, timezone timestamp and read scope required.")
        eid = reading.get("evidence_id")
        if eid not in ev or reading.get("evidence_sha256") != sha(ev.get(eid)):
            gap("reading-evidence-stale", rid, "Evidence excerpt or locator changed.")
            continue
        raw = Path(reading.get("file", ""))
        if not raw.is_absolute() or not roots:
            gap("reading-file-unverified", rid, "Explicit absolute file and allowed evidence root required.")
            continue
        try:
            resolved = raw.resolve(strict=True)
            if not any(resolved.is_relative_to(r) for r in roots) or raw.is_symlink():
                raise ValueError("file outside allowed roots or linked")
            payload = resolved.read_bytes()
            if hashlib.sha256(payload).hexdigest() != reading.get("file_sha256"):
                raise ValueError("raw file fingerprint changed")
            body = payload.decode(reading.get("encoding", "utf-8"), errors="strict")
            if "".join(ev[eid]["excerpt"].split()) not in "".join(body.split()):
                raise ValueError("quote absent from raw file")
        except (OSError, UnicodeError, ValueError) as error:
            gap("reading-file-unverified", rid, str(error))
    claims = {}
    mentions = {}
    for claim in ledger.get("claims", []):
        cid = claim["id"]
        if cid in claims:
            raise ValueError("duplicate claim id")
        claims[cid] = claim
        for field in ("statement", "speaker", "actor", "object", "timeline", "condition",
                      "quantifier", "causality", "epistemic_status", "event_key", "branch", "action_state"):
            if not isinstance(claim.get(field), str) or not claim[field].strip():
                gap("claim-incomplete", cid, "Specify " + field + " or explicitly unknown/not applicable.")
        if claim.get("adjudication") not in {"supported", "bounded_inference", "original", "policy", "pending", "rejected"}:
            raise ValueError("unknown adjudication")
        if claim.get("adjudication") in {"pending", "rejected"}:
            gap("claim-unresolved", cid, "Pending/rejected current claims cannot close review.")
        if claim.get("adjudication") in {"supported", "bounded_inference"} and not claim.get("reading_ids"):
            gap("claim-no-reading", cid, "Factual and inferred claims require actual supporting readings.")
        for rid in claim.get("reading_ids", []) + claim.get("counter_reading_ids", []):
            if rid not in readings:
                raise ValueError("unknown reading")
        counter = claim.get("counter_decision", {})
        if not counter.get("search_scope") or not counter.get("reason") or counter.get("action") not in {
                "retain", "narrow", "split", "downgrade", "remove", "pending"}:
            gap("counterdecision-missing", cid, "Search scope, action and concrete rationale required.")
        if counter.get("action") == "pending":
            gap("counterdecision-pending", cid, "Counterevidence not adjudicated.")
        for mention in claim.get("mentions", []):
            p, start, end = mention["pointer"], mention["start"], mention["end"]
            if p not in texts or not isinstance(start, int) or not isinstance(end, int) or not 0 <= start < end <= len(texts[p]):
                raise ValueError("invalid mention range")
            if texts[p][start:end] != mention.get("text") or sha(texts[p]) != mention.get("target_sha256"):
                gap("mention-stale", p, "Review must address exact current text, including unchanged downstream.")
            if mention.get("status") != "reviewed" or not mention.get("finding") or not mention.get("reviewer") or not timestamp(mention.get("reviewed_at")):
                gap("mention-pending", p, "Actual per-mention judgment required.")
            mentions.setdefault(p, []).append((start, end))
        if not claim.get("mentions"):
            gap("claim-no-mention", cid, "Link current authored surfaces, not just a conceptual assertion.")
    coverage = {}
    for row in ledger.get("coverage", []):
        p = row["pointer"]
        if p in coverage:
            raise ValueError("duplicate coverage target")
        coverage[p] = row
        if p not in inventory:
            raise ValueError("coverage outside declared scope")
        if row.get("status") != "reviewed" or row.get("target_sha256") != expected.get(p) or not row.get("atomization_note") or not row.get("reviewer") or not timestamp(row.get("reviewed_at")):
            gap("coverage-pending", p, "Confirm current segmentation, reviewer and timestamp.")
        covered = set()
        for start, end in mentions.get(p, []):
            covered.update(range(start, end))
        if any(i not in covered for i, char in enumerate(texts[p]) if not char.isspace()):
            gap("uncovered-text", p, "Some non-whitespace text has no adjudicated claim mention.")
    for p in inventory:
        if p not in coverage:
            gap("coverage-missing", p, "Not reviewed; unit-level reviewed is insufficient.")
    review = ledger.get("entry_review", {})
    if review.get("status") != "reviewed" or not review.get("reviewer") or not timestamp(review.get("reviewed_at")):
        gap("entry-review-pending", "entry_review", "Initial identity, relationship and opening need joint review.")
    for field in ("history_basis", "no_reintroduction", "no_replayed_event", "user_agency", "occupation_not_only_entry"):
        if not review.get(field):
            gap("entry-review-incomplete", "entry_review", "Specify conclusion for " + field)
    delta = impact(before, source, ledger) if before is not None else None
    if delta:
        for p in delta["required_review_targets"]:
            if p not in inventory:
                gap("impact-outside-review", p, "Required changed/downstream target omitted.")
        sweeps = {s.get("domain"): s for s in ledger.get("sweeps", [])}
        for domain in delta["required_search_domains"]:
            s = sweeps.get(domain, {})
            if s.get("status") != "reviewed" or not s.get("method") or not s.get("finding") or s.get("source_sha256") != sha(source) or not s.get("reviewer") or not timestamp(s.get("reviewed_at")):
                gap("semantic-sweep-missing", domain, "Search unlinked paraphrases, not only declared dependencies.")
    return {"status": "failed" if findings else "passed", "scope": ledger["scope"],
            "meaning": "Ledger coverage and evidence byte integrity; does not certify atomization, human judgment or character truth.",
            "source_sha256": sha(source), "targets": len(inventory), "claims": len(claims),
            "findings": findings, "impact": delta}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["init", "audit", "impact"])
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--ledger", type=Path)
    parser.add_argument("--before", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--evidence-root", action="append", default=[], type=Path)
    args = parser.parse_args()
    try:
        source = load(args.source)
        ledger = load(args.ledger) if args.ledger else None
        before = load(args.before) if args.before else None
        if args.command == "init":
            result = initialize(source)
        elif args.command == "impact":
            if before is None:
                raise ValueError("impact needs --before")
            result = impact(before, source, ledger)
        else:
            if ledger is None:
                raise ValueError("audit needs --ledger")
            result = audit(source, ledger, before, args.evidence_root)
        if args.output:
            save_new(args.output, result)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return int(args.command == "audit" and result["status"] != "passed")
    except (ValueError, KeyError, TypeError, OSError) as error:
        print("semantic-review: " + str(error))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
