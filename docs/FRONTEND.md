# Cartographie du frontend

## Point d'entrée

- `src/index.js` : création du root React et du `QueryClient`.
- `src/App.js` : routes principales, layout, toaster et favicon.
- `src/index.css` / `src/App.css` : variables visuelles, styles globaux et classes Tailwind.

TanStack Query est configuré avec un cache de 60 secondes et sans rafraîchissement au retour sur la fenêtre.

## Routes publiques

| Route | Composant | Fonction |
|---|---|---|
| `/` | `Home` | Présentation, produits, univers, articles, newsletter |
| `/boutique` | `Boutique` | Recherche, filtres, tri, cartes |
| `/boutique/:slug` | `ProductDetail` | Fiche produit, galerie, prix, consentement, checkout |
| `/paiement/succes` | `PaymentSuccess` | Polling du paiement et téléchargement |
| `/paiement/annule` | `PaymentCancel` | Retour d'un paiement annulé |
| `/telechargement/:token` | `DownloadPage` | Validation du lien et téléchargement |
| `/ressources` | `Blog` | Liste des articles |
| `/ressources/:slug` | `Article` | Article et produits liés |
| `/a-propos` | `About` | Présentation de la marque |
| `/contact` | `Contact` | Formulaire de contact |
| `/faq` | `Faq` | Questions fréquentes |
| `/donner-mon-avis` | `ReviewPage` | Soumission d'avis |
| `/newsletter/desinscription` | `NewsletterUnsubscribe` | Désinscription |
| `/mentions-legales`, `/cgv`, `/confidentialite`, `/politique-cookies`, `/avis-clients`, `/produits-numeriques` | `Legal` | Pages légales |
| `/admin/login` | `AdminLogin` | Authentification |
| `/admin` | `AdminDashboard` | Administration |

## Composants structurants

- `Layout` : enveloppe commune avec en-tête/pied de page.
- `Header` et `Footer` : navigation et liens légaux.
- `Seo` : titre, description, canonical, Open Graph et JSON-LD.
- `ProductCard` / `ProductSections` : présentation catalogue et fiche produit.
- `MediaCarousel` : galerie image/vidéo.
- `WithdrawalConsent` : consentement requis avant Stripe.
- `Newsletter` : formulaire d'inscription.
- `Testimonials` : affichage des témoignages publics.
- `Reveal` : apparition animée avec respect potentiel des préférences utilisateur.

## Couche API

`src/lib/api.js` exporte les appels publics et administratifs. `api` est une instance Axios dont l'interceptor ajoute automatiquement le JWT depuis `localStorage`.

Ne pas dupliquer les endpoints dans les pages : ajouter ou modifier les exports ici puis importer la fonction correspondante.

`mediaUrl()` accepte :

- une URL absolue ;
- un chemin `/...` ;
- une clé de stockage relative à transformer en `/api/media/<path>`.

## Contenu administrable

`useContent(key)` charge `/api/content`, puis fusionne les données MongoDB avec `defaultsFor(key)` situé dans `src/content/schema.js`.

Avantage : une valeur absente ou une donnée nouvellement ajoutée conserve un comportement par défaut.

`RichText` transforme un texte avec paragraphes et listes en rendu React. `InlineText` interprète uniquement les liens markdown internes, HTTPS ou `mailto`, sans injecter de HTML.

## Administration

`AdminDashboard` vérifie `adminMe()` puis rend les onglets :

- Produits ;
- Contenu produits ;
- Confiance ;
- Pages ;
- Articles ;
- FAQ ;
- Commandes ;
- Newsletter ;
- Messages.

Les sous-panneaux partagent des composants utilitaires pour les listes, les boutons, les champs image et le suivi des modifications non enregistrées.

## Checkout

`ProductDetail` exige `withdrawal_waiver` avant d'appeler `/payments/checkout`. Le frontend ne fixe jamais le montant payé : il reçoit une session Stripe et redirige vers une URL HTTPS de Checkout.

`PaymentSuccess` demande `payments/status/:session_id`, puis charge la commande lorsqu'elle est payée. Cette page ne doit pas considérer un montant côté navigateur comme une preuve de paiement.

## SEO

`Seo` est chargé sur les pages publiques pour title, description, canonical, Open Graph et JSON-LD. Les états administrateur, paiement, téléchargement et erreurs sont noindex lorsque approprié.

Le rendu public reste côté navigateur. Le sitemap réel est servi par le backend et non uniquement depuis `public/sitemap.xml`.

## Styles et conventions

- Classes Tailwind largement écrites directement dans les composants.
- Palette verte actuelle définie avec des couleurs hexadécimales, variables CSS et classes utilitaires.
- Fonts serif/sans déclarées dans Tailwind : Playfair Display et Plus Jakarta Sans.
- Composants UI regroupés dans `components/ui/`.
- Préfixe `@` configuré comme alias vers `src` par CRACO.
