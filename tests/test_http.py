from http.client import HTTPConnection
import json
from pathlib import Path
import sys
import threading
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import Handler, ThreadingHTTPServer, SESSIONS, SESSION_LOCK


class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=3)

    def req(self, path, data=None, cookie=None, extra=None):
        conn = HTTPConnection('127.0.0.1', self.port, timeout=15)
        headers = {'Origin': f'http://127.0.0.1:{self.port}', 'Content-Type': 'application/json', 'X-GreenSkill': '1'}
        if cookie:
            headers['Cookie'] = cookie
        headers.update(extra or {})
        conn.request('GET' if data is None else 'POST', path, None if data is None else json.dumps(data), headers)
        r = conn.getresponse()
        body = r.read()
        result = r.status, dict(r.getheaders()), body
        conn.close()
        return result

    def test_static_csp_no_external_assets(self):
        status, headers, body = self.req('/')
        self.assertEqual(status, 200)
        self.assertIn("script-src 'self'", headers['Content-Security-Policy'])
        self.assertIn('DENY', headers['X-Frame-Options'])
        self.assertNotIn(b'<script src="https:', body)

    def test_path_traversal_not_served(self):
        for p in ['/../app.py', '/.claude/skills/greenskill-analyser/SKILL.md', '/%2e%2e/app.py']:
            self.assertEqual(self.req(p)[0], 404)

    def test_host_rebinding_rejected(self):
        self.assertEqual(self.req('/api/state', extra={'Host': 'evil.invalid'})[0], 403)

    def test_csrf_origin_rejected(self):
        self.assertEqual(self.req('/api/mission', {'scenario': 'heat'}, extra={'Origin': 'https://evil.invalid'})[0], 403)

    def test_missing_custom_header_rejected(self):
        self.assertEqual(self.req('/api/mission', {'scenario': 'heat'}, extra={'X-GreenSkill': ''})[0], 403)

    def test_sessions_isolated(self):
        _, h1, _ = self.req('/api/state')
        _, h2, _ = self.req('/api/state')
        c1, c2 = h1['Set-Cookie'].split(';')[0], h2['Set-Cookie'].split(';')[0]
        self.assertNotEqual(c1, c2)
        self.assertIn('HttpOnly', h1['Set-Cookie'])
        self.assertEqual(self.req('/api/mission', {'scenario': 'heat'}, c1)[0], 200)
        m1 = json.loads(self.req('/api/state', cookie=c1)[2])['mission']
        m2 = json.loads(self.req('/api/state', cookie=c2)[2])['mission']
        self.assertEqual(m1['scenario'], 'heat')
        self.assertEqual(m2['scenario'], 'normal')

    def test_checklist_and_alarm(self):
        _, h, _ = self.req('/api/state')
        c = h['Set-Cookie'].split(';')[0]
        for i in range(4):
            status, _, body = self.req('/api/mission', {'check': i, 'value': True}, c)
            self.assertEqual(status, 200)
        self.assertTrue(json.loads(body)['ready'])
        _, _, body = self.req('/api/mission', {'scenario': 'battery'}, c)
        self.assertFalse(json.loads(body)['ready'])

    def test_invalid_actions_rejected(self):
        for bad in [{'scenario': []}, {'check': True, 'value': True}, {'check': 99, 'value': True}, {'scenario': 'evil'}, {'path': 'C:/'}]:
            self.assertEqual(self.req('/api/mission', bad)[0], 400)

    def test_live_audit_fixed_scope(self):
        status, _, body = self.req('/api/analyse', {})
        self.assertEqual(status, 200)
        self.assertFalse(json.loads(body)['stats']['source_code_executed'])
        self.assertEqual(self.req('/api/analyse', {'path': '../'})[0], 400)

    def test_unknown_route(self):
        self.assertEqual(self.req('/api/anything', {})[0], 404)

    def test_offline_freezes_last_received_values_and_timestamp(self):
        _, h, _ = self.req('/api/state')
        c = h['Set-Cookie'].split(';')[0]
        self.req('/api/mission', {'scenario': 'heat'}, c)
        _, _, first = self.req('/api/mission', {'scenario': 'offline'}, c)
        _, _, again = self.req('/api/state', cookie=c)
        m1, m2 = json.loads(first), json.loads(again)['mission']
        self.assertEqual(m1['last_signal'], m2['last_signal'])
        self.assertEqual(m1['cards'], m2['cards'])
        self.assertEqual(next(x['value'] for x in m2['cards'] if x['id'] == 'temp'), 47)

    def test_custom_analysis_detects_loop_without_executing(self):
        source = 'raise RuntimeError("NEVER_EXECUTE")\nfor x in xs:\n for y in ys:\n  pass\n'
        status, _, body = self.req('/api/analyse-code', {'source': source, 'filename': 'test.py'})
        result = json.loads(body)
        self.assertEqual(status, 200)
        self.assertTrue(result['valid'])
        self.assertIn('GS002', {f['rule'] for f in result['findings']})
        self.assertFalse(result['source_executed'])
        self.assertFalse(result['source_saved'])
        self.assertIsNone(result['measured_gain'])
        self.assertNotIn('NEVER_EXECUTE', body.decode())

    def test_custom_analysis_reports_syntax_line(self):
        status, _, body = self.req('/api/analyse-code', {'source': 'def broken(', 'filename': 'test.py'})
        result = json.loads(body)
        self.assertEqual(status, 200)
        self.assertFalse(result['valid'])
        self.assertEqual(result['line'], 1)

    def test_custom_analysis_rejects_empty_and_wrong_types(self):
        for source in ['', '  ', None, [], 42]:
            with self.subTest(source=source):
                self.assertEqual(self.req('/api/analyse-code', {'source': source, 'filename': 'test.py'})[0], 400)

    def test_custom_analysis_rejects_paths_and_non_python(self):
        for filename in ['../file.py', '/file.py', 'x.js', 'C:/file.py', '<script>.py', None]:
            with self.subTest(filename=filename):
                self.assertEqual(self.req('/api/analyse-code', {'source': 'x=1', 'filename': filename})[0], 400)

    def test_custom_analysis_enforces_utf8_byte_limit(self):
        self.assertEqual(self.req('/api/analyse-code', {'source': '#' + 'é' * 33000, 'filename': 'test.py'})[0], 400)

    def test_custom_analysis_rejects_extra_fields(self):
        self.assertEqual(self.req('/api/analyse-code', {'source': 'x=1', 'filename': 'test.py', 'command': 'evil'})[0], 400)

    def test_custom_analysis_protected_against_cross_site(self):
        self.assertEqual(self.req('/api/analyse-code', {'source': 'x=1', 'filename': 'test.py'}, extra={'Origin': 'https://evil.invalid'})[0], 403)

    def test_custom_analysis_does_not_confuse_comment_with_code(self):
        status, _, body = self.req('/api/analyse-code', {'source': '# for x in xs: requests.get(x)\nx = 1\n', 'filename': 'test.py'})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)['findings'], [])


if __name__ == '__main__':
    unittest.main(verbosity=2)
