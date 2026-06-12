# -*- coding: utf-8 -*-
{
    'name': 'Portail d\'Authentification',
    'version': '15.0.1.0.0',
    'category': 'Website/Authentication',
    'summary': 'Portail d\'accueil pour l\'authentification multi-rôles',
    'description': """
        Portail d'authentification multi-rôles avec table dynamique
        ==========================================================

        Ce module fournit un portail d'accueil élégant avec une interface de table
        dynamique permettant aux utilisateurs de choisir leur type de connexion :

        - ⚫ **Commercial** : Affiché par défaut dans la table principale
        - 🔵 **Client** : Accessible via onglet en haut
        - 🟣 **Consultant** : Accessible via onglet en haut

        Fonctionnalités :
        - Interface de table unique avec Commercial par défaut
        - Onglets cliquables en haut pour Client et Consultant
        - Basculement dynamique entre les types d'authentification
        - Design moderne et responsive
        - JavaScript pour transitions fluides
        - Intégration avec les modules d'authentification existants

        Interface :
        - Navbar simplifiée (Sign In + Contact Us)
        - Onglets Client/Consultant en haut
        - Table principale affichant Commercial par défaut
        - Boutons d'action pour connexion/inscription

        Dépendances :
        - Module 'authentification' (Client)
        - Module 'authentification_commercial' (Commercial)
        - Module 'authentification_consultant' (Consultant)
    """,
    'author': 'Omar',
    'website': '',
    'depends': [
        'base',
        'website',
        'portal',
        'authentification',
        'authentification_commercial',
        'authentification_consultant',
    ],
    'data': [
        'views/portal_templates.xml',
        'views/portal_homepage.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'authentification_portal/static/src/css/portal_style.css',
            'authentification_portal/static/src/js/portal_auth.js',
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
