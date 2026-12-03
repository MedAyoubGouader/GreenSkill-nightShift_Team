# GreenSkill — Fichiers à remettre

## Livrable principal

Le skill se trouve dans `.claude/skills/greenskill-analyser/`. Conserver ce dossier en entier : `SKILL.md`, `scripts/` et `references/`. Ce sont les fichiers demandés par le défi.

## Application au sujet national

`national_prototype/mission.py` est utilisé par le cockpit local. Les preuves de correction sont dans `evidence/integration/` : état avant, diff, plan, diagnostics et reçu. Le prototype est partiel ; si votre équipe utilise un autre projet final, y appliquer aussi le skill.

## Restitution open source et coût en tokens

Lire `RESTITUTION.md` pour le texte de dépôt et `case_studies/thealgorithms_bfs/README.md` pour le cas TheAlgorithms/Python, version figée sous MIT. Les preuves sont dans `evidence/opensource/`. La procédure a été utilisée dans un contexte Codex indépendant, puis vérifiée sur 4864 comparaisons. Le coût est une estimation de 5896 tokens avec un tokenizer de référence, pas un relevé réel Claude/Codex. Cette distinction figure dans la restitution ; ne pas annoncer une mesure réelle de tokens ni une exécution Claude.

## Vérifications et mesures

`tests/`, `verify.py`, `demo/` et `evidence/` rendent les essais reproductibles. Les trois benchmarks de `demo/` sont explicitement pédagogiques ; leurs pourcentages ne sont pas attribués à un code importé et ne mesurent pas l’énergie ou le CO₂.

## Support complémentaire

`app.py`, `launcher.py`, `web/` et `DEMARRER.cmd` constituent le laboratoire de démonstration. Le site seul ne remplace pas le skill. Les scripts et le site fonctionnent sans Claude.

## Limite de validation

Le format du skill et les outils sont vérifiés. Son utilisation effective dans Claude n’a pas été vérifiée. Confirmer les modalités de dépôt auprès de l’organisateur.

## Nettoyage

Cette remise exclut historique Git, caches Python, journaux de fabrication, scripts de migration, notes internes et fichiers temporaires. Le fichier SKILL.md reste présent car il est le cœur du défi. Les preuves de fonctionnement sont conservées.
