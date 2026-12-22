from datetime import datetime, timezone

from local_demo_config import validate_local_demo


DEMO_SETTINGS = {
    "id": "site",
    "demo": True,
    "brand_name": "La Maison d'Auben",
    "tagline": "L'aubaine pour mieux s'organiser.",
    "slogans": [
        "L'aubaine pour mieux s'organiser.",
        "Des outils qui font la différence.",
        "De bonnes idées. De bons outils. Une belle aubaine.",
    ],
    "hero_intro": (
        "Vitrine locale de démonstration : contenus fictifs, aucun paiement, "
        "e-mail ou téléchargement n'est activé."
    ),
    "newsletter_title": "Recevez nos nouveaux outils et ressources gratuitement.",
    "newsletter_text": "Données fictives réservées à l'audit local.",
    "currency": "eur",
}

DEMO_CATEGORIES = [
    {"slug": "demo-budget-finance", "name": "DÉMO — Budget & Finance", "icon": "Wallet", "order": 1,
     "description": "Exemples fictifs pour l'audit local.", "demo": True},
    {"slug": "demo-travel", "name": "DÉMO — Voyages", "icon": "Plane", "order": 2,
     "description": "Exemples fictifs pour l'audit local.", "demo": True},
    {"slug": "demo-maison", "name": "DÉMO — Maison", "icon": "Home", "order": 3,
     "description": "Exemples fictifs pour l'audit local.", "demo": True},
    {"slug": "demo-automobile", "name": "DÉMO — Automobile", "icon": "Car", "order": 4,
     "description": "Exemples fictifs pour l'audit local.", "demo": True},
    {"slug": "demo-loisirs", "name": "DÉMO — Loisirs", "icon": "Dices", "order": 5,
     "description": "Exemples fictifs pour l'audit local.", "demo": True},
]

DEMO_PRODUCTS = [
    {
        "slug": "demo-budget-mensuel", "name": "DÉMO — Budget mensuel",
        "category_slug": "demo-budget-finance", "lookup_key": "demo_budget_mensuel",
        "price": None, "currency": "eur", "status": "coming_soon", "demo": True,
        "badge": "Exemple", "short_description": "Un exemple fictif de tableau de bord budgétaire.",
        "description": "Contenu de démonstration uniquement. Aucun fichier réel n'est associé à ce produit.",
        "audience": "Cette fiche sert à vérifier l'affichage local d'un produit et de ses fonctionnalités.",
        "main_image": "/images/product-desk.jpg",
        "gallery": [
            {"key": "demo-dashboard", "type": "image", "url": "/images/product-desk.jpg",
             "caption": "Visuel de démonstration"},
            {"key": "demo-savings", "type": "image", "url": "/images/article-epargne.jpg",
             "caption": "Visuel de démonstration"},
        ],
        "features": [
            {"icon": "Wallet", "title": "Vue d'ensemble", "text": "Exemple de résumé des revenus et dépenses."},
            {"icon": "Receipt", "title": "Catégories", "text": "Exemple de regroupement des opérations."},
            {"icon": "PiggyBank", "title": "Objectifs", "text": "Exemple de suivi d'une épargne fictive."},
        ],
        "benefits": [
            {"icon": "Eye", "title": "Lisibilité", "text": "Exemple de bénéfice éditorial."},
            {"icon": "Calendar", "title": "Suivi", "text": "Exemple de suivi dans le temps."},
        ],
        "contents": ["Exemple de tableau de bord", "Exemple de suivi mensuel"],
        "compatibility": ["Contenu de démonstration — aucun fichier fourni."],
        "faq": [{"q": "Ce produit est-il réel ?", "a": "Non, il s'agit d'une donnée fictive locale."}],
    },
    {
        "slug": "demo-carnet-voyage", "name": "DÉMO — Carnet de voyage",
        "category_slug": "demo-travel", "lookup_key": "demo_carnet_voyage",
        "price": None, "currency": "eur", "status": "coming_soon", "demo": True,
        "badge": "Exemple", "short_description": "Un exemple fictif pour préparer un itinéraire.",
        "description": "Contenu de démonstration uniquement. Aucun fichier réel n'est associé à ce produit.",
        "audience": "Cette fiche sert à tester les filtres de catégorie et la recherche.",
        "main_image": "/images/article-voiture.jpg",
        "features": [
            {"icon": "MapPin", "title": "Étapes", "text": "Exemple d'organisation d'un itinéraire."},
            {"icon": "Calendar", "title": "Planning", "text": "Exemple de calendrier fictif."},
        ],
        "benefits": [{"icon": "Compass", "title": "Préparation", "text": "Exemple éditorial fictif."}],
        "contents": ["Étapes fictives", "Planning fictif"],
        "compatibility": ["Contenu de démonstration — aucun fichier fourni."],
        "faq": [{"q": "Ce produit est-il réel ?", "a": "Non, il s'agit d'une donnée fictive locale."}],
    },
    {
        "slug": "demo-maison-organisee", "name": "DÉMO — Maison organisée",
        "category_slug": "demo-maison", "lookup_key": "demo_maison_organisee",
        "price": None, "currency": "eur", "status": "coming_soon", "demo": True,
        "badge": "Exemple", "short_description": "Un exemple fictif de suivi du foyer.",
        "description": "Contenu de démonstration uniquement. Aucun fichier réel n'est associé à ce produit.",
        "audience": "Cette fiche permet d'observer une autre carte et une autre fiche produit.",
        "main_image": "/images/about-maison.jpg",
        "features": [
            {"icon": "Home", "title": "Pièces", "text": "Exemple de liste de tâches domestiques."},
            {"icon": "Calendar", "title": "Entretien", "text": "Exemple de planning fictif."},
        ],
        "benefits": [{"icon": "BadgeCheck", "title": "Organisation", "text": "Exemple éditorial fictif."}],
        "contents": ["Liste fictive", "Planning fictif"],
        "compatibility": ["Contenu de démonstration — aucun fichier fourni."],
        "faq": [{"q": "Ce produit est-il réel ?", "a": "Non, il s'agit d'une donnée fictive locale."}],
    },
    {
        "slug": "demo-suivi-automobile", "name": "DÉMO — Suivi automobile",
        "category_slug": "demo-automobile", "lookup_key": "demo_suivi_automobile",
        "price": None, "currency": "eur", "status": "coming_soon", "demo": True,
        "badge": "Exemple", "short_description": "Un exemple fictif de suivi des dépenses auto.",
        "description": "Contenu de démonstration uniquement. Aucun fichier réel n'est associé à ce produit.",
        "audience": "Cette fiche permet d'inspecter les blocs éditoriaux d'un produit.",
        "main_image": "/images/article-voiture.jpg",
        "features": [
            {"icon": "Car", "title": "Dépenses", "text": "Exemple de suivi fictif des coûts."},
            {"icon": "Wrench", "title": "Entretien", "text": "Exemple de rappels fictifs."},
        ],
        "benefits": [{"icon": "BarChart3", "title": "Vue annuelle", "text": "Exemple éditorial fictif."}],
        "contents": ["Dépenses fictives", "Rappels fictifs"],
        "compatibility": ["Contenu de démonstration — aucun fichier fourni."],
        "faq": [{"q": "Ce produit est-il réel ?", "a": "Non, il s'agit d'une donnée fictive locale."}],
    },
    {
        "slug": "demo-loisirs-planning", "name": "DÉMO — Planning loisirs",
        "category_slug": "demo-loisirs", "lookup_key": "demo_loisirs_planning",
        "price": None, "currency": "eur", "status": "coming_soon", "demo": True,
        "badge": "Exemple", "short_description": "Un exemple fictif de planning d'activités.",
        "description": "Contenu de démonstration uniquement. Aucun fichier réel n'est associé à ce produit.",
        "audience": "Cette fiche complète le jeu de données fictif de la boutique.",
        "main_image": "/images/article-budget.jpg",
        "features": [
            {"icon": "Calendar", "title": "Activités", "text": "Exemple d'activités fictives."},
            {"icon": "Dices", "title": "Idées", "text": "Exemple de liste d'idées."},
        ],
        "benefits": [{"icon": "Sparkles", "title": "Inspiration", "text": "Exemple éditorial fictif."}],
        "contents": ["Idées fictives", "Planning fictif"],
        "compatibility": ["Contenu de démonstration — aucun fichier fourni."],
        "faq": [{"q": "Ce produit est-il réel ?", "a": "Non, il s'agit d'une donnée fictive locale."}],
    },
]

DEMO_ARTICLES = [
    {
        "slug": "demo-construire-son-budget", "title": "DÉMO — Construire un budget mensuel",
        "category": "DÉMO — Budget & Finance", "excerpt": "Article fictif pour vérifier la mise en page des ressources.",
        "read_time": 4, "cover_image": "/images/article-budget.jpg",
        "related_product_slugs": ["demo-budget-mensuel"], "published_at": "2026-01-15T09:00:00+00:00",
        "published": True, "demo": True,
        "content": [
            {"type": "p", "text": "Ce contenu fictif permet de vérifier la présentation d'un article sur le site local."},
            {"type": "h2", "text": "Organiser les informations"},
            {"type": "p", "text": "Les paragraphes et intertitres de cette page sont uniquement des exemples de mise en forme."},
        ],
        "cta_text": "Découvrir la fiche de démonstration.",
    },
    {
        "slug": "demo-preparer-un-voyage", "title": "DÉMO — Préparer un voyage",
        "category": "DÉMO — Voyages", "excerpt": "Exemple fictif d'article avec un autre cadrage d'image.",
        "read_time": 5, "cover_image": "/images/article-voiture.jpg",
        "related_product_slugs": ["demo-carnet-voyage"], "published_at": "2026-01-10T09:00:00+00:00",
        "published": True, "demo": True,
        "content": [
            {"type": "p", "text": "Cet article est une donnée de démonstration, sans conseil commercial réel."},
            {"type": "h2", "text": "Préparer les étapes"},
            {"type": "p", "text": "Le texte sert uniquement à observer la hiérarchie des titres et la largeur de lecture."},
        ],
        "cta_text": "Consulter le produit fictif.",
    },
    {
        "slug": "demo-organiser-la-maison", "title": "DÉMO — Organiser la maison",
        "category": "DÉMO — Maison", "excerpt": "Exemple fictif d'article de ressource.",
        "read_time": 3, "cover_image": "/images/about-maison.jpg",
        "related_product_slugs": ["demo-maison-organisee"], "published_at": "2026-01-05T09:00:00+00:00",
        "published": True, "demo": True,
        "content": [
            {"type": "p", "text": "Texte fictif destiné à alimenter la page article lors de l'audit local."},
            {"type": "h2", "text": "Créer une routine"},
            {"type": "p", "text": "Ce paragraphe ne décrit pas un produit disponible à l'achat."},
        ],
        "cta_text": "Voir la fiche de démonstration.",
    },
]

DEMO_FAQ = [
    {"id": "demo-faq-1", "question": "DÉMO — Ces produits sont-ils disponibles à l'achat ?",
     "answer": "Non. Les produits affichés sont fictifs et le parcours de paiement est désactivé.",
     "order": 1, "demo": True},
    {"id": "demo-faq-2", "question": "DÉMO — Puis-je télécharger un fichier ?",
     "answer": "Non. Aucune commande ni aucun lien de téléchargement n'est créé dans cet environnement.",
     "order": 2, "demo": True},
    {"id": "demo-faq-3", "question": "DÉMO — Les articles sont-ils réels ?",
     "answer": "Non. Le contenu éditorial est fictif et sert uniquement à l'inspection visuelle.",
     "order": 3, "demo": True},
    {"id": "demo-faq-4", "question": "DÉMO — Les formulaires envoient-ils des données ?",
     "answer": "Non. Toutes les écritures API sont bloquées en mode démo local.",
     "order": 4, "demo": True},
    {"id": "demo-faq-5", "question": "DÉMO — Les avis clients sont-ils authentiques ?",
     "answer": "Aucun avis fictif n'est affiché dans cette démonstration.",
     "order": 5, "demo": True},
]


async def seed_local_demo(db=None):
    validate_local_demo()
    if db is None:
        from database import db as database

        db = database

    await db.settings.update_one({"id": "site"}, {"$setOnInsert": DEMO_SETTINGS}, upsert=True)
    for collection_name, documents, key in (
        ("categories", DEMO_CATEGORIES, "slug"),
        ("products", DEMO_PRODUCTS, "slug"),
        ("articles", DEMO_ARTICLES, "slug"),
        ("faq", DEMO_FAQ, "id"),
    ):
        collection = getattr(db, collection_name)
        for document in documents:
            await collection.update_one(
                {key: document[key]},
                {"$setOnInsert": {**document, "created_at": datetime.now(timezone.utc).isoformat()}},
                upsert=True,
            )
