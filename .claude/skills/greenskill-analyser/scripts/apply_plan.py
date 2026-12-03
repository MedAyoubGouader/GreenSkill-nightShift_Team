#!/usr/bin/env python3
"""Preview/apply ONE explicit, hash-locked Python patch. Never runs project code."""
import argparse
import ast
import difflib
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import sys
import tempfile

from greenskill import MAX_FILE, SKIP_DIRS, is_link, sensitive


def prepare(root, plan):
    root = Path(root).absolute()
    if not root.is_dir() or is_link(root) or any(is_link(p) for p in root.parents):
        raise ValueError("Racine invalide ou liée")
    root = root.resolve()
    if not isinstance(plan, dict) or set(plan) != {"path", "sha256", "replacements"}:
        raise ValueError("Plan attendu : path, sha256, replacements uniquement")
    rel = plan["path"]
    if not isinstance(rel, str) or '\\' in rel or ':' in rel or '\x00' in rel:
        raise ValueError("Chemin relatif POSIX requis")
    p = PurePosixPath(rel)
    if p.is_absolute() or not p.parts or '..' in p.parts or p.suffix != '.py':
        raise ValueError("Chemin Python invalide")
    if any(part in SKIP_DIRS or sensitive(Path(part)) for part in p.parts):
        raise ValueError("Chemin protégé")
    target = root.joinpath(*p.parts)
    current = root
    for part in p.parts:
        current /= part
        if is_link(current):
            raise ValueError("Liens et jonctions interdits")
    if not target.is_file() or target.stat().st_size > MAX_FILE:
        raise ValueError("Cible absente ou trop grande")
    data = target.read_bytes()
    if hashlib.sha256(data).hexdigest() != plan["sha256"]:
        raise ValueError("Empreinte différente : recréer le plan sur le fichier actuel")
    if b'\x00' in data:
        raise ValueError("Fichier binaire")
    source = data.decode("utf-8")
    replacements = plan["replacements"]
    if not isinstance(replacements, list) or not 1 <= len(replacements) <= 20:
        raise ValueError("1 à 20 remplacements requis")
    updated = source
    for change in replacements:
        if not isinstance(change, dict) or set(change) != {"old", "new"}:
            raise ValueError("Chaque remplacement exige old et new")
        old, new = change["old"], change["new"]
        if not isinstance(old, str) or not isinstance(new, str) or not old or old == new:
            raise ValueError("Remplacement vide, identique ou invalide")
        if updated.count(old) != 1:
            raise ValueError("Le texte à remplacer doit apparaître exactement une fois")
        updated = updated.replace(old, new, 1)
    encoded = updated.encode("utf-8")
    if len(encoded) > MAX_FILE:
        raise ValueError("Résultat trop volumineux")
    ast.parse(encoded, filename=rel)  # Syntax only; no import or execution.
    diff = ''.join(difflib.unified_diff(source.splitlines(True), updated.splitlines(True), fromfile=f"a/{rel}", tofile=f"b/{rel}"))
    return target, data, encoded, diff


def apply(root, plan, write=False):
    target, original, updated, diff = prepare(root, plan)
    if not write:
        return {"status": "preview", "diff": diff, "tests_run": False}
    # A single-file atomic replacement. Backup creation is exclusive.
    # Not a sandbox against a concurrent hostile filesystem writer (documented).
    backup = target.with_name(target.name + '.greenskill-original')
    with backup.open('xb') as stream:
        stream.write(original)
    temp = None
    try:
        if target.read_bytes() != original or is_link(target):
            raise ValueError("La cible a changé pendant la correction")
        fd, temp = tempfile.mkstemp(prefix='.greenskill-', suffix='.tmp', dir=target.parent)
        with os.fdopen(fd, 'wb') as stream:
            stream.write(updated)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temp, target.stat().st_mode)
        os.replace(temp, target)
        temp = None
    finally:
        if temp is not None:
            Path(temp).unlink(missing_ok=True)
    return {"status": "applied_unverified", "path": plan["path"], "backup": backup.name, "sha256_after": hashlib.sha256(updated).hexdigest(), "tests_run": False, "diff": diff}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root')
    p.add_argument('plan')
    p.add_argument('--write', action='store_true', help='Appliquer explicitement ; sinon afficher uniquement le diff')
    a = p.parse_args()
    try:
        plan_path = Path(a.plan)
        if is_link(plan_path) or plan_path.stat().st_size > 1024 * 1024:
            raise ValueError("Plan lié ou trop volumineux")
        result = apply(a.root, json.loads(plan_path.read_text(encoding='utf-8-sig')), a.write)
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0
    except (OSError, ValueError, TypeError, KeyError, SyntaxError, UnicodeError, json.JSONDecodeError) as exc:
        print(f"GreenSkill : {exc}", file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
