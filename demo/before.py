"""Fixtures pédagogiques inefficaces. Jamais présentées comme des défauts découverts."""


def build_cards(equipment, measurements):
    """Contrat : listes de dict, identifiants str, premier relevé gagnant, ordre conservé."""
    cards = []
    comparisons = 0
    for item in equipment:
        reading = None
        for candidate in measurements:
            comparisons += 1
            if candidate['id'] == item['id']:
                reading = candidate
                break
        cards.append({'id': item['id'], 'label': item['label'], 'value': None if reading is None else reading['value']})
    return {'cards': cards, 'operations': comparisons}


def collect_snapshots(device_ids, provider, user):
    """provider renvoie le même snapshot immuable pendant CE rafraîchissement."""
    return [provider(user)[device] for device in device_ids]


def visible_history(events, window):
    """L'archive est distincte. L'UI expose seulement les window derniers événements."""
    if type(window) is not int or window < 1:
        raise ValueError('La fenêtre doit être un entier strictement positif')
    history = []
    for event in events:
        history.append(event)
    return history[-window:]
