import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / '.claude/skills/greenskill-analyser/scripts'))
import greenskill
from greenskill import load_policy, render_html, scan
from apply_plan import apply
from mission_guard import evaluate
from demo import before, after
from national_prototype import mission


class ScannerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, text, name='app.py'):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding='utf-8')
        return p

    def rules(self, text):
        return {f['rule'] for f in scan(self.write(text))['findings']}

    def test_network_loop_alias(self):
        self.assertIn('GS001', self.rules('import requests as r\nfor x in items:\n r.get(x)\n'))

    def test_network_comprehension(self):
        self.assertIn('GS001', self.rules('from httpx import get as fetch\nresult = [fetch(x) for x in items]\n'))

    def test_network_single_call_clean(self):
        self.assertNotIn('GS001', self.rules('import requests\nr = requests.get(url)\n'))

    def test_dict_get_not_network(self):
        self.assertNotIn('GS001', self.rules('for x in xs:\n d.get(x)\n'))

    def test_deferred_function_not_loop(self):
        self.assertNotIn('GS001', self.rules('import requests\nfor x in xs:\n def later():\n  return requests.get(url)\n'))

    def test_nested_loop(self):
        self.assertIn('GS002', self.rules('for x in xs:\n for y in ys:\n  consume(x,y)\n'))

    def test_nested_generator(self):
        self.assertIn('GS002', self.rules('for x in xs:\n y=next((z for z in zs if z.id==x),None)\n'))

    def test_simple_loop_clean(self):
        self.assertEqual(self.rules('for x in xs:\n print(x)\n'), set())

    def test_string_accumulation(self):
        self.assertIn('GS003', self.rules('s=""\nfor x in xs:\n s += str(x)\n'))

    def test_numeric_accumulation_clean(self):
        self.assertNotIn('GS003', self.rules('s=0\nfor x in xs:\n s += x\n'))

    def test_io_loop(self):
        self.assertIn('GS004', self.rules('for x in xs:\n with open(x) as f:\n  pass\n'))

    def test_bulk_read(self):
        self.assertIn('GS005', self.rules('data = f.read()\n'))

    def test_chunk_read_clean(self):
        self.assertNotIn('GS005', self.rules('data = f.read(4096)\n'))

    def test_persistent_collection(self):
        self.assertIn('GS006', self.rules('history=[]\ndef record(x):\n history.append(x)\n'))

    def test_comments_and_strings_ignored(self):
        self.assertEqual(self.rules('# for x in xs: requests.get(x)\ns = "requests.get(x)"\n'), set())

    def test_no_project_execution(self):
        marker = self.root / 'EXECUTED'
        self.write(f'raise RuntimeError("do not execute")\nopen({str(marker)!r},"w").write("bad")\n')
        result = scan(self.root)
        self.assertFalse(marker.exists())
        self.assertFalse(result['stats']['source_code_executed'])

    def test_secrets_and_dependencies_excluded(self):
        for name in ['secrets.py', 'my_token.py', '.env.py', '.git/private.py', 'node_modules/bad.py']:
            self.write('raise RuntimeError("PRIVATE_MARKER")', name)
        self.write('x=1')
        result = scan(self.root)
        self.assertEqual(result['stats']['files_scanned'], 1)
        self.assertNotIn('PRIVATE_MARKER', json.dumps(result))

    def test_invalid_syntax_reported(self):
        self.write('def broken(')
        result = scan(self.root)
        self.assertEqual(result['coverage'], 'partial_files_skipped')
        self.assertEqual(result['warnings'][0]['kind'], 'SyntaxError')

    def test_file_limit(self):
        self.write('x=1', 'a.py')
        self.write('x=2', 'b.py')
        with mock.patch.object(greenskill, 'MAX_FILES', 1):
            self.assertIn('partial', scan(self.root)['coverage'])

    def test_size_limit(self):
        self.write('#' + 'x' * 100)
        with mock.patch.object(greenskill, 'MAX_FILE', 20):
            self.assertEqual(scan(self.root)['stats']['files_scanned'], 0)

    def test_html_escapes_untrusted_names(self):
        result = scan(self.write('for x in xs:\n for y in ys:\n  pass\n'))
        result['findings'][0]['path'] = '<script>alert(1)</script>'
        rendered = render_html(result)
        self.assertNotIn('<script>', rendered)
        self.assertIn('&lt;script&gt;', rendered)
        self.assertIn('Content-Security-Policy', rendered)

    def test_policy_marks_critical(self):
        p = load_policy()
        p['critical_paths'] = ['app.py']
        result = scan(self.write('for x in xs:\n for y in ys:\n  pass\n'), p)
        self.assertTrue(result['findings'][0]['critical_path'])


class PatchTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.file = self.root / 'app.py'
        self.file.write_bytes(b'x = 1\r\n')
        self.plan = {'path': 'app.py', 'sha256': hashlib.sha256(self.file.read_bytes()).hexdigest(), 'replacements': [{'old': 'x = 1', 'new': 'x = 2'}]}

    def tearDown(self):
        self.tmp.cleanup()

    def test_preview_no_write(self):
        self.assertEqual(apply(self.root, self.plan)['status'], 'preview')
        self.assertEqual(self.file.read_bytes(), b'x = 1\r\n')

    def test_write_backup_and_newlines(self):
        self.assertEqual(apply(self.root, self.plan, True)['status'], 'applied_unverified')
        self.assertEqual(self.file.read_bytes(), b'x = 2\r\n')
        self.assertEqual((self.root / 'app.py.greenskill-original').read_bytes(), b'x = 1\r\n')

    def test_stale_hash_refused(self):
        self.file.write_text('x=99')
        with self.assertRaises(ValueError):
            apply(self.root, self.plan, True)
        self.assertEqual(self.file.read_text(), 'x=99')

    def test_traversal_absolute_and_secret_refused(self):
        for path in ['../app.py', '/app.py', 'C:/app.py', 'a\\app.py', '.git/app.py', 'secrets.py']:
            with self.subTest(path=path), self.assertRaises((ValueError, OSError)):
                apply(self.root, {**self.plan, 'path': path}, True)

    def test_ambiguous_match_refused(self):
        self.plan['replacements'][0]['old'] = ' '
        with self.assertRaises(ValueError):
            apply(self.root, self.plan, True)

    def test_invalid_syntax_no_changes(self):
        self.plan['replacements'][0]['new'] = 'def broken('
        with self.assertRaises(SyntaxError):
            apply(self.root, self.plan, True)
        self.assertFalse((self.root / 'app.py.greenskill-original').exists())

    def test_backup_collision_preserved(self):
        backup = self.root / 'app.py.greenskill-original'
        backup.write_text('previous backup')
        with self.assertRaises(FileExistsError):
            apply(self.root, self.plan, True)
        self.assertEqual(backup.read_text(), 'previous backup')
        self.assertEqual(self.file.read_bytes(), b'x = 1\r\n')

    def test_symlink_refused_when_supported(self):
        link = self.root / 'link.py'
        try:
            link.symlink_to(self.file)
        except OSError:
            self.skipTest('Création de symlinks non autorisée sur ce Windows')
        with self.assertRaises(ValueError):
            apply(self.root, {**self.plan, 'path': 'link.py'}, True)


class MissionTests(unittest.TestCase):
    def setUp(self):
        self.policy = load_policy(ROOT / 'demo/mission-policy.json')

    def test_guard_rejects_stale_global_cache(self):
        p = json.loads((ROOT / 'demo/unsafe-proposal.json').read_text())
        self.assertEqual(evaluate(self.policy, p)['decision'], 'reject')

    def test_guard_missing_guarantees(self):
        self.assertEqual(evaluate(self.policy, {'kind': 'cache'})['decision'], 'reject')

    def test_guard_eligible_not_verified(self):
        p = json.loads((ROOT / 'demo/safe-proposal.json').read_text())
        result = evaluate(self.policy, p)
        self.assertEqual(result['decision'], 'eligible_for_testing')
        self.assertFalse(result['runtime_verified'])

    def test_guard_protects_archive(self):
        self.assertEqual(evaluate(self.policy, {'kind': 'retention', 'preserve_archive': False})['decision'], 'reject')

    def test_bad_policy_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'p.json'
            for bad in [{'command': 'evil'}, {'max_staleness_ms': True}, {'critical_paths': ['../']}, {'isolate_users': 'false'}]:
                p.write_text(json.dumps(bad))
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    load_policy(p)

    def test_index_duplicates_missing_order_and_no_mutation(self):
        equipment = [{'id': 'b', 'label': 'B'}, {'id': 'a', 'label': 'A'}, {'id': 'none', 'label': 'Absent'}, {'id': 'b', 'label': 'B2'}]
        values = [{'id': 'a', 'value': 1}, {'id': 'b', 'value': 2}, {'id': 'b', 'value': 99}]
        original = copy.deepcopy((equipment, values))
        expected = before.build_cards(equipment, values)['cards']
        self.assertEqual(after.build_cards(equipment, values)['cards'], expected)
        self.assertEqual(mission.build_cards(equipment, values)['cards'], expected)
        self.assertEqual((equipment, values), original)

    def test_empty_index(self):
        self.assertEqual(after.build_cards([], [])['cards'], [])
        self.assertEqual(mission.build_cards([], [])['cards'], [])

    def test_snapshots_user_isolation_and_empty(self):
        calls = []
        def provider(user):
            calls.append(user)
            return {'radio': user}
        self.assertEqual(after.collect_snapshots([], provider, 'A'), [])
        self.assertEqual(calls, [])
        self.assertEqual(after.collect_snapshots(['radio'], provider, 'A'), ['A'])
        self.assertEqual(after.collect_snapshots(['radio'], provider, 'B'), ['B'])
        self.assertEqual(calls, ['A', 'B'])

    def test_snapshot_missing_key_preserved(self):
        for fn in [before.collect_snapshots, after.collect_snapshots]:
            with self.assertRaises(KeyError):
                fn(['absent'], lambda _: {}, 'A')

    def test_history_archive_and_boundary(self):
        for events, window in [([], 3), ([1], 3), ([1,2,3,4], 2), ([1,2], 1)]:
            original = list(events)
            self.assertEqual(before.visible_history(events, window), after.visible_history(events, window))
            self.assertEqual(events, original)

    def test_history_invalid_window_preserves_exception(self):
        for window in [0, -1, True, 1.5]:
            for fn in [before.visible_history, after.visible_history]:
                with self.subTest(window=window), self.assertRaises(ValueError):
                    fn([1, 2, 3], window)


if __name__ == '__main__':
    unittest.main(verbosity=2)
