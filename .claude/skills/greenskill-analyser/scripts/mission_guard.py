#!/usr/bin/env python3
"""Check proposed limits. Eligibility is NOT runtime verification or permission."""
import argparse
import json
from pathlib import Path
import sys

from greenskill import is_link, load_policy


def evaluate(policy, proposal):
    if not isinstance(proposal, dict):
        raise ValueError('Proposition JSON objet requise')
    allowed = {'kind', 'max_staleness_ms', 'max_alert_delay_ms', 'cache_scope', 'preserve_archive'}
    if set(proposal) - allowed or proposal.get('kind') not in {'cache', 'polling', 'retention', 'compute'}:
        raise ValueError('Type ou champs de proposition inconnus')
    reasons = []
    for key in ('max_staleness_ms', 'max_alert_delay_ms'):
        limit = policy[key]
        actual = proposal.get(key)
        if actual is not None and (type(actual) is not int or actual < 0):
            raise ValueError(f'{key} doit être un entier positif ou nul')
        if proposal['kind'] in {'cache', 'polling'} and limit is not None:
            if actual is None:
                reasons.append(f'{key} : garantie manquante')
            elif actual > limit:
                reasons.append(f'{key} : {actual} > {limit}')
    if proposal['kind'] == 'cache' and policy['isolate_users'] and proposal.get('cache_scope') != 'per-user':
        reasons.append('Cache non isolé par utilisateur ou isolation non précisée')
    if proposal['kind'] == 'retention' and policy['preserve_archive'] and proposal.get('preserve_archive') is not True:
        reasons.append('Conservation de l’archive non garantie')
    return {'decision': 'reject' if reasons else 'eligible_for_testing', 'reasons': reasons, 'runtime_verified': False, 'notice': 'Valeurs déclaratives : vérifier leur exactitude avec des tests. Cette décision ne prouve ni la sécurité ni le gain et ne vaut pas autorisation.'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--policy', required=True)
    p.add_argument('--proposal', required=True)
    a = p.parse_args()
    try:
        path = Path(a.proposal)
        if is_link(path) or path.stat().st_size > 65536:
            raise ValueError('Proposition liée ou trop volumineuse')
        result = evaluate(load_policy(a.policy), json.loads(path.read_text(encoding='utf-8-sig')))
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 3 if result['decision'] == 'reject' else 0
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
        print(f'GreenSkill : {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
