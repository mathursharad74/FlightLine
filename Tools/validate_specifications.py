"""Validate documentary trace integrity; deliberately does not certify game behavior."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re


def slug(heading: str) -> str:
    return re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")


def validate(project: Path) -> dict:
    base = project / "Docs/FlightGear-Parity"
    specs = base / "Specifications"
    errors: list[str] = []
    parents = json.loads((base / "requirements.json").read_text(encoding="utf-8-sig"))["requirements"]
    rows = json.loads((specs / "traceability.json").read_text(encoding="utf-8"))["parents"]
    system = json.loads((specs / "system-requirements.json").read_text(encoding="utf-8"))["requirements"]
    documents = {p.name: p.read_text(encoding="utf-8") for p in specs.glob("*.md")}
    procedures = set(re.findall(r"^## (V-[A-Z]+)$", documents["VERIFICATION.md"], re.M))
    decisions = set(re.findall(r"\| (D-\d{3}) \|", documents["DECISIONS.md"]))
    interfaces = set(re.findall(r"^## (ICD-\d{2}):", documents["INTERFACES.md"], re.M))
    system_ids = {r["id"] for r in system}
    parent_index = {r["id"]: r for r in parents}
    if len(parent_index) != len(parents):
        errors.append("Duplicate parent requirement ID")
    actual_ids = Counter(r["parent_id"] for r in rows)
    if set(actual_ids) != set(parent_index):
        errors.append("Trace parent IDs differ from authoritative requirements")
    if any(count != 1 for count in actual_ids.values()):
        errors.append("Trace contains duplicate parent IDs")
    if len(system_ids) != len(system):
        errors.append("Duplicate system requirement ID")
    table = re.findall(r"^\| (SYS-\d{3}) \| (.+?) \| (V-[A-Z]+) \|$", documents["SYSTEM.md"], re.M)
    if [(r["id"], r["shall"], r["verification"]) for r in system] != table:
        errors.append("System JSON differs from normative Markdown table")

    def target_exists(target: str, owner: str) -> None:
        filename, _, anchor = target.partition("#")
        candidate = (specs / filename).resolve()
        if not candidate.is_relative_to(project.resolve()):
            errors.append(f"{owner}: link escapes project: {target}")
            return
        if not candidate.is_file():
            errors.append(f"{owner}: missing link {target}")
            return
        if anchor:
            headings = re.findall(r"^#{1,6} (.+)$", candidate.read_text(encoding="utf-8-sig"), re.M)
            if anchor not in {slug(h) for h in headings}:
                errors.append(f"{owner}: missing anchor {target}")

    for row in rows:
        label = row["parent_id"]
        parent = parent_index.get(label)
        if parent and row.get("binding_parent_acceptance") != parent["acceptance"]:
            errors.append(f"{label}: parent acceptance drift")
        if row.get("classification") != "TARGET" or row.get("execution_status") != "NOT_RUN":
            errors.append(f"{label}: documentary trace misrepresents execution")
        if not row.get("boundary_or_failure_fixture", "").strip():
            errors.append(f"{label}: missing individual fixture")
        target_exists(row["detailed_contract"], label)
        for field, allowed in [("system_requirements", system_ids), ("verification", procedures),
                               ("interface_dependencies", interfaces), ("open_decisions", decisions)]:
            if field != "open_decisions" and not row.get(field):
                errors.append(f"{label}: empty {field}")
            for value in row.get(field, []):
                if value not in allowed:
                    errors.append(f"{label}: unresolved {field} {value}")
    for row in system:
        if row["verification"] not in procedures:
            errors.append(f"{row['id']}: unresolved procedure")
    for filename, content in documents.items():
        for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", content):
            if "://" not in target:
                target_exists(target, filename)
    counts = Counter(r["status"] for r in parents)
    status = json.loads((base / "STATUS.json").read_text(encoding="utf-8-sig"))
    for name in ("checked", "partial", "open"):
        if status[name] != counts[name.upper()]:
            errors.append(f"STATUS.json {name} disagrees with requirements")
    return {
        "scope": "Document structure and trace integrity only; no simulator tests executed",
        "passed": not errors,
        "parent_count": len(parents),
        "traced_parent_count": len(rows),
        "individual_fixture_count": sum(bool(r.get("boundary_or_failure_fixture")) for r in rows),
        "system_requirement_count": len(system),
        "interface_contract_count": len(interfaces),
        "verification_procedure_count": len(procedures),
        "unresolved_decision_count": len(decisions),
        "implementation_status_counts": dict(counts),
        "errors": errors,
        "document_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                            for p in sorted(specs.iterdir()) if p.suffix in (".md", ".json")
                            and p.name != "REVIEW.json"},
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = validate(args.project)
    if args.output:
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "document_sha256"}, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
