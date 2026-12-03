"""Cockpit explorateur : cartes des équipements.

Contrat validé à la frontière HTTP : listes de dictionnaires, identifiants chaînes,
premier relevé gagnant, ordre des équipements et entrées non modifiées.
"""


def build_cards(equipment, measurements):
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
