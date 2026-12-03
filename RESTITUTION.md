# GreenSkill — NIGHT SHIFT : restitution

## Adresse à déposer

https://github.com/MedAyoubGouader/GreenSkill-nightShift_Team

## Texte proposé pour le champ « Rendu »

GreenSkill est un skill d'IA réutilisable pour détecter, corriger et vérifier les gaspillages de ressources du code. La restitution comprend un cas sur le projet open source TheAlgorithms/Python (MIT, commit figé), avec diagnostic, revue IA guidée par le skill, correction contrôlée, diff et mesures reproductibles.

Sur la charge de recherche de chemin à 8192 sommets, la médiane CPU passe de 117,19 à 5,68 ms par appel (environ −95,2 %) et le pic d'allocations Python de 740032 à 312104 octets (environ −57,8 %). Les résultats restent identiques sur 4864 comparaisons, et les doctests amont passent sur les deux versions. Trois charges, petites et grandes, sont publiées avec leurs mesures brutes.

L'évaluation met ces gains en regard d'un budget estimé de 5896 tokens de référence pour les textes archivés du prompt et de la réponse (tiktoken 0.14.0, cl100k_base). Ce compte exclut système, outils et raisonnement ; il ne représente pas un relevé réel Claude/Codex. Une projection de 1000 réutilisations du correctif économise environ 111,51 secondes CPU pour la grande chaîne, sans nouvel appel IA. Aucun gain énergétique ou carbone n'est déduit de ce ratio.

Le skill est fourni au format Claude, avec une validation de la procédure dans un contexte Codex indépendant ; son activation dans Claude reste non vérifiée. Le dépôt contient également l'application au prototype Explorateur, le laboratoire local et les tests : 67 tests, 66 réussites, un test de lien symbolique non exécuté sous Windows. Parcours et limites : README.md, case_studies/thealgorithms_bfs/README.md et evidence/opensource/.

## Parcours du jury

1. Lire `.claude/skills/greenskill-analyser/SKILL.md`.
2. Lire `case_studies/thealgorithms_bfs/README.md` : origine, licence, protocole, résultats et tokens.
3. Consulter `evidence/opensource/` : prompt, réponse IA, diagnostics, plan, diff, reçu, tests, mesures brutes et comparaison.
4. Rejouer `python -B case_studies/thealgorithms_bfs/run.py` et `python -B verify.py`.

L'archive de remise contient les mêmes fichiers utiles que le dépôt, sans historique Git, dépendances téléchargées, caches ou fichiers provisoires. Le prompt et la réponse restent inclus comme preuves explicitement demandées.
