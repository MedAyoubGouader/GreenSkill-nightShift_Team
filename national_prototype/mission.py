"""Cockpit explorateur : cartes des équipements.

Contrat validé à la frontière HTTP : listes de dictionnaires, identifiants chaînes,
premier relevé gagnant, ordre des équipements et entrées non modifiées.
"""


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
