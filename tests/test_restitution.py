"""Contrat open source et comptabilité des tokens/cache."""
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


token_cost = load('greenskill_token_cost_test', '.claude/skills/greenskill-analyser/scripts/token_cost.py')
case = load('greenskill_oss_run_test', 'case_studies/thealgorithms_bfs/run.py')


class RestitutionTests(unittest.TestCase):
    def test_open_source_equivalence_and_original_doctests(self):
        checks, _ = case.verify_case(case.load_versions())
        self.assertEqual(checks['comparison_cases'], 4864)
        self.assertTrue(checks['all_equal'])
        self.assertTrue(checks['inputs_unchanged'])
        self.assertTrue(all(d['failed'] == 0 and d['attempted'] == 6 for d in checks['doctests']))

    def test_codex_cache_is_not_added_twice(self):
        result = token_cost.observed_usage({'input_tokens': 1000, 'cached_input_tokens': 800, 'output_tokens': 200}, 'codex')
        self.assertEqual(result['total_tokens'], 1200)
        nested = token_cost.observed_usage({'usage': {'input_tokens': 1000, 'input_tokens_details': {'cached_tokens': 800}, 'output_tokens': 200}}, 'openai')
        self.assertEqual(nested['total_tokens'], 1200)
        self.assertEqual(nested['cache_read_input_tokens'], 800)

    def test_anthropic_cache_buckets_are_included(self):
        result = token_cost.observed_usage({'usage': {'input_tokens': 100, 'cache_read_input_tokens': 700, 'cache_creation_input_tokens': 200, 'output_tokens': 50}}, 'anthropic')
        self.assertEqual(result['total_tokens'], 1050)

    def test_negative_or_boolean_counters_are_rejected(self):
        for value in (-1, True, 0.5, '100'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                token_cost.observed_usage({'input_tokens': value, 'output_tokens': 0}, 'codex')
        for malformed in ([], {'usage': []}, {'input_tokens': 1, 'output_tokens': 1, 'input_tokens_details': []}):
            with self.subTest(malformed=malformed), self.assertRaises(ValueError):
                token_cost.observed_usage(malformed, 'openai')

    def test_impossible_cache_is_rejected(self):
        with self.assertRaises(ValueError):
            token_cost.observed_usage({'input_tokens': 10, 'cached_input_tokens': 11, 'output_tokens': 1}, 'openai')

    def test_regressions_are_preserved(self):
        usage = {'total_tokens': 1000, 'kind': 'reference_text_tokenization'}
        metrics = {'cases': [{'name': 'regression', 'before': {'cpu_ms': {'median': 2}},
                             'after': {'cpu_ms': {'median': 3}},
                             'wall_ms_saved_per_call': -1, 'peak_bytes_saved': -100}]}
        result = token_cost.compare(usage, metrics)['comparison'][0]
        self.assertEqual(result['cpu_reduction_percent'], -50)
        self.assertEqual(result['cpu_seconds_saved_for_1000_calls'], -1)
        self.assertEqual(result['peak_bytes_saved'], -100)

    def test_zero_duration_is_not_divided(self):
        metrics = {'cases': [{'name': 'clock_limit', 'before': {'cpu_ms': {'median': 0}},
                             'after': {'cpu_ms': {'median': 0}},
                             'wall_ms_saved_per_call': 0, 'peak_bytes_saved': 0}]}
        result = token_cost.compare({'total_tokens': 0}, metrics)['comparison'][0]
        self.assertIsNone(result['cpu_speedup'])
        self.assertIsNone(result['cpu_reduction_percent'])


if __name__ == '__main__':
    unittest.main()
