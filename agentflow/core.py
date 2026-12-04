"""Validate portable handoffs without calling an AI service or executing artifacts."""
from pathlib import Path, PurePosixPath
import hashlib
import json
import re
from datetime import datetime, timezone

VERSION = 1
STAGES = ("research", "build", "review", "ready")
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}\Z")
DIGEST = re.compile(r"[0-9a-f]{64}\Z")

class ValidationError(ValueError):
    pass

def require(condition, message):
    if not condition:
        raise ValidationError(message)

def artifact_path(root, name):
    require(isinstance(name, str) and bool(name), "artifact path must be a string")
    p = PurePosixPath(name)
    require(not p.is_absolute() and '..' not in p.parts and '\\' not in name
            and ':' not in name and p.as_posix() == name and name != '.',
            f"unsafe or noncanonical artifact path: {name}")
    root = Path(root).resolve()
    candidate = root.joinpath(*p.parts)
    require(all(not parent.is_symlink() for parent in [candidate, *candidate.parents]
                if parent != root and root in parent.parents), f"symlink forbidden: {name}")
    path = candidate.resolve()
    require(path.is_relative_to(root) and path.is_file(), f"missing or unsafe artifact: {name}")
    return path

def digest(path):
    h = hashlib.sha256()
    size = 0
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
            size += len(chunk)
    return h.hexdigest(), size

def build_manifest(root, run_id, agent, stage, paths, checks, notes=""):
    artifacts = []
    for name in paths:
        sha, size = digest(artifact_path(root, name))
        artifacts.append({"path": name, "sha256": sha, "bytes": size})
    manifest = {"schema_version": VERSION, "run_id": run_id, "agent": agent,
                "stage": stage, "created_at": datetime.now(timezone.utc).isoformat(),
                "artifacts": artifacts, "checks": checks, "notes": notes}
    validate_manifest(manifest, root)
    return manifest

def validate_manifest(m, root):
    require(isinstance(m, dict), "manifest must be an object")
    require(type(m.get('schema_version')) is int and m['schema_version'] == VERSION, "unsupported schema")
    for key in ('run_id', 'agent'):
        require(isinstance(m.get(key), str) and ID.fullmatch(m[key]), f"invalid {key}")
    require(m.get('stage') in STAGES, "invalid stage")
    require(isinstance(m.get('created_at'), str), "missing created_at")
    try:
        dt = datetime.fromisoformat(m['created_at'])
        require(dt.tzinfo is not None, "timestamp must include timezone")
    except ValueError as exc:
        raise ValidationError("invalid timestamp") from exc
    require(isinstance(m.get('notes'), str), "notes must be a string")
    require(isinstance(m.get('artifacts'), list) and m['artifacts'], "at least one artifact required")
    seen = set()
    for a in m['artifacts']:
        require(isinstance(a, dict), "invalid artifact entry")
        name = a.get('path')
        path = artifact_path(root, name)
        require(name not in seen, f"duplicate artifact: {name}")
        seen.add(name)
        require(isinstance(a.get('sha256'), str) and DIGEST.fullmatch(a['sha256']), "invalid digest")
        require(type(a.get('bytes')) is int and a['bytes'] >= 0, "invalid byte count")
        require(digest(path) == (a['sha256'], a['bytes']), f"artifact integrity mismatch: {name}")
    checks = m.get('checks')
    require(isinstance(checks, dict) and bool(checks), "at least one check required")
    for key, value in checks.items():
        require(isinstance(key, str) and ID.fullmatch(key), "invalid check name")
        require(value in ('pass', 'fail', 'pending'), "invalid check status")
    return m

def gate(m, root, required_checks=()):
    validate_manifest(m, root)
    require(m['stage'] in ('review', 'ready'), "review or ready stage required")
    require(all(v == 'pass' for v in m['checks'].values()), "failed or pending checks")
    require(all(m['checks'].get(k) == 'pass' for k in required_checks), "required check missing")
    return True

def verify_transition(previous, current, root):
    validate_manifest(previous, root)
    validate_manifest(current, root)
    require(previous['run_id'] == current['run_id'], "run ID mismatch")
    require(STAGES.index(current['stage']) == STAGES.index(previous['stage']) + 1,
            "stage must advance exactly one step")
    if current['stage'] == 'ready':
        gate(previous, root)
        gate(current, root, previous['checks'])
        require(previous['agent'] != current['agent'], "ready handoff requires a distinct agent label")
        require(previous['artifacts'] == current['artifacts'], "reviewed artifacts changed; review again")
    return True

def read_manifest(path):
    with Path(path).open(encoding='utf-8') as f:
        return json.load(f)

def write_manifest(path, manifest):
    # Exclusive creation prevents accidentally overwriting earlier handoffs.
    with Path(path).open('x', encoding='utf-8') as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
        f.write('\n')
