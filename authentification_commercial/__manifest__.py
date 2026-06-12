# -*- coding: utf-8 -*-
{
    'name': "Authentification Commercial",
    'version': '15.0.1.0.2',
    'category': 'Sales',
    'summary': 'Module de gestion des commerciaux',
    'description': """
        Module de gestion des commerciaux.
        Fonctionnalités :
        - Gestion des commerciaux
        - Gestion des services
        - Tableau de bord commercial
    """,
    'author': 'Votre Nom',
    'website': 'https://www.votresite.com',
    'depends': [
        'base',
        'mail',
        'project',
        'product',
        'authentification',
    ],
    'data': [
        # Security
        'security/ir.model.access.csv',
        
        # Data
        'data/ir_sequence_data.xml',
        'data/service_demo_data.xml',
        'data/sync_services_products.xml',
        
        # Vues principales
        'views/actions_views.xml',
        'views/menu_views.xml',
        
        # Vues des modèles principaux
        'views/commercial_views.xml',
        'views/commercial_project_views.xml',
        'views/commercial_projet_detail.xml',
        'views/commercial_offer_views.xml',
        'views/commercial_offer_form.xml',
        'views/commercial_offers_list.xml',
        'views/service_views.xml',
        'views/service_selection_views.xml',
        'views/service_selection_web.xml',
        
        # Vues des clients et consultants
        'views/commercial_clients_views.xml',
        'views/commercial_consultants_views.xml',
        
        # Vues web et authentification
        'views/commercial_layout.xml',
        'views/commercial_login.xml',
        'views/commercial_register.xml',
        'views/commercial_dashboard.xml',
    ],
    'demo': [],
    'assets': {
        'web.assets_backend': [
            'authentification_commercial/static/src/js/dashboard_logger.js',
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
