# Rapports de tests

Ce dossier contient des artefacts générés par des campagnes de tests.

- `pytest/` : rapports JUnit/XML des suites backend.
- `.gitkeep` : maintien du dossier dans Git lorsqu'il ne contient pas encore de rapports.

## Utilisation

Les rapports peuvent servir à consulter un résultat historique, mais ils ne remplacent pas l'exécution du test associé. Vérifier toujours :

- la date du rapport ;
- l'environnement utilisé ;
- le fichier de test source ;
- si le backend/API était en Preview ou en production.

Les tests doivent être relus dans [docs/TESTING.md](../docs/TESTING.md). Ne jamais utiliser un rapport ancien pour supposer qu'une modification récente est validée.
