# Cas open source : TheAlgorithms/Python

Ce cas applique le protocole GreenSkill à `bfs_shortest_path`, une fonction de recherche de plus court chemin. Le scanner produit une piste de parcours imbriqué ; une revue IA avec les instructions du skill confirme ici des copies de chemins et mises en file redondantes. La correction proposée conserve un prédécesseur par sommet puis reconstruit seulement le chemin retourné.

## Origine et attribution

- Projet : [TheAlgorithms/Python](https://github.com/TheAlgorithms/Python), licence MIT.
- Version figée : `30507bbe41397065728167fb09aa820f9fce8dc7`.
- Fichier : [graphs/breadth_first_search_shortest_path_2.py](https://github.com/TheAlgorithms/Python/blob/30507bbe41397065728167fb09aa820f9fce8dc7/graphs/breadth_first_search_shortest_path_2.py).
- `upstream.py` conserve exactement le fichier téléchargé. `optimized.py` ne change que `bfs_shortest_path`, sans changer ses doctests ni la seconde fonction.
- `LICENSE.upstream.txt` conserve la licence et l'attribution TheAlgorithms et contributeurs. Les empreintes sont dans `provenance.json`.

Il s'agit d'une étude locale. Aucun correctif n'a été soumis ou accepté par les mainteneurs. Le projet est pédagogique ; ce cas ne prétend pas que son choix d'implémentation est un défaut dans tous les contextes.

## Reproduire

Depuis la racine GreenSkill, Python 3.10+ suffit pour les tests et mesures :

```text
python -B case_studies/thealgorithms_bfs/run.py
```

Ce script charge uniquement les deux fichiers livrés après vérification de leur empreinte. Il ne télécharge ni n'importe un autre dépôt. Le code de ces deux fixtures a été relu avant exécution. Leur contrôle d'empreinte n'est pas un sandbox.

Les résultats sont enregistrés dans `evidence/opensource/` et remplacés à chaque rejeu. La suite principale `python -B verify.py` inclut les comparaisons fonctionnelles de ce cas, mais ne relance pas ses benchmarks.

## Contrat et validation

Graphes finis fermés `dict[str, list[str]]` : chaque voisin figure parmi les clés, avec un ordre de voisins stable et sans mutation concurrente. Le premier chemin à égalité, les cycles, boucles, doublons, objectifs absents et entrées restent préservés. Les cas supplémentaires de départ absent sont également comparés. Aucune garantie n'est annoncée pour des objets personnalisés à effets de bord.

Résultat enregistré : **4864 comparaisons identiques**, entrées inchangées, **6 doctests réussis par version**. L'énumération couvre les 512 graphes dirigés à trois sommets et toutes les paires départ/arrivée, puis 250 graphes générés avec graine fixe et des cas limites.

## Mesures enregistrées sur le PC de préparation

Les médianes viennent de 9 lots par version, après échauffement. Les lots sont calibrés séparément vers 150 ms, puis les temps sont normalisés par appel. L'ordre des versions alterne. Mémoire et copies sont instrumentées séparément des durées. Les graphes sont construits avant mesure.

| Charge | Temps CPU avant → après / appel | Temps écoulé avant → après / appel | Pic Python avant → après |
|---|---:|---:|---:|
| Chaîne de 64 sommets | 0,0465 → 0,0347 ms | 0,0453 → 0,0369 ms | 4256 → 3048 octets |
| Chaîne de 8192 sommets | 117,1875 → 5,6818 ms | 115,3740 → 5,7272 ms | 740032 → 312104 octets |
| Graphe en couches 24 × 20 | 4,7743 → 0,8762 ms | 5,1825 → 0,9249 ms | 323976 → 20792 octets |

Pour la chaîne de 8192 sommets, le compteur séparé observe 8191 copies explicites de listes et 33550336 éléments copiés avant correction, contre zéro appel explicite à `list(sequence)` après. Ce compteur ne représente pas toutes les opérations de l'interpréteur.

Les durées varient avec le PC et sa charge. Le pic mesure les allocations Python de la fonction, résultat inclus, hors graphe d'entrée et hors RSS. Les données brutes, étendues et paramètres de lots restent dans `results.json`.

## Tokens investis et réutilisation

La revue IA a été réalisée dans un contexte Codex indépendant avec le skill et l'extrait fournis, sans exécuter le code cible. `prompt.txt` et `ai-response.json` conservent les textes utiles. Les résultats fonctionnels et mesures ont ensuite été établis séparément. L'activation dans Claude Code n'a pas été testée.

**Estimation du budget IA : 5896 tokens de référence**, soit 4283 pour le prompt et 1613 pour la réponse JSON archivée, comptés avec `tiktoken 0.14.0 / cl100k_base`. Ce sont des comptes exacts pour cet encodage et ces textes, **pas des compteurs réels de consommation Claude/Codex**. Système, orchestration, appels outils, raisonnement interne, autres essais et préparation du projet sont exclus. Le modèle utilisé peut avoir un autre tokenizer. Ce compte n'est ni une facture ni une borne du coût réel.

Pour **1000 réutilisations hypothétiques du même patch sans nouvelle IA**, la chaîne de 8192 sommets économiserait environ **111,51 secondes CPU**, d'après les médianes enregistrées. Le petit graphe n'économiserait qu'environ **0,012 seconde CPU** : le recours à l'IA n'est pas justifié par le seul gain de ce petit scénario. Cette projection n'est pas une mesure de 1000 exécutions. Le ratio de la grande chaîne est de 18,91 secondes CPU économisées par 1000 tokens de référence pour ces 1000 réutilisations ; ce ratio n'est pas une rentabilité énergétique.

Recalculer l'estimation avec le tokenizer optionnel :

```text
python -m pip install tiktoken==0.14.0
python .claude/skills/greenskill-analyser/scripts/token_cost.py --metrics evidence/opensource/results.json --prompt evidence/opensource/prompt.txt --response evidence/opensource/ai-response.json --output evidence/opensource/token-comparison.json
```

Si un relevé fournisseur devient disponible, le mode standard sans dépendance externe permet de le comparer aux mêmes gains :

```text
python .claude/skills/greenskill-analyser/scripts/token_cost.py --metrics evidence/opensource/results.json --usage releve.json --provider anthropic --output comparaison-reelle.json
```

Le relevé doit contenir `usage.input_tokens`, `usage.output_tokens` et les compteurs de cache éventuels. Ne pas mettre de clé API dans ce fichier. Les exemples synthétiques utilisés par les tests du script ne sont jamais présentés comme des relevés réels.

Références : [tiktoken officiel](https://github.com/openai/tiktoken), [CLI Claude Code](https://code.claude.com/docs/en/cli-reference). Aucune conversion en joules, CO2 ou euros n'est annoncée.
