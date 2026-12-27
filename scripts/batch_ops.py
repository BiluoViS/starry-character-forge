#!/usr/bin/env python3
"""Explicit batch build, protected snapshots and read-only version archives. No auto-discovery."""
from __future__ import annotations
import argparse
import json
import os
import tempfile
import zipfile
from pathlib import Path
import hashlib
import re
from pathlib import PurePosixPath
from forge import native


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def portable(path):
    require(isinstance(path, str) and path, "empty path")
    parts = path.split("/")
    require(not PurePosixPath(path).is_absolute()
            and all(p not in ("", ".", "..") for p in parts)
            and not re.search(r'[\\:\x00-\x1f<>\"|?*]', path)
            and all(not p.endswith((".", " ")) for p in parts),
            f"non-portable path: {path}")
    require(not any(re.fullmatch(r"CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9]",
                                p.split(".")[0], re.I) for p in parts),
            f"reserved path: {path}")
    return path


def legal_id(value):
    require(isinstance(value, str)
            and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", value),
            f"invalid id: {value}")
    return value


def check_tree(root):
    root = Path(root)
    require(root.is_dir() and not root.is_symlink()
            and not getattr(root, "is_junction", lambda: False)(), "expected a real artifact directory")
    seen = set()
    for p in root.rglob("*"):
        require(not p.is_symlink() and not getattr(p, "is_junction", lambda: False)(), f"linked artifact path: {p}")
        if p.is_file():
            name = portable(p.relative_to(root).as_posix())
            require(not re.search(r"(^|/)(__pycache__|\.DS_Store)(/|$)|\.pyc$", name),
                    f"cache in artifact: {name}")
            require(name.lower() not in seen, f"case-colliding artifact: {name}")
            seen.add(name.lower())


def inventory(root):
    root = Path(root)
    require(root.is_absolute(), "explicit absolute directory required")
    check_tree(root)
    return {p.relative_to(root).as_posix(): digest(p.read_bytes())
            for p in sorted(root.rglob("*")) if p.is_file()}


def require_new_outputs(*paths, protected_roots=()):
    resolved = []
    for value in paths:
        if value is None:
            continue
        path = Path(value)
        require(path.is_absolute() and path.parent.is_dir()
                and not path.exists() and not path.is_symlink(),
                "choose a new absolute output path under an existing parent")
        # Treat casing consistently even for data on a Windows mount.
        resolved.append(tuple(part.casefold() for part in path.resolve().parts))
    require(len(resolved) == len(set(resolved)), "output and report must be distinct paths")
    for raw in protected_roots:
        root = Path(raw)
        require(root.is_absolute(), "explicit absolute historical directory required")
        prefix = tuple(part.casefold() for part in root.resolve(strict=True).parts)
        require(all(path[:len(prefix)] != prefix for path in resolved),
                "output or report cannot be inside a selected historical source")


def save_new(path, value):
    path = Path(path)
    require_new_outputs(path)
    with path.open("x", encoding="utf-8", newline="") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def snapshot(spec):
    roots = spec.get("roots", [])
    require(roots and len(roots) == len(set(roots)), "explicit unique roots required")
    return {"schema": "forge_protection_v1", "roots": {root: inventory(root) for root in roots}}


def compare_snapshot(baseline):
    require(baseline.get("schema") == "forge_protection_v1", "unsupported protection baseline")
    require(isinstance(baseline.get("roots"), dict) and baseline["roots"], "empty protection baseline")
    results = []
    for root, old in baseline["roots"].items():
        current = inventory(root)
        drift = sorted(p for p in old.keys() | current.keys() if old.get(p) != current.get(p))
        results.append({"root": root, "files": len(current), "drift": drift})
    return {"status": "failed" if any(r["drift"] for r in results) else "passed", "roots": results}


def batch_build(spec, output):
    output = Path(output)
    require(output.is_absolute() and output.parent.is_dir(), "absolute output with existing parent required")
    version = native("--version")
    rows = spec.get("roles", [])
    require(rows and len({r["id"] for r in rows}) == len(rows), "explicit unique role IDs required")
    for row in rows:
        portable(legal_id(row["id"]))
        root = output / row["id"]
        require(root.exists() == root.with_suffix(".zip").exists(),
                "incomplete previous output; preserve it and choose a new destination")
        for field in ("source", "cases", *(["before"] if row.get("before") else [])):
            p = Path(row[field])
            require(p.is_absolute() and p.is_file() and not p.is_symlink(), "explicit real input file required")
        require(read_json(row["source"])["brief"]["id"] == row["id"], "manifest/source identity mismatch")
    if output.exists():
        check_tree(output)
        allowed = {r["id"] for r in rows} | {r["id"] + ".zip" for r in rows}
        require({p.name for p in output.iterdir()} <= allowed, "unexpected previous output; inspect, do not overwrite")
    else:
        output.mkdir()
    results = []
    for row in rows:
        root = output / row["id"]
        resumed = root.exists()
        if not resumed:
            native("build", "--source", row["source"], "--cases", row["cases"], "--output", root)
        native("verify", root)
        for key, name in (("source", "source.json"), ("cases", "trigger-cases.json")):
            require(read_json(root / "authoring" / name) == read_json(row[key]), "stale input")
        component = read_json(root / "validation.json")["inputs"]["component"]
        require(component and all(version.get(k) == v for k, v in component.items()), "stale tool")
        with zipfile.ZipFile(root.with_suffix(".zip")) as archive:
            expected = {root.name + "/" + k: v for k, v in inventory(root).items()}
            require(len(archive.namelist()) == len(expected) and
                    {name: digest(archive.read(name)) for name in archive.namelist()} == expected,
                    "archive differs from verified package")
        cases = read_json(root / "authoring/trigger-cases.json")["cases"]
        review = read_json(root / "authoring/model-review.json")
        result = {"id": row["id"], "resumed": resumed,
                  "trigger_cases": len(cases),
                  "exact_cases": sum(c["mode"] == "exact" for c in cases),
                  "constraints_cases": sum(c["mode"] == "constraints" for c in cases),
                  "character_model_review": {
                      "status": review["status"], "findings": len(review["findings"]),
                      "pending_semantic_units": len(review.get("pending_semantic_units", []))}}
        if row.get("before"):
            result["impact"] = native("diff", "--before", row["before"], "--after", row["source"])
        results.append(result)
    return {"status": "passed", "roles": results,
            "scope": "offline build/codec/matcher/package",
            "not_executed": ["full_source_semantic_review", "prompt_budget",
                             "model_roleplay", "host_import", "sillytavern_runtime"],
            **{key: sum(row[key] for row in results)
               for key in ("trigger_cases", "exact_cases", "constraints_cases")}}


def archive_versions(spec, destination, *, report=None):
    destination = Path(destination)
    groups = spec.get("groups", [])
    require(groups and len({g["label"].casefold() for g in groups}) == len(groups), "unique explicit version groups required")
    require_new_outputs(destination, report,
                        protected_roots=[row["directory"] for group in groups
                                         for row in group.get("roots", [])])
    entries = []
    selected_inventories = []
    stats = []
    for group in groups:
        label = portable(group["label"])
        roots = group.get("roots", [])
        require(roots, "empty archive group")
        count = 0
        identities = []
        for row in roots:
            prefix = portable(label + "/" + row["name"])
            root = Path(row["directory"])
            inv = inventory(root)
            require(inv, "empty selected directory")
            selected_inventories.append((root, inv))
            for rel, expected in inv.items():
                entries.append((portable(prefix + "/" + rel), root / rel, expected))
            count += len(inv)
            if row.get("role_id"):
                identities.append(legal_id(row["role_id"]))
        require(len(identities) == len(set(identities)), "duplicate role directory in a version group")
        stats.append({"label": label, "role_directory_snapshots": len(identities), "files": count})
    names = [name for name, _, _ in entries]
    folded_names = {name.casefold() for name in names}
    require(len(names) == len(folded_names), "archive member collision; retain source-specific subdirectories")
    for name in folded_names:
        parts = name.split("/")
        require(all("/".join(parts[:i]) not in folded_names for i in range(1, len(parts))),
                "archive file/directory member collision; retain source-specific subdirectories")
    # Validate complete scope BEFORE creating any archive, then publish verified bytes exclusively.
    with tempfile.TemporaryDirectory(prefix="forge-archive-", dir=destination.parent) as temp:
        stage = Path(temp) / "archive.zip"
        with zipfile.ZipFile(stage, "x", compression=zipfile.ZIP_DEFLATED) as archive:
            for name, file, expected in entries:
                payload = file.read_bytes()
                require(digest(payload) == expected, "selected source changed during archive")
                info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o100644 << 16
                archive.writestr(info, payload)
        with zipfile.ZipFile(stage) as archive:
            require(archive.testzip() is None and set(archive.namelist()) == set(names), "archive CRC or inventory mismatch")
            for name, file, expected in entries:
                require(digest(archive.read(name)) == expected and digest(file.read_bytes()) == expected,
                        "archive/source byte drift")
        for root, baseline in selected_inventories:
            require(inventory(root) == baseline, "selected source inventory changed during archive")
        # Same-filesystem hard link is atomic and refuses an existing destination on all supported OSs.
        os.link(stage, destination)
    return {"status": "passed", "archive": str(destination), "sha256": digest(destination.read_bytes()),
            "groups": stats, "members": len(entries),
            "role_directory_snapshots": sum(s["role_directory_snapshots"] for s in stats),
            "unique_roles": len({r["role_id"] for g in groups for r in g["roots"] if r.get("role_id")}),
            "scope": spec.get("scope_note", "Only explicitly selected groups; not all intermediate history."),
            "meaning": "Read-only original bytes; file count and .starry count are not role count."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["snapshot", "check-protection", "build", "archive"])
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    try:
        spec = read_json(args.manifest)
        if args.command == "snapshot":
            require_new_outputs(args.output, args.report, protected_roots=spec.get("roots", []))
            result = snapshot(spec)
            save_new(args.output, result)
        elif args.command == "check-protection":
            require_new_outputs(args.output, args.report, protected_roots=spec.get("roots", {}))
            result = compare_snapshot(spec)
            save_new(args.output, result)
        elif args.command == "build":
            require_new_outputs(args.report)
            result = batch_build(spec, args.output)
        else:
            result = archive_versions(spec, args.output, report=args.report)
        if args.report:
            save_new(args.report, result)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return int(result.get("status") == "failed")
    except (ValueError, KeyError, TypeError, OSError, zipfile.BadZipFile) as error:
        print("batch-ops: " + str(error))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
