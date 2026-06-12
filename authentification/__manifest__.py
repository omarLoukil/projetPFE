# -*- coding: utf-8 -*-
{
    'name': 'Authentification Client',
    'version': '15.0.1.1.0',  # Formulaire projet sans en-tête website
    'category': 'Website/Authentication',
    'summary': 'Module d\'authentification pour les clients',
    'description': """
        Module d'authentification pour les clients
        ==========================================

        Ce module permet :
        - L'inscription et authentification des clients
        - Page de connexion sans navbar
        - Redirection vers page d'accueil
        - AccÃ¨s limitÃ© aux propres donnÃ©es
    """,
    'author': 'Omar',
    'website': '',
    'depends': [
        'base',
        'website',
        'portal',
        'web',
        'mail',
    ],
    'external_dependencies': {
        'python': [],
        'bin': [],
    },
    'auto_install': False,
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/ir_sequence_data.xml',
        'views/client_views.xml',
        'views/offre_validee_views.xml',  # Ajout des vues pour le modèle offre_validee
        'views/projet_views.xml',
        'views/website_templates.xml',
        'views/website_menus.xml',
        'views/client_register_form.xml',
        'views/standalone_login.xml',
        'views/client_projects.xml',
        'views/client_dashboard.xml',
        'views/client_offres.xml',
        'views/project_form_standalone.xml',
    ],
    'assets': {
        # Les assets ont été supprimés car non utilisés
        'web.assets_frontend': [],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
