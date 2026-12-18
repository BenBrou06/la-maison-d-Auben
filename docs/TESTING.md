# Tests

## Emplacements

- `backend/tests/` : tests Pytest backend et scénarios de validation.
- `test_reports/pytest/` : rapports JUnit/XML.
- `.emergent/testing/` : artefacts de tests navigateur Emergent.
- `tests/` : scripts de préparation ou d'exécution de petits scénarios.
- `frontend/src/constants/testIds/` : identifiants utilisés côté React.

## Configuration Pytest

[backend/pytest.ini](../backend/pytest.ini) impose par défaut :

```text
-n 2 --dist loadscope
```

Ne pas modifier `addopts` ou exécuter tous les tests en parallèle pour des scénarios dépendant d'un backend partagé. Pour lancer un fichier seul en série :

```bash
cd backend
python -m pytest tests/<fichier>.py -q -n 0
```

Ce mode série est particulièrement recommandé pour les parcours utilisant Stripe, les rate limits ou une base preview commune.

## Familles de tests

Les tests backend couvrent notamment :

- sécurité produit et rate limiting ;
- checkout Stripe et statut de paiement ;
- webhook et idempotence ;
- téléchargement limité ;
- suppression d'administrateur ;
- uploads images/fichiers ;
- newsletter, consentement et désinscription ;
- contact et e-mails ;
- avis, témoignages et modération ;
- contenu/site/FAQ ;
- conformité RGPD.

## Règle importante

Les tests doivent utiliser Preview ou un environnement isolé. Ne pas lancer un achat réel ou un scénario de webhook contre la production sans validation explicite.

## Après une modification

Préférer le plus petit test couvrant la modification :

- changement produit/Stripe : test du module produit puis test e2e ciblé ;
- changement backend public : test du routeur correspondant ;
- changement frontend : build ou test UI associé ;
- changement documentation : aucune suite automatique n'est nécessaire sauf règle interne existante.

## Résultats

`test_result.md` contient un protocole historique pour les agents de test. Lorsqu'il est utilisé dans une séquence multi-agent, suivre exactement son format YAML et ne pas écraser les tâches existantes sans raison.

Les fichiers sous `test_reports/` sont des artefacts historiques. Ils ne doivent pas être traités comme documentation source de vérité sans examen de la date et du contexte.
