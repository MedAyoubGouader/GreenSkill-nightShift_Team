# Règles et conditions d'équivalence

Le scanner Python propose six familles de candidats. Il ne mesure pas le gaspillage et ne prouve ni les types ni les flux de données. Les alias importés sont reconnus mais leur réaffectation peut produire un faux positif. Les clients réseau personnalisés ne sont pas tous reconnus. Une fonction déclarée dans une boucle ne doit pas être considérée comme appelée par cette boucle.

| ID | Motif | Vérifier avant correction | Preuve utile |
|---|---|---|---|
| GS001 | Appel requests/httpx/urllib connu dans une boucle | Requêtes identiques ? Snapshot autorisé ? Écriture ou lecture ? Utilisateur ? Fraîcheur ? | Compteur de requêtes et réponse équivalente |
| GS002 | Boucle ou compréhension imbriquée | Cardinalité, clés hachables, ordre, doublons, mutation | Opérations et durée ; premier résultat conservé |
| GS003 | Accumulation `+=` d'une chaîne connue dans une boucle | Optimisations du runtime, volume, mémoire du join, exceptions | Mesures temps et mémoire séparées |
| GS004 | Ouverture ou lecture/écriture de fichier dans une boucle | Évolution du fichier, ordre, fermeture, durabilité | Nombre d'E/S et contenu identique |
| GS005 | `.read()` / `.readlines()` sans taille | Type réel de l'objet, taille attendue, besoin d'accès aléatoire | Mémoire et résultat ; candidat faible confiance |
| GS006 | Ajout à une collection créée au niveau module | Durée de vie, bornage existant, besoin d'archive, concurrence | Taille retenue ; archive et affichage vérifiés |

## Autres langages : revue guidée

- JavaScript/TypeScript : fetch dans une boucle, polling redondant, écouteurs ou timers sans nettoyage, recherches répétées avec find/filter dans map, collections persistantes non bornées. Ne pas confondre concurrence et diminution du travail.
- React : vérifier dépendances, cycle de vie et profilage avant memo/useMemo. Ne pas cacher une donnée critique ou inter-utilisateurs.
- SQL/ORM : N+1, chargement excessif, pagination. Préserver autorisations, ordre stable et cohérence des transactions.
- C# : concaténation dans une boucle vers StringBuilder si le contexte le justifie ; mesurer et conserver exceptions/formatage.

Ces voies sont des instructions pour Claude, pas des langages pris en charge par l'analyseur automatique fourni. Ne pas annoncer de taux de couverture multi-langage.

## Exemple : préserver les doublons

Une recherche linéaire qui retourne le premier élément doit devenir un index « premier gagnant » (`setdefault`) et non une compréhension dict qui garderait le dernier. Si les clés peuvent être non hachables, ne pas appliquer cette transformation sans preuve de type ou solution de repli.

## Exemple : fraîcheur

Un cache de 60 secondes n'est pas compatible avec un âge maximal de 2 secondes. Ne pas remplacer un polling par un autre mécanisme sans vérifier la réception, la reconnexion et les délais. Les valeurs de démonstration ne sont pas des recommandations médicales ou opérationnelles.
