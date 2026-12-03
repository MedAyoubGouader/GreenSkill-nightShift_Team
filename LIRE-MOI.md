# GreenSkill Studio

**Détecter, corriger, prouver — sans sacrifier les exigences du logiciel.**

Livraison pour le défi GreenSkill de la Nuit de l’Info 2026. Le livrable central est le skill Claude dans `.claude/skills/greenskill-analyser/`. Le Studio local démontre ses outils et présente les preuves. Aucun abonnement ou clé API nécessaire pour les scripts ; Claude Code et son accès habituel sont nécessaires pour utiliser le skill avec Claude.

## 1. Ouvrir le laboratoire

Sous Windows : double-cliquer **DEMARRER.cmd**. Le lanceur ouvre une instance existante ou choisit un port libre entre 8765 et 8775. Pour une nouvelle instance, une fenêtre de serveur reste ouverte. La fermer ou utiliser Ctrl+C pour arrêter.

Alternative depuis un terminal dans ce dossier :

```text
python app.py
```

Python 3.10+ et sa bibliothèque standard suffisent. Aucun `pip install`, aucun build frontend, aucun CDN. Si le port est occupé : `python app.py --port 8766`.

## 2. Utiliser le vrai skill dans Claude Code

Ouvrir **le dossier GreenSkill** comme projet dans Claude Code. Le skill se trouve déjà à l’emplacement de découverte du projet.

Commencer par :

```text
/greenskill-analyser national_prototype diagnostic
```

Puis sur une portion de votre propre projet, après copie du dossier du skill dans son `.claude/skills/` :

```text
/greenskill-analyser chemin/du/code diagnostic
/greenskill-analyser chemin/du/code corriger
```

Autre formulation : « Réduis la consommation de cette fonction avec GreenSkill, préserve son comportement et mesure le résultat. »

Le scanner est Python uniquement. Pour JavaScript/TypeScript, SQL et C#, les références guident Claude mais les scripts ne font pas d’analyse automatique de ces langages. Ne pas annoncer une analyse AST multi-langage.

**Important :** le skill donne une procédure à Claude ; les scripts ne contiennent pas d’IA et ne contactent aucun modèle. Les corrections exigent le raisonnement de Claude ou du développeur. Le scanner seul produit des candidats, pas des patches automatiques.

## 3. Les écrans du Studio

- **Vue d’ensemble** : recalcul réel de trois expériences pédagogiques, mesures et tests.
- **Analyser du code** : coller ou importer un fichier Python (64 Kio maximum), recevoir un diagnostic local sans exécution ni sauvegarde du contenu. L’onglet « Exemple explorateur » présente séparément la correction tracée du prototype.
- **Cockpit explorateur** : données simulées, checklist et suivi QG, avec état isolé par session.
- **Dossier du défi** : commande du skill, export des mesures et limites.

Le polling du cockpit ne s’effectue que sur cet écran et lorsque la page est visible. Les états de démonstration restent en mémoire et sont perdus à l’arrêt du serveur.

L’interface et les scripts fonctionnent sans Claude. Le diagnostic personnalisé ne lance aucun modèle et ne génère pas automatiquement une correction : le skill sert à guider cette étape dans un assistant. Les résultats des benchmarks de démonstration ne sont jamais attribués au fichier importé. L’utilisation effective du paquet avec Claude n’a pas été vérifiée.

## 4. Vérifier la livraison

Double-cliquer **VERIFIER.cmd**, ou exécuter :

```text
python verify.py
```

Cette commande exécute uniquement les tests livrés et les fixtures de confiance, puis écrit les résultats dans `evidence/`. Elle n’exécute jamais un dépôt utilisateur arbitraire. Un test de symlink peut être non exécuté sous Windows si sa création est interdite ; il est compté séparément et sa raison est conservée.

Analyser un projet sans l’exécuter :

```text
python .claude/skills/greenskill-analyser/scripts/greenskill.py national_prototype --output rapport-personnel-01
```

Le dossier de sortie doit être nouveau. Pour une politique explicite, ajouter `--policy demo/mission-policy.json`.

## 5. Ce qui constitue la réponse au sujet national

`national_prototype/mission.py` est utilisé par le cockpit web servi par `app.py`. Il rapproche les équipements de leurs relevés. Une recherche imbriquée a été remplacée par un index local en préservant le premier doublon, l’ordre, les absences et les entrées.

Les preuves de cette intervention sont dans `evidence/integration/` : diagnostic avant/après, plan à empreinte, diff et reçu. La version originale est conservée dans `evidence/integration/avant/mission.py`. Les tests fonctionnels vérifient le module réellement utilisé par le serveur.

Ce prototype a été créé dans cette livraison pour le sujet Explorateur. **Il ne remplace pas un projet national complet** : navigation GPS, météo réelle, capteurs physiques, authentification de production, vigilance automatique et synchronisation hors ligne durable ne sont pas implémentés. Si votre équipe développe une autre application, appliquer le skill à son code avant la remise.

## 6. Mesures : interprétation honnête

- CPU : compteur d’opérations de parcours et durées répétées ; les opérations hash ne sont pas équivalentes en coût à une comparaison.
- Mémoire : pic d’allocations Python de la fonction d’affichage, mesuré séparément. L’archive source est hors mesure et inchangée. Ce n’est ni le RSS du serveur ni la mémoire totale du système.
- Appels : fournisseur simulé d’un snapshot stable pendant un rafraîchissement, aucun appel réseau réel mesuré.
- Aucun chiffre de joules, watts, CO₂ ou d’économie globale de l’application.

Les durées changent selon la machine et la charge. Le compteur et le scénario sont publiés pour rendre la comparaison compréhensible. Les fixtures volontairement inefficaces sont annoncées comme pédagogiques.

## 7. Sécurité et limites

Le serveur écoute uniquement sur `127.0.0.1`, contrôle Host et Origin, protège les actions par en-tête dédié, limite les corps JSON et ne sert que trois fichiers statiques autorisés. Les rapports et l’UI échappent les données affichées. Les cookies de session sont HttpOnly et SameSite=Strict ; pas d’authentification de production ni TLS car il s’agit d’un laboratoire loopback.

Les scripts ne sont pas un sandbox. Ne pas exécuter de code non fiable. La détection des secrets par nom est partielle. Les vérifications de liens et d’empreintes ne protègent pas d’un attaquant modifiant simultanément le système de fichiers. La politique de mission compare des garanties déclaratives : elle ne les prouve pas.

## 8. Remise

Lire **DOSSIER-JURY.md** pour la correspondance avec le défi et **DEMONSTRATION.md** pour le parcours de présentation. Fournir le dossier du skill et les preuves selon les modalités précisées par l’organisateur. L’inscription au défi et le dépôt final ne sont pas effectués par cette livraison.

## Sources de format

- Défi : https://www.nuitdelinfo.com/defis/01a21f23-42c9-7c60-89c8-11ec0c8b6ee4
- Skills Claude Code : https://code.claude.com/docs/en/skills
- Agent Skills : https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview

## État de validation

Les tests et mesures réellement exécutés figurent dans `evidence/`. **Le skill n’a pas été exécuté dans Claude Code.** Le format, les outils locaux, le prototype et les scénarios de test sont vérifiés séparément. Ne pas présenter ces vérifications comme une validation dans Claude.
