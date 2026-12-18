# Règles métier

## Produits

Un produit possède au minimum :

- un slug unique ;
- un nom ;
- une catégorie ;
- une lookup key Stripe potentielle ;
- un statut ;
- du contenu éditorial ;
- éventuellement un prix, un fichier réel et des médias.

Un produit est considéré achetable uniquement si les conditions commerciales sont toutes satisfaites :

- fichier réel présent, pas placeholder ;
- prix positif ;
- devise valide ;
- lookup key valide et non ambiguë.

L'ajout d'un fichier rend normalement le produit disponible. Sa suppression le fait repasser en `coming_soon` et empêche tout nouveau checkout.

Les règles centralisées se trouvent dans `backend/product_rules.py` et doivent être utilisées plutôt que reproduites dans les routes ou pages.

## Prix et Stripe

- Le prix de référence vient de MongoDB.
- La page ne doit jamais calculer ou imposer le montant du paiement.
- Stripe Price doit être conforme au prix enregistré, à la devise et à la taxe.
- Une ancienne version Stripe peut être désactivée lors d'une synchronisation ; une référence conforme existante doit être réutilisée.
- Le montant final peut inclure une promotion calculée côté serveur.
- Le montant réellement payé doit correspondre au montant calculé avant création de session.

## Checkout

Avant création :

- vérifier que la lookup key n'est portée que par un seul produit ;
- vérifier les conditions commerciales ;
- exiger `withdrawal_waiver=true` ;
- exiger la bonne version du consentement de renonciation.

Après création :

- enregistrer la transaction avec l'ID de session ;
- ne jamais utiliser `origin_url` pour construire les URL sensibles ;
- confirmer que `session.amount_total` correspond au montant attendu ;
- expirer une session dont le montant serait incohérent.

## Commandes

Une commande est unique par `session_id`. Le webhook rejoué et le polling doivent être sûrs :

- l'enregistrement utilise une contrainte unique ou un upsert ;
- les doubles livraisons sont refusées ;
- les e-mails disposent d'états de réclamation atomiques ;
- une commande déjà existante ne déclenche pas un nouveau paiement ni une nouvelle livraison.

## Téléchargements

Le fichier payant est caché derrière un token de téléchargement unique. Ce token est limité dans le temps et dans le nombre de téléchargements.

Les valeurs actuelles documentées dans le code sont :

- durée : 30 jours ;
- limite : 25 téléchargements.

Toute modification doit mettre à jour simultanément :

- les constantes backend ;
- les pages produit ou messages publicitaires ;
- les e-mails ;
- les tests associés ;
- la documentation.

## Newsletter

- Une adresse doit fournir un consentement booléen explicite.
- Le consentement, sa date et sa version sont conservés.
- Une adresse déjà abonnée avec un consentement valide n'est pas dupliquée.
- La désinscription utilise un token aléatoire.
- Les campagnes doivent marquer les abonnés bloqués ou interrompus.

## Droit de rétractation

Pour les fichiers numériques livrés immédiatement, le client doit cocher une case d'accès immédiat et perdre son droit de rétractation. Le texte et sa version sont envoyés au backend et stockés dans la transaction/commande.

Toute modification de ce texte doit être validée juridiquement et synchronisée entre frontend, backend et pages légales.

## Contenu éditorial

Les pages, FAQ, articles et fiches produits peuvent être administrables. Les règles de mise à jour doivent :

- préserver les champs non fournis ;
- valider les liens et images ;
- conserver les anciens slugs d'article pour rediriger ;
- ne pas rendre un article supprimé accessible ;
- exclure les pages privées du sitemap.

## Avis

Un avis provient d'une invitation liée à une commande ou peut être soumis selon le flux prévu. Les témoignages publiés sont distincts des avis en attente/modérés.

Les états doivent être conservés pour éviter qu'un contenu rejeté, signalé ou supprimé réapparaisse dans le front public.

## Suppression administrative

Les suppressions sensibles peuvent exiger une confirmation textuelle ou une garde métier. Une commande ou un produit peut rester protégé si sa suppression mettrait en péril une livraison, un paiement ou une règle commerciale.
