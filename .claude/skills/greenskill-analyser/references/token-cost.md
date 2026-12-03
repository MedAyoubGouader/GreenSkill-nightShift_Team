# Coût des tokens et gains d'exécution

Identifier le projet open source, sa licence, son commit et la fonction examinée.
Conserver le prompt réellement présenté et la réponse retenue, après revue des secrets.
Ne pas inclure tout le dépôt si un extrait et ses dépendances suffisent.

## Deux niveaux de preuve

1. **Relevé fournisseur disponible** : conserver ses compteurs entrants, sortants et de cache, le modèle, le nombre de tours et le périmètre. Avec Anthropic, additionner les tokens entrants non cachés, lus du cache et écrits au cache. Avec Codex/OpenAI, ne pas additionner à nouveau le cache déjà inclus dans `input_tokens`.
2. **Relevé indisponible** : compter les textes archivés avec un tokenizer de référence identifié. Nommer ce résultat « estimation du budget IA ». Il exclut notamment système, outils, raisonnement et différences de tokenizer. Ne jamais le présenter comme une consommation réelle Claude ou une facture.

Utiliser `scripts/token_cost.py --metrics resultats.json --output comparaison.json` avec :

- `--usage releve.json --provider anthropic|codex|openai` pour les compteurs observés ;
- `--prompt prompt.txt --response reponse.json --encoding cl100k_base` pour le comptage de référence, avec le paquet optionnel `tiktoken`.

Le script n'appelle aucun modèle et ne demande aucune clé. Le mode fournisseur utilise uniquement la bibliothèque standard. Le mode de référence peut télécharger le vocabulaire public du tokenizer au premier usage.

Comparer séparément tokens investis une fois, CPU par appel et pic d'allocations. Publier un scénario de réutilisation clairement identifié, par exemple 1000 appels du code corrigé sans nouvel appel IA. Conserver les régressions et le minimum/maximum des mesures. Ne pas transformer tokens ou millisecondes en joules, CO2, euros ou seuil de rentabilité sans données adaptées.

Le cas livré `case_studies/thealgorithms_bfs/` montre ce protocole, y compris l'absence d'un relevé fournisseur réel. Son prompt archivé conserve les instructions exactes utilisées lors de la revue, avant l'ajout de cette référence.
