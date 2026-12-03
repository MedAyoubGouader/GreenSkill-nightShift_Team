# GreenSkill — NightShift Team

**Détecter le gaspillage de ressources, corriger le code et vérifier le résultat.**

Projet réalisé pour le défi **GreenSkill**, thème éco-conception, de la Nuit de l’Info 2026.

## Livrable principal : le skill

Le skill se trouve dans [`.claude/skills/greenskill-analyser/`](.claude/skills/greenskill-analyser/). Il contient les instructions pour l'assistant, les références et quatre outils Python :

- **Analyse statique** : rechercher six familles de structures potentiellement coûteuses, sans importer ni exécuter le projet analysé.
- **Correction contrôlée** : prévisualiser un patch mono-fichier, vérifier l’empreinte SHA-256, conserver une copie originale et appliquer le remplacement.
- **Garde de mission** : comparer une proposition aux contraintes déclarées de fraîcheur, délai, isolation et conservation.
- **Budget tokens** : comparer un relevé fournisseur ou un comptage de texte explicitement estimé aux gains mesurés.

Le scanner automatique couvre **Python**. Pour les autres langages, les références proposent une revue guidée. Un signalement est une piste à confirmer, pas un défaut démontré.

## Restitution sur projet open source

Le [cas TheAlgorithms/Python](case_studies/thealgorithms_bfs/README.md) fournit un fichier amont sous MIT à commit figé, une revue IA guidée par GreenSkill, une correction appliquée avec le protocole de contrôle, 4864 comparaisons fonctionnelles et trois charges mesurées. Le [texte de remise](RESTITUTION.md) et les [preuves brutes](evidence/opensource/) expliquent les résultats et limites.

La comparaison tokens/gains utilise **5896 tokens de référence** pour le prompt et la réponse archivés. Il s'agit d'une **estimation du budget IA**, pas d'un relevé réel de consommation Claude/Codex ; système, outils et raisonnement ne sont pas comptés. La procédure a été testée avec un contexte Codex indépendant. L'activation dans Claude Code reste non vérifiée.

```text
python -B case_studies/thealgorithms_bfs/run.py
```

Le rejeu des tests et mesures utilise seulement la bibliothèque standard. Le recalcul optionnel du comptage de référence utilise `tiktoken==0.14.0`, selon le guide du cas. Ne pas confondre ces mesures réelles du code avec les anciennes fixtures pédagogiques du laboratoire.

## Utilisation dans Claude Code

Ouvrir ce dépôt comme projet, puis appeler :

```text
/greenskill-analyser national_prototype diagnostic
```

Pour un autre projet, copier le dossier du skill dans son `.claude/skills/`, puis demander un diagnostic ou une correction sur la cible souhaitée.

**Validation :** le format du skill et les outils locaux ont été vérifiés. L’exécution effective dans Claude Code n’a pas été vérifiée. Les scripts et le laboratoire fonctionnent sans Claude et sans clé API.

## Lancer le laboratoire

Prérequis : **Python 3.10 ou plus**, bibliothèque standard uniquement.

```bash
python app.py
```

Sous Windows, utiliser également `DEMARRER.cmd`. Le laboratoire propose :

- Une analyse personnalisée : coller ou importer un fichier `.py`, limité à 64 Kio, traité en mémoire sans sauvegarde ni exécution de son contenu.
- Une comparaison de code avant/après sur le prototype explorateur.
- Des benchmarks pédagogiques reproductibles.
- Un cockpit explorateur avec checklist, alertes et communication simulées.

Le laboratoire n’appelle aucun modèle et ne génère pas automatiquement une correction par IA. Le site complète le skill ; il ne le remplace pas.

## Vérifier les tests et les mesures

```bash
python -B verify.py
```

Résultat vérifié sur le PC de préparation : **67 tests, 66 réussites, un test non exécuté**, aucun échec. Le test non exécuté nécessite de créer un lien symbolique, opération non autorisée sur ce Windows. Les résultats complets sont conservés dans [`evidence/`](evidence/).

Les essais portent sur les scripts livrés et des fixtures de confiance. Ils ne lancent pas de dépôt arbitraire.

## Application au sujet national

[`national_prototype/mission.py`](national_prototype/mission.py) rapproche les équipements de leurs mesures dans le cockpit. La recherche imbriquée a été remplacée par un index local, en préservant l’ordre, le premier doublon, les absences et les entrées.

Les preuves figurent dans [`evidence/integration/`](evidence/integration/) : état initial, diagnostics, plan, diff et reçu. Le prototype est une réponse partielle au sujet Explorateur. Si le projet final de l’équipe diffère, il doit recevoir sa propre analyse.

## Lire les résultats correctement

Les expériences de calcul, de mémoire et d’appels sont des scénarios pédagogiques définis. Les appels au fournisseur sont simulés. Les chiffres de la démonstration ne sont jamais attribués à un fichier importé.

Aucune mesure de joules, de watts ou de CO₂ n’est annoncée. Les vérifications de chemins et d’empreintes ne constituent pas un sandbox ; ne pas exécuter de code non fiable.

Les octets des fichiers sont conservés par Git pour préserver les empreintes des preuves. `MANIFESTE-SHA256.txt` permet de vérifier leur intégrité ; relancer les mesures modifie normalement les fichiers de résultats.

## Documents

- [Guide de remise](A-LIRE-POUR-LA-REMISE.md)
- [Guide d’utilisation](LIRE-MOI.md)
- [Dossier du jury](DOSSIER-JURY.md)
- [Parcours de démonstration](DEMONSTRATION.md)

## Références

- [Énoncé GreenSkill](https://www.nuitdelinfo.com/defis/01a21f23-42c9-7c60-89c8-11ec0c8b6ee4)
- [Documentation officielle des skills Claude Code](https://code.claude.com/docs/en/skills)
