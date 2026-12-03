"""Corrections pédagogiques et contrats strictement définis."""
from collections import deque


def build_cards(equipment, measurements):
    first = {}
    operations = 0
    for candidate in measurements:
        operations += 1
        first.setdefault(candidate['id'], candidate)
    cards = []
    for item in equipment:
        operations += 1
        reading = first.get(item['id'])
        cards.append({'id': item['id'], 'label': item['label'], 'value': None if reading is None else reading['value']})
    return {'cards': cards, 'operations': operations}


def collect_snapshots(device_ids, provider, user):
    if not device_ids:
        return []  # Conserver zéro appel quand aucune donnée n'est demandée.
    snapshot = provider(user)  # Local au rafraîchissement, jamais partagé entre utilisateurs.
    return [snapshot[device] for device in device_ids]


def visible_history(events, window):
    if type(window) is not int or window < 1:
        raise ValueError('La fenêtre doit être un entier strictement positif')
    return list(deque(events, maxlen=window))
