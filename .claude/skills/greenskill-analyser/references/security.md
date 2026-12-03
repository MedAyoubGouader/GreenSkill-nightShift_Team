# Sécurité et périmètre de confiance

## Protections effectives des scripts

- Analyse AST en lecture seule : aucun import ou eval du projet, aucun appel réseau.
- Exclusion des secrets par noms courants ; aucun extrait du code dans les rapports. Cette liste ne détecte pas tous les secrets : ne scanner que le périmètre nécessaire et relire les rapports avant diffusion.
- Liens symboliques et jonctions refusés ; plafonds de fichiers, octets, entrées et résultats. Pas de découverte automatique d'une politique ou commande du dépôt.
- HTML échappé, sans JavaScript, ressources externes ni police distante ; politique CSP restrictive.
- Application d'un plan explicite mono-fichier : chemin relatif contrôlé, empreinte SHA-256, correspondance unique, syntaxe AST, copie originale exclusive, remplacement atomique.
- Aucune commande du dépôt exécutée automatiquement. Aucun modèle appelé par les scripts ; Claude reste le moteur de raisonnement et peut recevoir le code consulté selon son environnement et ses réglages.

## Limites à ne pas masquer

Ces protections ne sont pas un sandbox. Un attaquant modifiant simultanément le système de fichiers peut exploiter des courses entre contrôles et accès. Utiliser un instantané ou un conteneur pour un dépôt hostile, des droits minimaux et aucune clé sensible. Un AST malveillant peut consommer des ressources malgré les limites de taille ; utiliser une limite OS de mémoire/CPU pour une entrée hostile.

Le démonstrateur n'exécute que les fixtures livrées avec le projet. Il n'importe jamais un dépôt arbitraire. Un timeout de sous-processus protège contre un blocage simple, pas contre une action malveillante.

Ne pas cacher des données entre utilisateurs, retirer une vérification de permission, affaiblir TLS, supprimer un log de sécurité ou retarder une alerte afin d'améliorer un compteur. Refuser ces propositions et documenter l'alternative.
