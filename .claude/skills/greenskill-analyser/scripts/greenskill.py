#!/usr/bin/env python3
"""GreenSkill: bounded, read-only Python AST triage. Standard library only."""
from __future__ import annotations

import argparse
import ast
import hashlib
import html
import json
import os
from pathlib import Path
import stat
import sys
import time

VERSION = "1.0.0"
SKIP_DIRS = {".git", ".claude", ".venv", "venv", "env", "node_modules", "vendor", "dist", "build", "__pycache__", ".pytest_cache", "reports", "evidence", "site-packages"}
SECRET_NAMES = {"secrets.py", "credentials.py", "settings_local.py", "config_private.py"}
MAX_FILE = 512 * 1024
MAX_TOTAL = 12 * 1024 * 1024
MAX_FILES = 500
MAX_ENTRIES = 20000
MAX_FINDINGS = 300
NETWORK = {"requests.get", "requests.post", "requests.put", "requests.delete", "requests.request", "httpx.get", "httpx.post", "httpx.request", "urllib.request.urlopen"}
RULES = {
    "GS001": ("Appel réseau dans une boucle", "network", "Vérifier l'identité des requêtes, les effets de bord, les droits et la fraîcheur. Envisager déduplication, API groupée ou cache borné par utilisateur. Ne pas simplement paralléliser."),
    "GS002": ("Parcours imbriqué", "cpu", "Vérifier la taille des collections, l'ordre et les doublons. Envisager un index local construit une fois ; préserver le premier résultat et les valeurs absentes."),
    "GS003": ("Concaténation répétée de chaînes", "cpu-memory", "Mesurer sur le runtime cible avant de changer. Une liste puis join peut augmenter la mémoire ; un flux peut convenir si le contrat le permet."),
    "GS004": ("Entrée/sortie dans une boucle", "io", "Vérifier si la lecture peut être déplacée hors boucle ou l'écriture regroupée sans modifier durabilité, rotation et fraîcheur."),
    "GS005": ("Chargement complet d'un flux", "memory", "Vérifier le volume et le besoin d'accès aléatoire. Envisager une itération ou des blocs en maintenant la durée de vie et la fermeture du fichier."),
    "GS006": ("Accumulation dans une collection persistante", "memory", "Vérifier la durée de vie et la rétention. Envisager une fenêtre d'affichage bornée sans supprimer l'archive requise."),
}
DEFAULT_POLICY = {"critical_paths": [], "max_staleness_ms": None, "max_alert_delay_ms": None, "preserve_archive": True, "isolate_users": True}


def is_link(path: Path) -> bool:
    """Reject symbolic links, Windows junctions and other reparse points."""
    s = path.lstat()
    return stat.S_ISLNK(s.st_mode) or bool(getattr(s, "st_file_attributes", 0) & 0x400)


def sensitive(path: Path) -> bool:
    n = path.name.lower()
    return n.startswith(".") or n in SECRET_NAMES or any(x in n for x in ("secret", "credential", "private_key", "token")) or n.endswith((".pem", ".key", ".p12"))


def fullname(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = fullname(node.value)
        return f"{base}.{node.attr}" if base else ""
    return ""


class Visitor(ast.NodeVisitor):
    def __init__(self, tree, rel, digest, policy):
        self.rel, self.digest, self.policy = rel, digest, policy
        self.stack, self.findings, self.aliases = [], [], {}
        self.globals = {t.id for n in tree.body if isinstance(n, ast.Assign) and isinstance(n.value, (ast.List, ast.Dict, ast.Set)) for t in n.targets if isinstance(t, ast.Name)}
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                for a in n.names:
                    self.aliases[a.asname or a.name.split('.')[0]] = a.name if a.asname else a.name.split('.')[0]
            elif isinstance(n, ast.ImportFrom) and n.module:
                for a in n.names:
                    self.aliases[a.asname or a.name] = f"{n.module}.{a.name}"
        self.seen = set()

    def visit(self, node):
        self.stack.append(node)
        super().visit(node)
        self.stack.pop()

    def context(self):
        parents = self.stack[:-1]
        # A function declared inside a loop is not itself executed by that loop.
        boundary = max((i for i, n in enumerate(parents) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef))), default=-1)
        return parents[boundary + 1:]

    def loops(self):
        return [n for n in self.context() if isinstance(n, (ast.For, ast.AsyncFor, ast.While, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp))]

    def add(self, rule, node, confidence="medium"):
        key = (rule, node.lineno)
        if key in self.seen or len(self.findings) >= MAX_FINDINGS:
            return
        self.seen.add(key)
        title, resource, advice = RULES[rule]
        critical = any(self.rel.startswith(p) for p in self.policy["critical_paths"])
        self.findings.append({"id": f"{self.rel}:{node.lineno}:{rule}", "rule": rule, "title": title, "path": self.rel, "line": node.lineno, "end_line": getattr(node, "end_lineno", node.lineno), "resource": resource, "confidence": confidence, "status": "review_required", "file_sha256": self.digest, "critical_path": critical, "decision": "guarded_review" if critical else "review", "advice": advice, "required_checks": ["équivalence fonctionnelle", "isolation des utilisateurs", "fraîcheur et délai des alertes", "mesure avant/après"], "measured_gain": None})

    def visit_Call(self, node):
        raw = fullname(node.func)
        parts = raw.split('.')
        resolved = '.'.join([self.aliases.get(parts[0], parts[0]), *parts[1:]])
        if self.loops() and resolved in NETWORK:
            self.add("GS001", node)
        if self.loops() and (raw == "open" or raw.endswith((".read_text", ".write_text", ".read_bytes", ".write_bytes"))):
            self.add("GS004", node)
        if isinstance(node.func, ast.Attribute) and node.func.attr in {"read", "readlines"} and not node.args and not node.keywords:
            self.add("GS005", node, "low")
        if isinstance(node.func, ast.Attribute) and node.func.attr in {"append", "extend", "update", "add"} and isinstance(node.func.value, ast.Name) and node.func.value.id in self.globals:
            self.add("GS006", node, "low")
        self.generic_visit(node)

    def visit_For(self, node):
        if self.loops():
            self.add("GS002", node, "low")
        self.generic_visit(node)

    visit_AsyncFor = visit_For

    def visit_comprehension_container(self, node):
        if self.loops() or len(node.generators) > 1:
            self.add("GS002", node, "low")
        self.generic_visit(node)

    visit_ListComp = visit_comprehension_container
    visit_SetComp = visit_comprehension_container
    visit_DictComp = visit_comprehension_container
    visit_GeneratorExp = visit_comprehension_container

    def visit_AugAssign(self, node):
        if self.loops() and isinstance(node.op, ast.Add) and isinstance(node.target, ast.Name):
            scope = next((n for n in reversed(self.stack[:-1]) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Module))), None)
            known_string = scope is not None and any(isinstance(n, ast.Assign) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str) and n.lineno < node.lineno and any(isinstance(t, ast.Name) and t.id == node.target.id for t in n.targets) for n in ast.walk(scope))
            if known_string:
                self.add("GS003", node, "low")
        self.generic_visit(node)


def load_policy(path=None):
    p = dict(DEFAULT_POLICY)
    if path:
        source = Path(path)
        if is_link(source) or source.stat().st_size > 65536:
            raise ValueError("Politique liée ou trop volumineuse")
        supplied = json.loads(source.read_text(encoding="utf-8-sig"))
        if not isinstance(supplied, dict) or set(supplied) - set(p):
            raise ValueError("Champs de politique inconnus")
        p.update(supplied)
    if not isinstance(p["critical_paths"], list) or any(not isinstance(x, str) or not x or '\\' in x or x.startswith('/') or '..' in x.split('/') for x in p["critical_paths"]):
        raise ValueError("critical_paths doit contenir des préfixes relatifs avec /")
    for k in ("max_staleness_ms", "max_alert_delay_ms"):
        if p[k] is not None and (type(p[k]) is not int or p[k] <= 0):
            raise ValueError(f"{k} doit être un entier positif ou null")
    for k in ("preserve_archive", "isolate_users"):
        if type(p[k]) is not bool:
            raise ValueError(f"{k} doit être booléen")
    return p


def scan(target, policy=None):
    start = time.perf_counter()
    raw = Path(target).absolute()
    if is_link(raw):
        raise ValueError("La cible ne doit pas être un lien ou une jonction")
    # Reject linked ancestors too; resolving first would conceal them.
    if any(is_link(p) for p in raw.parents):
        raise ValueError("Un parent de la cible est un lien ou une jonction")
    root = raw.resolve()
    if not root.exists():
        raise ValueError("Cible introuvable")
    if root.is_dir() and (root.name in SKIP_DIRS or sensitive(root)):
        raise ValueError("Dossier protégé exclu de l'analyse")
    policy = load_policy() if policy is None else policy
    base = root if root.is_dir() else root.parent
    report = {"tool": "GreenSkill", "version": VERSION, "language": "Python AST", "mode": "read-only", "policy": policy, "findings": [], "warnings": [], "stats": {"files_scanned": 0, "bytes_scanned": 0, "entries_seen": 0}, "limits": {"max_file_bytes": MAX_FILE, "max_total_bytes": MAX_TOTAL, "max_files": MAX_FILES, "max_entries": MAX_ENTRIES, "max_findings": MAX_FINDINGS}, "coverage": "complete_within_declared_scope", "disclaimer": "Pistes à confirmer par Claude et des tests. Aucun gain énergétique ou carbone mesuré. Aucun code du projet exécuté. Les autres langages nécessitent une revue manuelle."}
    def warn(kind, p):
        if len(report["warnings"]) < 100:
            report["warnings"].append({"kind": kind, "path": p})
    pending = [root]
    while pending:
        if report["stats"]["entries_seen"] >= MAX_ENTRIES or report["stats"]["files_scanned"] >= MAX_FILES or report["stats"]["bytes_scanned"] >= MAX_TOTAL or len(report["findings"]) >= MAX_FINDINGS:
            report["coverage"] = "partial_limit_reached"
            warn("scan_limit", ".")
            break
        p = pending.pop()
        report["stats"]["entries_seen"] += 1
        rel = p.relative_to(base).as_posix() or "."
        try:
            if is_link(p):
                warn("link_skipped", rel)
                continue
            if p.is_dir():
                if p != root and (p.name in SKIP_DIRS or sensitive(p)):
                    continue
                # Do not materialize an unbounded directory listing.
                with os.scandir(p) as entries:
                    for entry in entries:
                        if len(pending) + report["stats"]["entries_seen"] >= MAX_ENTRIES:
                            report["coverage"] = "partial_limit_reached"
                            warn("directory_entry_limit", rel)
                            break
                        pending.append(Path(entry.path))
                continue
            if sensitive(p) or p.suffix != ".py":
                continue
            size = p.stat().st_size
            if size > MAX_FILE or report["stats"]["bytes_scanned"] + size > MAX_TOTAL:
                warn("file_size_limit", rel)
                report["coverage"] = "partial_files_skipped"
                continue
            # Source is never emitted to reports, and never imported/executed.
            with p.open("rb") as stream:
                data = stream.read(MAX_FILE + 1)
            if len(data) > MAX_FILE:
                warn("file_grew", rel)
                report["coverage"] = "partial_files_skipped"
                continue
            report["stats"]["files_scanned"] += 1
            report["stats"]["bytes_scanned"] += len(data)
            tree = ast.parse(data, filename=rel)
            v = Visitor(tree, rel, hashlib.sha256(data).hexdigest(), policy)
            v.visit(tree)
            report["findings"].extend(v.findings[:MAX_FINDINGS-len(report["findings"])])
            if len(report['findings']) >= MAX_FINDINGS:
                report['coverage'] = 'partial_limit_reached'
                warn('findings_limit', rel)
        except (OSError, SyntaxError, ValueError, LookupError, UnicodeError, RecursionError, MemoryError) as exc:
            warn(type(exc).__name__, rel)
            report["coverage"] = "partial_files_skipped"
    report["findings"].sort(key=lambda f: (f["path"], f["line"], f["rule"]))
    report["stats"]["elapsed_ms"] = round((time.perf_counter() - start) * 1000, 3)
    report["stats"]["findings"] = len(report["findings"])
    report["stats"]["source_code_executed"] = False
    return report


def render_html(report):
    e = lambda x: html.escape(str(x), quote=True)
    rows = ''.join(f'<tr><td><strong>{e(f["rule"])}</strong><br>{e(f["title"])}</td><td>{e(f["path"])}:{f["line"]}</td><td>{e(f["resource"])}</td><td>{e(f["confidence"])}</td><td>{"Critique : revue renforcée" if f["critical_path"] else "À examiner"}</td><td>{e(f["advice"])}</td></tr>' for f in report['findings'])
    return f'''<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src 'none'; base-uri 'none'; form-action 'none'"><title>GreenSkill · Diagnostic</title><style>body{{font:16px system-ui;background:#101c18;color:#eef8f0;margin:0}}main{{max-width:1150px;margin:auto;padding:40px 24px}}h1{{font-size:44px;margin-bottom:8px}}.tag{{color:#9ee6b0}}.cards{{display:flex;gap:16px;flex-wrap:wrap;margin:28px 0}}.card{{background:#1b3027;border:1px solid #365445;padding:20px;border-radius:12px;flex:1}}.card b{{font-size:30px;display:block}}table{{border-collapse:collapse;width:100%;font-size:14px}}th,td{{padding:14px;text-align:left;border-bottom:1px solid #365445;vertical-align:top}}.scroll{{overflow:auto}}p{{line-height:1.6}}footer{{color:#b6c9bd;margin-top:24px}}</style><main><div class="tag">GREEN SKILL / DIAGNOSTIC LOCAL / v{VERSION}</div><h1>Optimiser avec des preuves.</h1><p>Analyse statique Python, sans exécuter le projet. Chaque signalement est une hypothèse à vérifier.</p><div class="cards"><div class="card"><b>{report['stats']['files_scanned']}</b>fichiers analysés</div><div class="card"><b>{len(report['findings'])}</b>pistes à examiner</div><div class="card"><b>0</b>gain inventé</div></div><p>Couverture : {e(report['coverage'])}. Avertissements : {len(report['warnings'])}.</p><div class="scroll"><table><thead><tr><th>Signalement</th><th>Localisation</th><th>Ressource</th><th>Confiance</th><th>Décision</th><th>Prochaine vérification</th></tr></thead><tbody>{rows or '<tr><td colspan="6">Aucun motif détecté dans le périmètre couvert. Cela ne prouve pas une absence de gaspillage.</td></tr>'}</tbody></table></div><footer>{e(report['disclaimer'])}<p>Aucun extrait de code dans ce rapport. Aucun appel réseau par l'analyseur. Les mesures avant/après sont un livrable distinct.</p></footer></main></html>'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", help="Dossier ou fichier Python à examiner")
    parser.add_argument("--policy", help="Politique JSON choisie explicitement")
    parser.add_argument("--output", help="Nouveau dossier de rapport (ne doit pas exister)")
    args = parser.parse_args()
    try:
        report = scan(args.target, load_policy(args.policy))
        if args.output:
            out = Path(args.output)
            out.mkdir(parents=True, exist_ok=False)
            (out / "diagnostic.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
            (out / "diagnostic.html").write_text(render_html(report), encoding="utf-8")
            print(f"Rapport : {out.absolute() / 'diagnostic.html'}")
        else:
            print(json.dumps(report, ensure_ascii=True, indent=2))
        return 0
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
        print(f"GreenSkill : {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
