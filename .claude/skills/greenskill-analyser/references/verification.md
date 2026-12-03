# Vérifier une correction

## Plan mono-fichier

Créer un JSON UTF-8 avec exactement ces clés :

```json
{
  "path": "src/example.py",
  "sha256": "empreinte SHA-256 des octets originaux",
  "replacements": [
    {"old": "texte original exact et unique", "new": "texte corrigé"}
  ]
}
```

Respecter les retours à la ligne du fichier. Le plan peut contenir du code sensible : ne pas le publier sans revue. Le scanner seul ne génère pas de patch : Claude doit comprendre le contexte et préparer ce plan.

## Statuts

- `review_required` : signalement syntaxique, problème non confirmé.
- `preview` : diff prêt, aucun changement écrit.
- `applied_unverified` : changement écrit et syntaxe vérifiée ; comportement non prouvé.
- « vérifié sur les scénarios X » : réserver cette formulation aux tests réellement passés.
- `eligible_for_testing` : contraintes déclaratives compatibles ; aucune garantie de fonctionnement.

## Mesure

1. Définir un scénario et le contrat attendu avant optimisation.
2. Utiliser les mêmes entrées et limites pour les deux versions.
3. Comparer le résultat métier avant de publier un gain.
4. Échauffer et répéter les mesures ; alterner l'ordre des versions.
5. Publier médiane, minimum, maximum, nombre de répétitions et environnement.
6. Mesurer la mémoire dans une phase séparée ; préciser pic temporaire versus mémoire retenue.
7. Conserver les mesures brutes. Les compteurs d'opérations sont parfois plus stables qu'un temps très court.
8. Publier une absence de gain ou une régression si elle survient.

Le benchmark de démonstration utilise des données et services simulés. Un nombre d'appels simulés ne constitue pas une mesure d'énergie du réseau. La rétention mémoire du démonstrateur ne mesure pas la mémoire totale du serveur ni le coût de l'archive.

## Garde de mission

Utiliser un JSON de politique : `critical_paths` (préfixes relatifs avec `/`), `max_staleness_ms`, `max_alert_delay_ms` (entiers positifs ou null), `preserve_archive`, `isolate_users` (booléens).

Une proposition possède `kind` (`cache`, `polling`, `retention`, `compute`) et les garanties qui la concernent : `max_staleness_ms`, `max_alert_delay_ms`, `cache_scope` (`per-user`), `preserve_archive`.
L'outil refuse une limite dépassée ou manquante. Il ne déduit pas ces valeurs du code : Claude doit les établir et les tests doivent les vérifier. Une correction déclarée `compute` doit réellement rester un calcul local : le garde ne peut pas contrôler la véracité de cette déclaration.
