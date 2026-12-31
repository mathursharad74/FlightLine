"""Validate the requirement ledger; never infer feature completion from source names."""
import argparse
from collections import Counter
from datetime import datetime
import hashlib
import json
from pathlib import Path
import sys

ALLOWED = {'OPEN', 'PARTIAL', 'IMPLEMENTED', 'CHECKED', 'BLOCKED'}


def inside(base, value):
    path = (base / value).resolve()
    if not path.is_relative_to(base.resolve()):
        raise ValueError('evidence path escapes project')
    return path


def audit(project, ledger):
    errors, seen = [], set()
    rows = ledger.get('requirements', [])
    if not rows:
        errors.append('No requirements')
    for row in rows:
        rid = row.get('id', '<missing>')
        if rid in seen:
            errors.append(f'{rid}: duplicate ID')
        seen.add(rid)
        for key in ('id', 'domain', 'title', 'acceptance', 'milestone', 'priority', 'source_categories'):
            if not row.get(key):
                errors.append(f'{rid}: missing {key}')
        if row.get('status') not in ALLOWED:
            errors.append(f'{rid}: invalid status')
        if row.get('status') != 'CHECKED':
            continue
        if not row.get('evidence'):
            errors.append(f'{rid}: CHECKED has no evidence')
        for item in row.get('evidence', []):
            try:
                report = json.loads(inside(project, item['report_path']).read_text(encoding='utf-8-sig'))
                assert report['requirement_id'] == rid, 'wrong requirement'
                assert report['passed'] is True, 'report did not pass'
                for key in ('scenario', 'source_revision', 'input_method', 'limitations'):
                    assert key in report, f'missing {key}'
                timestamp = datetime.fromisoformat(report['timestamp_utc'].replace('Z', '+00:00'))
                assert timestamp.tzinfo is not None, 'timestamp needs timezone'
                binary = inside(project, report['binary_path'])
                digest = hashlib.sha256(binary.read_bytes()).hexdigest()
                assert digest == report['binary_sha256'].lower(), 'different binary hash'
                data = inside(project, report['data_manifest_path'])
                assert hashlib.sha256(data.read_bytes()).hexdigest() == report['data_manifest_sha256'].lower(), 'different data manifest'
                for image in report.get('screenshot_paths', []):
                    assert inside(project, image).stat().st_size > 0, 'empty screenshot'
                assert report['exit_code'] == 0, 'nonzero exit'
                assert report.get('reviewer'), 'no review identity'
            except (ValueError, KeyError, OSError, AssertionError, TypeError) as exc:
                errors.append(f'{rid}: invalid evidence: {exc}')
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--domain')
    parser.add_argument('--status', choices=sorted(ALLOWED))
    parser.add_argument('--release-check', action='store_true')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    project = args.project.resolve()
    ledger = json.loads((project / 'Docs/FlightGear-Parity/requirements.json').read_text(encoding='utf-8-sig'))
    errors = audit(project, ledger)
    rows = ledger['requirements']
    selected = [r for r in rows if (not args.domain or r['domain'] == args.domain.upper()) and (not args.status or r['status'] == args.status)]
    summary = dict(total=len(rows), statuses=dict(Counter(r['status'] for r in rows)),
                   selected=[r['id'] for r in selected], schema_and_evidence_errors=errors,
                   required_unmet=[r['id'] for r in rows if r['priority'] == 'required' and r['status'] != 'CHECKED'],
                   complete=not errors and all(r['status'] == 'CHECKED' for r in rows if r['priority'] == 'required'))
    text = json.dumps(summary, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text + '\n', encoding='utf-8')
    print(text)
    return 2 if errors else 1 if args.release_check and not summary['complete'] else 0


if __name__ == '__main__':
    sys.exit(main())
