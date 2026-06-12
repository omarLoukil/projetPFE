# -*- coding: utf-8 -*-
{
    'name': 'Authentification Consultant',
    'version': '15.0.3.1.0',  # Suppression colonne ID Offre - sans migrations
    'category': 'Website/Authentication',
    'summary': 'Module d\'authentification pour les consultants/experts',
    'description': """
        Module d'authentification pour les consultants/experts
        ====================================================

        Ce module permet :
        - L'inscription et authentification des consultants/experts
        - Validation des offres commerciales
        - Interface spécialisée consultant
        - Tableau de bord expert avec gestion des offres

        Fonctionnalités Consultants :
        - Page de connexion expert
        - Validation/refus d'offres commerciales
        - Tableau de bord spécialisé
        - Interface moderne et responsive
    """,
    'author': 'Omar',
    'website': '',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'web',
        'mail',
        'website',
        'authentification',  # Module client
        'authentification_commercial'  # Module commercial
    ],
    'data': [
        # Sécurité
        'security/security_groups.xml',
        'security/ir.model.access.csv',
        
        # Données
        'data/ir_sequence_data.xml',
        
        # Vues
        'views/consultant_views.xml',
        'views/consultant_templates.xml',
        'views/consultant_login.xml',
        'views/consultant_dashboard_with_offers.xml',
        'views/offre_details_card.xml',
        'views/menu.xml',
        
        # Contrôleurs
        'controllers/main_views.xml',
    ],
    'demo': [],
    'assets': {},
    'installable': True,
    'auto_install': False,
    'application': True,
    'sequence': 1,
}
