# GreenSkill — Dossier de candidature

## Problème et proposition

Un assistant peut suggérer un cache ou une structure plus rapide sans vérifier les droits, la fraîcheur ou les doublons. GreenSkill formalise une procédure : détecter un candidat, comprendre son contexte, préparer un patch minimal, préserver les exigences et publier les mesures disponibles.

## Correspondance avec le défi

| Attendu | Réponse livrée | Preuve |
|---|---|---|
| Skill au sens Claude | `.claude/skills/greenskill-analyser/SKILL.md`, scripts et références | Commande et déclenchement naturel documentés |
| Détecter des structures coûteuses | Six familles Python AST, revue guidée pour d’autres langages | Tests de cas positifs et négatifs |
| Corriger le code | Procédure IA, plan mono-fichier avec prévisualisation et empreinte | `scripts/apply_plan.py` et diff d’intégration |
| Application au sujet national | Optimisation du rapprochement des mesures dans le prototype Explorateur | `national_prototype/mission.py`, utilisé par le cockpit |
| Réutilisation | Diagnostic et correction sur une cible donnée | Aucun chemin de machine requis dans le skill |

## Éléments distinctifs proposés

1. **Preuve avant promesse** : résultats métier comparés, compteurs, durées et allocations ; aucune extrapolation carbone.
2. **Contraintes de mission** : refus des propositions incompatibles avec fraîcheur, délai et isolation déclarés.
3. **Correction contrôlable** : SHA-256, correspondance unique, validation syntaxique, copie et remplacement atomique.
4. **Sobriété de l’analyse** : AST local, limites de périmètre, pas de modèle appelé par les scripts ; le skill demande à Claude de lire seulement le nécessaire.
5. **Transparence** : exemples pédagogiques séparés de la correction du prototype, résultats non exécutés identifiés.

## Preuves à présenter

- `evidence/test-summary.json` et `tests.txt` : résultat exact de la suite, exclusions comprises.
- `evidence/benchmark.json` : mesures brutes, environnement et conditions.
- `evidence/integration/before.json`, `after.json`, `plan.json`, `correction.diff`, `receipt.json` : traçabilité de la correction.
- Lancer `/greenskill-analyser national_prototype diagnostic` dans Claude Code et conserver le résultat réel.

## Restitution sur projet open source et coût des tokens

Le cas [TheAlgorithms/Python](case_studies/thealgorithms_bfs/README.md), sous MIT à commit figé, conserve le fichier original, la proposition issue d'une revue Codex avec les instructions GreenSkill, le plan appliqué, les diagnostics et le diff. Les 4864 comparaisons et les doctests sont passés ; trois charges sont mesurées avec des lots alternés, et la mémoire est observée séparément. Voir `evidence/opensource/` et `RESTITUTION.md`.

Le budget de 5896 tokens est une estimation fondée sur les textes archivés avec `cl100k_base`, pas une mesure réelle des tokens du fournisseur. Les exclusions et le scénario de réutilisation sont explicites. Le script `token_cost.py` accepte aussi des relevés fournisseur réels, avec gestion des compteurs de cache. Aucun relevé réel Claude ni activation dans Claude n'est prétendu.

## Limites

Le scanner est heuristique sur AST, pas une analyse sémantique exhaustive. Le garde travaille sur des valeurs déclaratives. La sécurité des scripts n’est pas une isolation de code hostile. Les chiffres de démonstration ne mesurent pas l’énergie ni le carbone. Le prototype est une réponse partielle au sujet national ; toute autre application de l’équipe doit recevoir sa propre analyse.

## Avant la remise

- Vérifier le fonctionnement du skill dans Claude Code et enregistrer les commandes réellement lancées.
- Appliquer GreenSkill au code final du sujet national, s’il diffère du prototype livré.
- Confirmer l’inscription de l’équipe à GreenSkill et les modalités du dépôt.
- Relire les fichiers avant diffusion ; ne joindre ni clés ni données privées.

Ce document décrit la proposition technique. Il ne prétend pas connaître une grille de notation non publiée ni garantir un classement.
