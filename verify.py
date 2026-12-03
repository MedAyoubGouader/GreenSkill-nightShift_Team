#!/usr/bin/env python3
"""Vérifier les tests livrés, conserver leur résultat et mesurer les fixtures."""
import io
import json
from pathlib import Path
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parent


def main():
    sys.path.insert(0, str(ROOT))
    output = ROOT / 'evidence'
    output.mkdir(exist_ok=True)
    suite = unittest.defaultTestLoader.discover(str(ROOT / 'tests'))
    log = io.StringIO()
    result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    text = log.getvalue()
    (output / 'tests.txt').write_text(text, encoding='utf-8')
    summary = {'total': result.testsRun, 'passed': result.testsRun-len(result.failures)-len(result.errors)-len(result.skipped), 'skipped': len(result.skipped), 'failures': len(result.failures), 'errors': len(result.errors), 'generated_at_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'skipped_reasons': [reason for _, reason in result.skipped]}
    (output / 'test-summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    print(text.encode(sys.stdout.encoding or 'utf-8', errors='replace').decode(sys.stdout.encoding or 'utf-8'))
    if not result.wasSuccessful():
        return 1
    from demo.benchmark import run_benchmark
    measures = run_benchmark()
    (output / 'benchmark.json').write_text(json.dumps(measures, ensure_ascii=False, indent=2), encoding='utf-8')
    print('Tests et mesures enregistres dans evidence/.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
