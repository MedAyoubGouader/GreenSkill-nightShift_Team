# Parcours de démonstration — environ 3 minutes

## 0:00 — Le problème

« Nous avons créé GreenSkill, une compétence Claude qui repère les gaspillages de ressources, prépare une correction et exige des preuves sans affaiblir le comportement du logiciel. »

## 0:20 — Le vrai livrable

Montrer le dossier `.claude/skills/greenskill-analyser/` dans Claude Code et appeler `/greenskill-analyser national_prototype diagnostic`.

Si cette étape n’a pas été vérifiée, le dire. Le Studio démontre les outils, il ne simule pas une conversation avec Claude.

## 0:50 — Le code du sujet national

Ouvrir « Analyse du code ». Montrer le parcours imbriqué puis l’index conservant le premier doublon. Montrer le diff et l’empreinte. Lancer l’analyse actuelle. Expliquer qu’aucun motif détecté n’est pas une preuve absolue de sobriété.

## 1:30 — Les preuves

Depuis « Vue d’ensemble », recalculer les mesures. Expliquer opérations et durées CPU, pic d’allocations de la fenêtre, appels au snapshot simulé. Ne pas appeler cela une économie de CO₂. Les chiffres réellement affichés font foi.

## 2:00 — Refuser une mauvaise optimisation

Présenter Mission Guard : cache global de 60 secondes refusé, isolation et fraîcheur incompatibles avec les contraintes déclarées de démonstration. Une proposition compatible est seulement éligible aux tests.

## 2:20 — Le prototype fonctionne

Ouvrir le cockpit. Cocher les préparatifs ; simuler une batterie faible puis une perte de signal. Montrer le QG et les dates. Annoncer que les données sont simulées.

## 2:50 — Conclusion

« Notre contribution est une méthode réutilisable, des scripts contrôlés et des résultats reproductibles. Nous montrons aussi les limites : pas de promesse environnementale non mesurée, pas de correction aveugle. »


## Restitution demandée : open source et tokens

Ouvrir `case_studies/thealgorithms_bfs/README.md`, montrer la source MIT à commit figé puis le diff dans `evidence/opensource/correction.diff`. Lire le diagnostic et la réponse IA. Montrer `results.json` et `token-comparison.json` : médianes CPU, temps écoulé, mémoire et budget tokens estimé. Annoncer explicitement les exclusions du comptage et l'absence de test Claude.

Rejouer `python -B case_studies/thealgorithms_bfs/run.py` pour les 4864 comparaisons et les mesures. Les chiffres varient selon le PC ; le fichier de résultats est remplacé. Le cas open source complète les fixtures pédagogiques du site.
