#!/usr/bin/env python3
"""GreenSkill Studio — laboratoire local, sans dépendance ni service externe."""
from __future__ import annotations
import argparse
import ast
import hashlib
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import re
from pathlib import Path
import secrets
import sys
import threading
import time
from urllib.parse import urlsplit
import webbrowser

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / '.claude/skills/greenskill-analyser/scripts'))
from greenskill import scan, load_policy, Visitor
from demo.benchmark import run_benchmark
from national_prototype.mission import build_cards

SESSION_LOCK = threading.Lock()
BENCH_LOCK = threading.Lock()
SESSIONS = {}
STATIC = {'/': ('web/index.html', 'text/html; charset=utf-8'), '/app.js': ('web/app.js', 'text/javascript; charset=utf-8'), '/style.css': ('web/studio.css', 'text/css; charset=utf-8')}


def analyse_text(source, filename):
    """Analyse en mémoire : aucune écriture, import ou exécution de la source."""
    if not isinstance(source, str) or not source.strip():
        raise ValueError('Ajoutez du code Python avant de lancer l’analyse.')
    if len(source.encode('utf-8')) > 65536:
        raise ValueError('Le fichier doit rester inférieur ou égal à 64 Kio.')
    if not isinstance(filename, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}\.py', filename):
        raise ValueError('Nom de fichier Python invalide.')
    started = time.perf_counter()
    try:
        tree = ast.parse(source, filename=filename)
        digest = hashlib.sha256(source.encode('utf-8')).hexdigest()
        visitor = Visitor(tree, filename, digest, load_policy())
        visitor.visit(tree)
    except SyntaxError as exc:
        return {'valid': False, 'error': 'Syntaxe Python invalide.', 'line': exc.lineno, 'findings': []}
    except (RecursionError, MemoryError):
        raise ValueError('Structure trop complexe pour cette analyse limitée.')
    return {'valid': True, 'filename': filename, 'sha256': digest, 'findings': visitor.findings, 'lines': len(source.splitlines()), 'elapsed_ms': round((time.perf_counter()-started)*1000, 2), 'coverage': 'partial_limit_reached' if len(visitor.findings) >= 300 else 'single_file_python_ast', 'source_executed': False, 'source_saved': False, 'measured_gain': None}


def new_mission():
    return {'scenario': 'normal', 'checks': [False] * 4, 'last_signal': time.time(), 'readings': {'radio': 86, 'water': 8.5, 'temp': 29}, 'events': [{'time': time.time(), 'text': 'Mission de démonstration initialisée.'}]}


def public_mission(m):
    now = time.time()
    connected = m['scenario'] != 'offline'
    if connected:
        m['last_signal'] = now
    equipment = [{'id': 'radio', 'label': 'Batterie radio'}, {'id': 'water', 'label': 'Réserve d’eau'}, {'id': 'temp', 'label': 'Température'}]
    values = [{'id': name, 'value': value} for name, value in m['readings'].items()]
    result = build_cards(equipment, values)
    alerts = []
    if m['scenario'] == 'battery':
        alerts.append('Radio à 12 % : recharge à vérifier avant la sortie.')
    if m['scenario'] == 'heat':
        alerts.append('Scénario de forte chaleur : revoir la préparation de la sortie.')
    if not connected:
        alerts.append('Communication interrompue : le QG ne reçoit plus de nouveaux relevés.')
    ready = all(m['checks']) and not alerts
    return {'scenario': m['scenario'], 'checks': list(m['checks']), 'connected': connected, 'last_signal': m['last_signal'], 'cards': result['cards'], 'operations': result['operations'], 'alerts': alerts, 'ready': ready, 'events': list(reversed(m['events'][-20:])), 'simulated': True}


class Handler(BaseHTTPRequestHandler):
    server_version = 'GreenSkillLocal/1.0'
    sys_version = ''

    def log_message(self, fmt, *args):
        pass  # Ne pas enregistrer URL, cookies ou données de session.

    def host_valid(self):
        port = self.server.server_address[1]
        return self.headers.get('Host') in {f'127.0.0.1:{port}', f'localhost:{port}'}

    def respond(self, status, body, content_type='application/json; charset=utf-8', cookie=None):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Content-Security-Policy', "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        if cookie:
            self.send_header('Set-Cookie', f'greenskill_session={cookie}; HttpOnly; SameSite=Strict; Path=/; Max-Age=7200')
        self.end_headers()
        self.wfile.write(body)

    def session(self):
        c = SimpleCookie()
        try:
            c.load(self.headers.get('Cookie', ''))
            token = c['greenskill_session'].value if 'greenskill_session' in c else ''
        except Exception:
            token = ''
        now = time.time()
        for key in list(SESSIONS):
            if now - SESSIONS[key]['touched'] > 7200:
                del SESSIONS[key]
        if token in SESSIONS:
            SESSIONS[token]['touched'] = now
            return token, None
        if len(SESSIONS) >= 32:
            raise ValueError('Trop de sessions locales ; réessayer plus tard')
        token = secrets.token_urlsafe(32)
        SESSIONS[token] = {'touched': now, 'mission': new_mission()}
        return token, token

    def do_GET(self):
        if not self.host_valid():
            return self.respond(403, {'error': 'Hôte non autorisé'})
        path = urlsplit(self.path).path
        if path == '/api/health':
            return self.respond(200, {'product': 'greenskill-studio', 'version': '1.0.0'})
        if path in STATIC:
            name, mime = STATIC[path]
            return self.respond(200, (ROOT / name).read_bytes(), mime)
        if path == '/api/state':
            with SESSION_LOCK:
                try:
                    token, cookie = self.session()
                    mission = public_mission(SESSIONS[token]['mission'])
                except ValueError as exc:
                    return self.respond(503, {'error': str(exc)})
            result_path = ROOT / 'evidence/benchmark.json'
            result = json.loads(result_path.read_text(encoding='utf-8')) if result_path.exists() else None
            quality = ROOT / 'evidence/test-summary.json'
            tests = json.loads(quality.read_text(encoding='utf-8')) if quality.exists() else None
            return self.respond(200, {'benchmark': result, 'mission': mission, 'tests': tests}, cookie=cookie)
        if path == '/api/integration':
            base = ROOT / 'evidence/integration'
            data = {name: json.loads((base / f'{name}.json').read_text(encoding='utf-8')) for name in ('before', 'after', 'receipt')}
            data['diff'] = (base / 'correction.diff').read_text(encoding='utf-8')
            return self.respond(200, data)
        if path == '/api/skill':
            text = (ROOT / '.claude/skills/greenskill-analyser/SKILL.md').read_text(encoding='utf-8')
            return self.respond(200, {'content': text})
        return self.respond(404, {'error': 'Ressource introuvable'})

    def do_POST(self):
        port = self.server.server_address[1]
        if not self.host_valid() or self.headers.get('Origin') not in {f'http://127.0.0.1:{port}', f'http://localhost:{port}'} or self.headers.get('X-GreenSkill') != '1':
            return self.respond(403, {'error': 'Origine ou en-tête de protection invalide'})
        if self.headers.get('Content-Type', '').split(';')[0].strip().lower() != 'application/json':
            return self.respond(415, {'error': 'JSON requis'})
        try:
            path = urlsplit(self.path).path
            size = int(self.headers.get('Content-Length', '0'))
            limit = 400000 if path == '/api/analyse-code' else 8192
            if not 0 < size <= limit:
                return self.respond(413, {'error': 'Requête trop volumineuse ou vide'})
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                raise ValueError('Objet JSON requis')
        except (ValueError, UnicodeError):
            return self.respond(400, {'error': 'JSON invalide'})
        path = urlsplit(self.path).path
        if path == '/api/analyse-code':
            if set(data) != {'source', 'filename'}:
                return self.respond(400, {'error': 'Un contenu Python et un nom de fichier sont requis.'})
            if not BENCH_LOCK.acquire(blocking=False):
                return self.respond(409, {'error': 'Une analyse est déjà en cours. Réessayez dans un instant.'})
            try:
                return self.respond(200, analyse_text(data['source'], data['filename']))
            except (ValueError, TypeError, UnicodeError) as exc:
                return self.respond(400, {'error': str(exc)})
            finally:
                BENCH_LOCK.release()
        if path == '/api/mission':
            with SESSION_LOCK:
                try:
                    token, cookie = self.session()
                except ValueError as exc:
                    return self.respond(503, {'error': str(exc)})
                m = SESSIONS[token]['mission']
                if set(data) == {'scenario'} and isinstance(data['scenario'], str) and data['scenario'] in {'normal', 'heat', 'battery', 'offline'}:
                    # Capture the last successful reception before simulating a loss.
                    if m['scenario'] != 'offline':
                        m['last_signal'] = time.time()
                    m['scenario'] = data['scenario']
                    if data['scenario'] != 'offline':
                        m['readings'] = {'radio': 12 if data['scenario'] == 'battery' else 86, 'water': 8.5, 'temp': 47 if data['scenario'] == 'heat' else 29}
                    message = {'normal': 'Conditions normales rétablies.', 'heat': 'Scénario de forte chaleur activé.', 'battery': 'Batterie faible simulée.', 'offline': 'Perte de communication simulée.'}[data['scenario']]
                elif set(data) == {'check', 'value'} and type(data['check']) is int and 0 <= data['check'] < 4 and type(data['value']) is bool:
                    m['checks'][data['check']] = data['value']
                    message = f"Checklist : élément {data['check'] + 1} {'vérifié' if data['value'] else 'à vérifier'}."
                else:
                    return self.respond(400, {'error': 'Action non reconnue'})
                m['events'].append({'time': time.time(), 'text': message})
                m['events'] = m['events'][-100:]
                return self.respond(200, public_mission(m), cookie=cookie)
        if path in {'/api/benchmark', '/api/analyse'}:
            if data:
                return self.respond(400, {'error': 'Cette action n’accepte aucun chemin ni commande'})
            if not BENCH_LOCK.acquire(blocking=False):
                return self.respond(409, {'error': 'Une analyse est déjà en cours'})
            try:
                if path == '/api/analyse':
                    return self.respond(200, scan(ROOT / 'national_prototype', load_policy(ROOT / 'demo/mission-policy.json')))
                result = run_benchmark()
                output = ROOT / 'evidence/benchmark.json'
                temp = output.with_suffix('.tmp')
                temp.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
                temp.replace(output)
                return self.respond(200, result)
            finally:
                BENCH_LOCK.release()
        return self.respond(404, {'error': 'Action introuvable'})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--port', type=int, default=8765)
    p.add_argument('--no-browser', action='store_true')
    a = p.parse_args()
    try:
        server = ThreadingHTTPServer(('127.0.0.1', a.port), Handler)
    except OSError:
        print('Port indisponible. Essayer : python app.py --port 8766')
        return 2
    server.daemon_threads = True
    url = f'http://127.0.0.1:{server.server_address[1]}'
    print(f'GreenSkill Studio : {url}\nLocal uniquement. Ctrl+C pour arrêter.', flush=True)
    if not a.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
