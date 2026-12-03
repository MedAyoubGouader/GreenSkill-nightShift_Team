"""Rejouer le cas open source livré, sans télécharger ni exécuter d'autre dépôt."""
from __future__ import annotations

import argparse
import copy
import doctest
import hashlib
import importlib.util
import io
import json
import platform
import random
import statistics
import time
import tracemalloc
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def load_versions():
    provenance = json.loads((HERE / 'provenance.json').read_text(encoding='utf-8'))
    modules = []
    for name in ('upstream', 'optimized'):
        path = HERE / f'{name}.py'
        if hashlib.sha256(path.read_bytes()).hexdigest() != provenance[f'{name}_sha256']:
            raise ValueError(f'Empreinte modifiée : {name}.py. Relire le code avant de le lancer.')
        spec = importlib.util.spec_from_file_location(f'greenskill_oss_{name}', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        modules.append(module)
    return modules


def outcome(function, graph, start, goal):
    try:
        return ('return', function(graph, start, goal))
    except KeyError as error:
        return ('KeyError', error.args)


def verify_case(modules):
    before, after = [m.bfs_shortest_path for m in modules]
    cases = [
        ({}, 'absent', 'absent'), ({}, 'absent', 'goal'),
        ({'a': []}, 'a', 'missing'),
        ({'a': ['a', 'b', 'b'], 'b': ['a'], 'z': []}, 'a', 'z'),
        ({'a': ['c', 'b'], 'b': ['z'], 'c': ['z'], 'z': []}, 'a', 'z'),
        ({'long_node': ['other_node'], 'other_node': []}, 'long_node', 'other_node'),
    ]
    # Tous les graphes dirigés à trois sommets, avec boucles, et toutes les paires.
    nodes = ['a', 'b', 'c']
    for mask in range(1 << 9):
        graph = {node: [] for node in nodes}
        for i, left in enumerate(nodes):
            for j, right in enumerate(nodes):
                if mask & (1 << (i * 3 + j)):
                    graph[left].append(right)
        for start in nodes:
            for goal in nodes:
                cases.append((graph, start, goal))
    rng = random.Random(20261203)
    for _ in range(250):
        size = rng.randrange(2, 30)
        labels = [f'vertex_{i}' for i in range(size)]
        graph = {node: rng.choices(labels, k=rng.randrange(0, 8)) for node in labels}
        cases.append((graph, rng.choice(labels), rng.choice(labels + ['missing'])))
    for graph, start, goal in cases:
        initial = copy.deepcopy(graph)
        expected = outcome(before, graph, start, goal)
        actual = outcome(after, graph, start, goal)
        if actual != expected or graph != initial:
            raise AssertionError(f'Régression : {start!r} -> {goal!r}; {graph!r}')
    log = io.StringIO()
    doctests = []
    with redirect_stdout(log):
        for module in modules:
            result = doctest.testmod(module, verbose=True)
            if result.failed:
                raise AssertionError('Échec des doctests amont')
            doctests.append({'module': module.__name__, 'attempted': result.attempted, 'failed': result.failed})
    return {'comparison_cases': len(cases), 'all_equal': True, 'inputs_unchanged': True,
            'doctests': doctests, 'contract': 'Graphes finis fermés; clés str; listes de voisins ordonnées.'}, log.getvalue()


def workloads():
    for count in (64, 8192):
        graph = {str(i): [str(i + 1)] if i + 1 < count else [] for i in range(count)}
        yield f'chain_{count}', graph, '0', str(count - 1)
    width, layers = 24, 20
    graph = {'start': [f'0:{j}' for j in range(width)], 'goal': []}
    for layer in range(layers):
        for j in range(width):
            graph[f'{layer}:{j}'] = ([f'{layer + 1}:{k}' for k in range(width)]
                                      if layer + 1 < layers else ['goal'])
    yield 'layered_24x20', graph, 'start', 'goal'


def describe(samples):
    return {'median': statistics.median(samples), 'min': min(samples), 'max': max(samples), 'samples': samples}


def batch(function, graph, start, goal, iterations):
    value = None
    for _ in range(iterations):
        value = function(graph, start, goal)
    return value


def calibrate(function, graph, start, goal):
    # Compteurs CPU Windows parfois quantifiés à plusieurs millisecondes.
    # Normaliser des lots suffisamment longs; ne jamais comparer leurs totaux bruts.
    iterations = 1
    while True:
        started = time.perf_counter()
        batch(function, graph, start, goal, iterations)
        elapsed = time.perf_counter() - started
        if elapsed >= 0.15 or iterations >= 32768:
            return iterations
        iterations = min(32768, max(iterations + 1, int(iterations * 0.18 / max(elapsed, 0.000001))))


def measure(modules, name, graph, start, goal, repeats):
    functions = [m.bfs_shortest_path for m in modules]
    expected = functions[0](graph, start, goal)
    for fn in functions:
        for _ in range(2):
            assert fn(graph, start, goal) == expected
    iterations = [calibrate(fn, graph, start, goal) for fn in functions]
    timings = [{'wall_ms': [], 'cpu_ms': []} for _ in functions]
    for repeat in range(repeats):
        for index in ((0, 1) if repeat % 2 == 0 else (1, 0)):
            wall_start, cpu_start = time.perf_counter_ns(), time.process_time_ns()
            value = batch(functions[index], graph, start, goal, iterations[index])
            cpu_end, wall_end = time.process_time_ns(), time.perf_counter_ns()
            assert value == expected
            timings[index]['wall_ms'].append((wall_end - wall_start) / 1_000_000 / iterations[index])
            timings[index]['cpu_ms'].append((cpu_end - cpu_start) / 1_000_000 / iterations[index])
    memory, work = [], []
    for module, fn in zip(modules, functions):
        peaks = []
        for _ in range(5):
            tracemalloc.start()
            try:
                value = fn(graph, start, goal)
                _, peak = tracemalloc.get_traced_memory()
            finally:
                tracemalloc.stop()
            assert value == expected
            peaks.append(peak)
        memory.append(describe(peaks))
        counts = {'explicit_list_copy_calls': 0, 'copied_elements': 0}
        def counted_list(sequence):
            value = list(sequence)
            counts['explicit_list_copy_calls'] += 1
            counts['copied_elements'] += len(value)
            return value
        module.__dict__['list'] = counted_list
        try:
            assert fn(graph, start, goal) == expected
        finally:
            del module.__dict__['list']
        work.append(counts)
    versions = []
    for index in (0, 1):
        versions.append({key: describe(values) for key, values in timings[index].items()}
                        | {'timing_iterations_per_sample': iterations[index],
                           'python_peak_bytes': memory[index], 'instrumented_work': work[index]})
    b, a = versions
    return {'name': name, 'vertices': len(graph), 'edges': sum(map(len, graph.values())),
            'path_length': len(expected), 'results_equal': True, 'before': b, 'after': a,
            'cpu_ms_saved_per_call': b['cpu_ms']['median'] - a['cpu_ms']['median'],
            'wall_ms_saved_per_call': b['wall_ms']['median'] - a['wall_ms']['median'],
            'peak_bytes_saved': b['python_peak_bytes']['median'] - a['python_peak_bytes']['median']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'evidence/opensource')
    parser.add_argument('--repeats', type=int, default=9)
    args = parser.parse_args()
    if not 3 <= args.repeats <= 31:
        parser.error('--repeats doit être entre 3 et 31')
    modules = load_versions()
    checks, log = verify_case(modules)
    cases = [measure(modules, name, graph, start, goal, args.repeats) for name, graph, start, goal in workloads()]
    report = {'schema_version': 1, 'kind': 'reviewed_open_source_case_study',
              'generated_at_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
              'environment': {'python': platform.python_version(), 'platform': platform.platform(),
                              'wall_clock': 'perf_counter_ns', 'cpu_clock': 'process_time_ns',
                              'cpu_resolution_seconds': time.get_clock_info('process_time').resolution},
              'protocol': {'repeats': args.repeats, 'warmups_per_version': 2, 'alternating_order': True,
                           'timing_scope': 'Lots calibrés séparément vers 150 ms minimum, 32768 itérations maximum; temps normalisés par appel, même graphe. Calibration supplémentaire avant mesure.',
                           'memory_runs': 5, 'memory_scope': 'Allocations Python de la fonction, résultat inclus; graphe préconstruit exclu; pas le RSS.',
                           'work_scope': 'Appels explicites à list(sequence), instrumentés séparément des chronométrages.'},
              'checks': checks, 'cases': cases,
              'limits': ['Cas de charge définis, pas un gain universel.',
                         'CPU et mémoire peuvent présenter un compromis; toutes les régressions sont conservées.',
                         'Aucune mesure énergie/CO2 ni coût énergétique de l’inférence.',
                         'Aucune contribution ou validation par les mainteneurs amont.']}
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / 'results.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (args.output / 'functional-tests.txt').write_text(f"{checks['comparison_cases']} comparaisons identiques; entrées inchangées.\n" + log, encoding='utf-8')
    print(json.dumps({'checks': checks, 'cases': [{k: case[k] for k in ('name', 'cpu_ms_saved_per_call', 'wall_ms_saved_per_call', 'peak_bytes_saved')} for case in cases]}, ensure_ascii=True, indent=2))


if __name__ == '__main__':
    main()
