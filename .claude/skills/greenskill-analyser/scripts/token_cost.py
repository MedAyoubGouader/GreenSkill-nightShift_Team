"""Comparer un budget tokens explicite aux gains mesurés, sans appeler de modèle."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path


def nonnegative(value, field):
    if type(value) is not int or value < 0:
        raise ValueError(f'{field} doit être un entier positif ou nul')
    return value


def observed_usage(document, provider):
    if not isinstance(document, dict):
        raise ValueError('Un objet JSON de compteurs est requis')
    usage = document.get('usage', document)
    if not isinstance(usage, dict):
        raise ValueError('usage doit être un objet JSON')
    input_tokens = nonnegative(usage['input_tokens'], 'input_tokens')
    output_tokens = nonnegative(usage['output_tokens'], 'output_tokens')
    if provider == 'anthropic':
        cache_read = nonnegative(usage.get('cache_read_input_tokens', 0), 'cache_read_input_tokens')
        cache_write = nonnegative(usage.get('cache_creation_input_tokens', 0), 'cache_creation_input_tokens')
        input_tokens += cache_read + cache_write
    else:
        details = usage.get('input_tokens_details')
        if details is None:
            details = {}
        if not isinstance(details, dict):
            raise ValueError('input_tokens_details doit être un objet JSON')
        cache_read = nonnegative(usage.get('cached_input_tokens', details.get('cached_tokens', 0)), 'cached_input_tokens')
        cache_write = 0
        if cache_read > input_tokens:
            raise ValueError('Le cache ne peut pas dépasser les tokens entrants')
    return {'kind': 'observed_provider_usage', 'provider': provider,
            'input_tokens': input_tokens, 'output_tokens': output_tokens,
            'cache_read_input_tokens': cache_read, 'cache_creation_input_tokens': cache_write,
            'total_tokens': input_tokens + output_tokens,
            'notice': 'Compteurs fournis par le relevé; pas de conversion en euros ou énergie.'}


def reference_usage(prompt, response, encoding_name):
    try:
        import tiktoken
    except ImportError as error:
        raise ValueError('Le comptage de référence exige tiktoken; les compteurs fournisseur restent utilisables sans lui.') from error
    encoding = tiktoken.get_encoding(encoding_name)
    counts = [len(encoding.encode(value, disallowed_special=())) for value in (prompt, response)]
    return {'kind': 'reference_text_tokenization', 'encoding': encoding_name,
            'tokenizer': 'tiktoken', 'tokenizer_version': importlib.metadata.version('tiktoken'),
            'input_tokens': counts[0], 'output_tokens': counts[1], 'total_tokens': sum(counts),
            'provider_usage_observed': False,
            'notice': 'Comptage exact des deux textes avec cet encodage de référence. Estimation du budget IA, pas un relevé Claude/Codex ni une borne de sa facture.',
            'excluded': ['Instructions système et enveloppe des messages', 'Raisonnement interne',
                         'Autres appels outils et orchestration', 'Préparation du projet et essais',
                         'Différences de tokenizer, cache et tarification du fournisseur']}


def compare(usage, metrics):
    tokens = usage['total_tokens']
    rows = []
    for case in metrics['cases']:
        before = case['before']['cpu_ms']['median']
        after = case['after']['cpu_ms']['median']
        saved = before - after
        rows.append({'case': case['name'], 'cpu_ms_saved_per_call': saved,
                     'wall_ms_saved_per_call': case['wall_ms_saved_per_call'],
                     'peak_bytes_saved': case['peak_bytes_saved'],
                     'cpu_reduction_percent': None if before <= 0 else 100 * saved / before,
                     'cpu_speedup': None if after <= 0 else before / after,
                     'cpu_seconds_saved_for_1000_calls': saved,
                     'cpu_ms_saved_per_1000_reference_tokens_for_1000_calls': None if tokens == 0 else saved * 1_000_000 / tokens,
                     'budget_tokens_counted_once': tokens,
                     'interpretation': 'Un même patch est réutilisé 1000 fois, sans nouveau modèle. Projection de charge, pas mesure de 1000 appels ni rentabilité énergétique.'})
    return {'schema_version': 1, 'token_budget': usage, 'comparison': rows,
            'limits': ['Les unités tokens, secondes CPU et octets restent distinctes.',
                       'Aucun seuil de rentabilité énergétique ne peut être déduit sans mesurer l’inférence et l’exécution.',
                       'Une baisse CPU peut accompagner une hausse du pic mémoire.',
                       'Un compteur nul à cause de la résolution de l’horloge ne signifie pas un coût nul.']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--metrics', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--usage', type=Path, help='Relevé JSON fournisseur ou objet usage seul')
    parser.add_argument('--provider', choices=['anthropic', 'openai', 'codex'])
    parser.add_argument('--prompt', type=Path)
    parser.add_argument('--response', type=Path)
    parser.add_argument('--encoding', default='cl100k_base')
    args = parser.parse_args()
    try:
        metrics = json.loads(args.metrics.read_text(encoding='utf-8-sig'))
        if args.usage:
            if not args.provider:
                raise ValueError('--provider est requis avec --usage')
            usage = observed_usage(json.loads(args.usage.read_text(encoding='utf-8-sig')), args.provider)
            usage['source_sha256'] = hashlib.sha256(args.usage.read_bytes()).hexdigest()
        else:
            if not args.prompt or not args.response:
                raise ValueError('Fournir --usage et --provider, ou --prompt et --response')
            texts = [path.read_text(encoding='utf-8-sig') for path in (args.prompt, args.response)]
            usage = reference_usage(*texts, args.encoding)
            usage['prompt_sha256'] = hashlib.sha256(args.prompt.read_bytes()).hexdigest()
            usage['response_sha256'] = hashlib.sha256(args.response.read_bytes()).hexdigest()
        result = compare(usage, metrics)
        result['metrics_sha256'] = hashlib.sha256(args.metrics.read_bytes()).hexdigest()
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(json.dumps({'kind': usage['kind'], 'total_tokens': usage['total_tokens'], 'cases': len(result['comparison'])}))
        return 0
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f'GreenSkill tokens : {error}\n')


if __name__ == '__main__':
    raise SystemExit(main())
