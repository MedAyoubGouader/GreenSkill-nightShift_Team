"""Mesures de fixtures de confiance. Aucun code arbitraire, aucune API externe."""
import gc
import json
from pathlib import Path
import platform
import statistics
import sys
import time
import tracemalloc

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / '.claude/skills/greenskill-analyser/scripts'))
from demo import before, after
from greenskill import load_policy
from mission_guard import evaluate


def run_benchmark(n=1600, repeats=9):
    equipment = [{'id': str(i), 'label': f'Capteur {i}'} for i in range(n)]
    measurements = [{'id': str(i), 'value': i % 100} for i in range(n)]
    expected = before.build_cards(equipment, measurements)
    actual = after.build_cards(equipment, measurements)
    assert expected['cards'] == actual['cards']
    for fn in (before.build_cards, after.build_cards):
        fn(equipment[:100], measurements[:100])
    samples = {'before': [], 'after': []}
    for r in range(repeats):
        sequence = [('before', before.build_cards), ('after', after.build_cards)]
        if r % 2:
            sequence.reverse()
        for name, fn in sequence:
            start = time.perf_counter_ns()
            result = fn(equipment, measurements)
            elapsed = (time.perf_counter_ns() - start) / 1_000_000
            assert result['cards'] == expected['cards']
            samples[name].append(elapsed)
    cpu = {name: {'median_ms': statistics.median(values), 'min_ms': min(values), 'max_ms': max(values), 'samples_ms': values} for name, values in samples.items()}
    cpu.update({'n': n, 'repeats': repeats, 'before_operations': expected['operations'], 'after_operations': actual['operations'], 'results_equal': True})
    # Allocation tracking is separate from the timed CPU experiment.
    events = tuple(range(60000))
    window = 300
    memory = {}
    for name, fn in [('before', before.visible_history), ('after', after.visible_history)]:
        gc.collect()
        tracemalloc.start()
        result = fn(events, window)
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        assert result == list(events[-window:])
        memory[name + '_peak_bytes'] = peak
    memory.update({'events': len(events), 'visible_window': window, 'results_equal': True, 'archive_unchanged': events == tuple(range(60000)), 'scope': 'Allocations Python temporaires de la fonction ; archive créée avant mesure ; hors RSS et stockage archive'})
    network = {}
    for name, fn in [('before', before.collect_snapshots), ('after', after.collect_snapshots)]:
        calls = []
        def provider(user):
            calls.append(user)
            return {str(i): {'user': user, 'value': i} for i in range(24)}
        result = fn([str(i) for i in range(24)], provider, 'explorateur-A')
        assert all(x['user'] == 'explorateur-A' for x in result)
        network[name + '_calls'] = len(calls)
    network.update({'results_equal': True, 'scope': 'Appels simulés au même snapshot stable pendant un rafraîchissement ; aucune mesure réseau réelle'})
    policy = load_policy(BASE / 'demo/mission-policy.json')
    unsafe = json.loads((BASE / 'demo/unsafe-proposal.json').read_text())
    safe = json.loads((BASE / 'demo/safe-proposal.json').read_text())
    return {'schema_version': 1, 'generated_at_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'environment': {'python': platform.python_version(), 'platform': platform.platform(), 'clock': 'perf_counter_ns'}, 'kind': 'controlled_demonstration', 'cpu': cpu, 'memory': memory, 'network': network, 'guard': {'unsafe': evaluate(policy, unsafe), 'compatible': evaluate(policy, safe)}, 'limits': ['Fixtures pédagogiques avant/après, pas de benchmark indépendant du skill Claude.', 'Durées variables selon la machine ; compteurs déterministes pour ce scénario.', 'Aucune mesure de joules, watts ou CO2.', 'Le cache local suppose des snapshots stables et une séparation par utilisateur.', 'Le prototype national est vérifié séparément ; adaptation au futur projet complet de l’équipe à poursuivre.']}


if __name__ == '__main__':
    print(json.dumps(run_benchmark(), ensure_ascii=True, indent=2))
