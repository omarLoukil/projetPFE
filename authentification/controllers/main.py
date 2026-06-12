# -*- coding: utf-8 -*-

import json
from odoo import http, _, fields
from odoo.http import request
from odoo.addons.auth_signup.models.res_users import SignupError
from odoo.addons.web.controllers.main import ensure_db, Home
from odoo.exceptions import UserError
import logging
import werkzeug

_logger = logging.getLogger(__name__)


class AuthClientController(http.Controller):

    # ===== AUTHENTIFICATION CLIENTS =====

    @http.route('/auth/client/register', type='http', auth="public", website=False, csrf=False, methods=['GET', 'POST'])
    def client_register_form(self, **post):
        """Affiche le formulaire d'inscription client"""
        # Permettre l'inscription même si un utilisateur est connecté (pour les tests)
        # Commenté temporairement pour permettre l'ajout de nouveaux clients
        # if request.session.uid:
        #     # Vérifier s'il s'agit d'un client existant
        #     client = request.env['auth.client'].sudo().search([('user_id', '=', request.session.uid)], limit=1)
        #     if client:
        #         return request.redirect('/auth/client/dashboard')
        #     # Si c'est un autre type d'utilisateur, permettre l'inscription
        #     _logger.info(f"Utilisateur connecté {request.session.uid} mais pas un client, autorisation d'inscription")
            
        if request.httprequest.method == 'POST':
            return self._process_client_registration(post)

        # GET request - Affichage du formulaire
        values = {}
        errors = {}
        
        # Récupérer les valeurs de la session si elles existent (en cas d'erreur de validation)
        if request.session.get('auth_client_register_values'):
            values = request.session['auth_client_register_values']
            errors = request.session.get('auth_client_register_errors', {})
            # Nettoyer la session après utilisation
            request.session.pop('auth_client_register_values', None)
            request.session.pop('auth_client_register_errors', None)
        
        return request.render('authentification.client_register_form', {
            'values': values,
            'errors': errors
        })

    def _process_client_registration(self, post):
        """Traite l'inscription d'un nouveau client"""
        try:
            # Validation des données
            errors = self._validate_registration_data(post)

            if errors:
                # Stocker les données dans la session pour les réafficher en cas d'erreur
                request.session['auth_client_register_values'] = post
                request.session['auth_client_register_errors'] = errors
                return request.redirect('/auth/client/register')

            # Créer le client SANS utilisateur Odoo pour simplifier
            client_vals = {
                'nom': post.get('nom'),
                'prenom': post.get('prenom'),
                'nomSociete': post.get('nomSociete', ''),
                'email': post.get('email'),
                'telephone': post.get('telephone'),
                'adresse': post.get('adresse'),
                'motDePasse': post.get('motDePasse'),
            }

            # Créer le client directement
            client = request.env['auth.client'].sudo().create(client_vals)
            _logger.info(f'✅ Client créé avec succès: {client.id} pour {post.get("email")}')

            # Rediriger vers la page de connexion avec un message de succès
            return request.render('authentification.client_login_standalone', {
                'success': f'✅ Inscription réussie ! Bienvenue {client.prenom} {client.nom}. Vous pouvez maintenant vous connecter.',
                'values': {'email': post.get('email')}
            })

        except Exception as e:
            _logger.error('Erreur lors de l\'inscription client: %s', str(e))
            return request.render('authentification.client_register_form', {
                'error': f'Une erreur est survenue lors de l\'inscription: {str(e)}',
                'values': post
            })

    def _validate_registration_data(self, post):
        """Valide les données d'inscription"""
        errors = {}

        import re

        # Validation du nom
        if not post.get('nom') or not post.get('nom').strip():
            errors['nom'] = 'Le nom est obligatoire'
        elif not re.match(r'^[a-zA-ZÀ-ÿ\s]+$', post.get('nom').strip()):
            errors['nom'] = 'Le nom ne doit contenir que des lettres'

        # Validation du prénom
        if not post.get('prenom') or not post.get('prenom').strip():
            errors['prenom'] = 'Le prénom est obligatoire'
        elif not re.match(r'^[a-zA-ZÀ-ÿ\s]+$', post.get('prenom').strip()):
            errors['prenom'] = 'Le prénom ne doit contenir que des lettres'

        # Validation de l'email
        if not post.get('email'):
            errors['email'] = 'L\'email est obligatoire'
        else:
            # Vérifier le format de l'email
            email_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
            if not re.match(email_regex, post.get('email')):
                errors['email'] = 'Format d\'email invalide'
            else:
                # Vérifier si l'email existe déjà
                existing_client = request.env['auth.client'].sudo().search([('email', '=', post.get('email'))])
                if existing_client:
                    errors['email'] = 'Un client avec cet email existe déjà'

                existing_user = request.env['res.users'].sudo().search([('login', '=', post.get('email'))])
                if existing_user:
                    errors['email'] = 'Un utilisateur avec cet email existe déjà'

        # Validation du téléphone (8 chiffres exactement)
        if not post.get('telephone'):
            errors['telephone'] = 'Le téléphone est obligatoire'
        else:
            # Nettoyer le numéro (enlever espaces, tirets, etc.)
            clean_phone = re.sub(r'[^\d]', '', post.get('telephone'))
            if len(clean_phone) != 8 or not clean_phone.isdigit():
                errors['telephone'] = 'Le numéro de téléphone doit contenir exactement 8 chiffres'

        # Validation de l'adresse
        if not post.get('adresse') or not post.get('adresse').strip():
            errors['adresse'] = 'L\'adresse est obligatoire'
        elif len(post.get('adresse').strip()) < 10:
            errors['adresse'] = 'L\'adresse doit contenir au moins 10 caractères'

        # Validation du mot de passe
        if not post.get('motDePasse'):
            errors['motDePasse'] = 'Le mot de passe est obligatoire'
        elif len(post.get('motDePasse', '')) < 6:
            errors['motDePasse'] = 'Le mot de passe doit contenir au moins 6 caractères'

        # Validation de la confirmation du mot de passe
        if not post.get('confirmMotDePasse'):
            errors['confirmMotDePasse'] = 'La confirmation du mot de passe est obligatoire'
        elif post.get('motDePasse') != post.get('confirmMotDePasse'):
            errors['confirmMotDePasse'] = 'Les mots de passe ne correspondent pas'

        return errors

    @http.route('/auth/client/login', type='http', auth="public", website=True, csrf=True, methods=['GET', 'POST'])
    def client_login_form(self, **post):
        """Affiche le formulaire de connexion client"""
        # Vérifier si c'est une requête POST (soumission du formulaire)
        if request.httprequest.method == 'POST':
            try:
                email = (post.get('email') or '').strip()
                password = post.get('motDePasse')
                
                # Validation des champs
                if not email or not password:
                    return request.render('authentification.client_login_standalone', {
                        'error': 'Veuillez fournir une adresse email et un mot de passe.',
                        'values': {'email': email}
                    })
                
                # Vérifier les identifiants
                client = request.env['auth.client'].sudo().search([
                    ('email', '=', email)
                ], limit=1)
                
                # Vérifier si le client existe et le mot de passe est correct
                if not client or not client.verify_password(password):
                    _logger.warning(f'Tentative de connexion échouée pour l\'email: {email}')
                    return request.render('authentification.client_login_standalone', {
                        'error': 'Email ou mot de passe incorrect.',
                        'values': {'email': email}
                    })
                
                # Vérifier si le compte est actif
                if not client.active:
                    return request.render('authentification.client_login_standalone', {
                        'error': 'Votre compte est désactivé. Veuillez contacter le support.',
                        'values': {'email': email}
                    })
                
                # Créer un utilisateur Odoo si nécessaire
                if not client.user_id:
                    try:
                        user_vals = {
                            'name': f"{client.prenom} {client.nom}".strip(),
                            'login': client.email,
                            'password': password,  # Utiliser le mot de passe en clair pour la création
                            'groups_id': [(6, 0, [request.env.ref('base.group_portal').id])],
                            'active': True,
                        }
                        user = request.env['res.users'].sudo().create(user_vals)
                        client.sudo().write({'user_id': user.id})
                        _logger.info(f'Utilisateur Odoo créé pour le client {client.email}: {user.id}')
                        # Forcer la synchronisation du cache après création d'utilisateur
                        request.env.cr.commit()
                        import time
                        time.sleep(0.5)  # Petit délai pour permettre la synchronisation
                    except Exception as user_creation_error:
                        _logger.error(f'Erreur lors de la création de l\'utilisateur Odoo: {str(user_creation_error)}')
                        return request.render('authentification.client_login_standalone', {
                            'error': 'Erreur lors de la création du compte utilisateur. Veuillez contacter le support.',
                            'values': {'email': email}
                        })
                
                # Si on arrive ici, c'est que la connexion a réussi
                # Mettre à jour la date de dernière connexion
                client.sudo().write({'derniere_connexion': fields.Datetime.now()})
                
                # Connecter l'utilisateur avec gestion d'erreur améliorée
                try:
                    _logger.info(f'Tentative d\'authentification pour {client.user_id.login} avec DB: {request.db}')
                    request.session.authenticate(request.db, client.user_id.login, password)
                    _logger.info(f'Authentification réussie pour {client.user_id.login}')
                except Exception as auth_error:
                    _logger.error(f'Erreur d\'authentification pour {client.user_id.login}: {str(auth_error)}')
                    # Essayer de réinitialiser le mot de passe de l'utilisateur Odoo
                    try:
                        client.user_id.sudo().write({'password': password})
                        _logger.info(f'Mot de passe réinitialisé pour l\'utilisateur {client.user_id.login}')
                        # Réessayer l'authentification
                        request.session.authenticate(request.db, client.user_id.login, password)
                        _logger.info(f'Authentification réussie après réinitialisation du mot de passe pour {client.user_id.login}')
                    except Exception as retry_error:
                        _logger.error(f'Échec de l\'authentification même après réinitialisation: {str(retry_error)}')
                        return request.render('authentification.client_login_standalone', {
                            'error': 'Problème d\'authentification. Veuillez contacter le support.',
                            'values': {'email': email}
                        })
                
                # Mettre à jour les informations de session
                request.session.update({
                    'client_id': client.id,
                    'client_nom': client.nom,
                    'client_prenom': client.prenom,
                    'client_email': client.email
                })
                
                # Vérifier s'il y a une URL de redirection dans la session
                redirect_url = request.params.get('redirect') or '/auth/client/dashboard'
                return request.redirect(redirect_url)
                
            except Exception as e:
                _logger.error(f'Erreur lors de la connexion: {str(e)}', exc_info=True)
                return request.render('authentification.client_login_standalone', {
                    'error': 'Une erreur est survenue lors de la connexion. Veuillez réessayer.',
                    'values': {'email': post.get('email', '')}
                })
                
        # Afficher le formulaire de connexion pour les requêtes GET
        return request.render('authentification.client_login_standalone', {})

    def _process_client_login(self, post):
        """Traite la connexion d'un client"""
        try:
            email = (post.get('email') or '').strip()
            password = post.get('password')
            redirect_url = post.get('redirect', '/my')

            if not email or not password:
                request.session['auth_client_login_error'] = True
                request.session['auth_client_login_message'] = 'Veuillez fournir une adresse email et un mot de passe.'
                return request.redirect('/auth/client/login')

            # Rechercher le client par email
            client = request.env['auth.client'].sudo().search([
                ('email', '=', email)
            ], limit=1)

            # Vérifier si le client existe
            if not client:
                _logger.warning(f'Tentative de connexion échouée - Email inconnu: {email}')
                request.session['auth_client_login_error'] = True
                request.session['auth_client_login_message'] = 'Email ou mot de passe incorrect.'
                return request.redirect('/auth/client/login')

            # Vérifier le mot de passe
            if not client.verify_password(password):
                _logger.warning(f'Tentative de connexion échouée - Mot de passe incorrect pour: {email}')
                request.session['auth_client_login_error'] = True
                request.session['auth_client_login_message'] = 'Email ou mot de passe incorrect.'
                return request.redirect('/auth/client/login')
                
            # Vérifier si le compte est actif
            if not client.active:
                _logger.warning(f'Tentative de connexion échouée - Compte désactivé: {email}')
                request.session['auth_client_login_error'] = True
                request.session['auth_client_login_message'] = 'Votre compte est désactivé. Veuillez contacter le support.'
                return request.redirect('/auth/client/login')
                
            # Vérifier que l'utilisateur associé existe
            if not client.user_id:
                _logger.error(f'Erreur de connexion - Aucun utilisateur associé pour le client: {email}')
                request.session['auth_client_login_error'] = True
                request.session['auth_client_login_message'] = 'Erreur de configuration du compte. Veuillez contacter le support.'
                return request.redirect('/auth/client/login')
            
            # Connecter l'utilisateur
            try:
                request.session.authenticate(request.db, client.user_id.login, password)
                _logger.info(f'Connexion réussie pour le client: {email}')
                
                # Stocker les informations du client en session
                request.session.update({
                    'client_id': client.id,
                    'client_email': client.email,
                    'client_nom': client.nom,
                    'client_prenom': client.prenom
                })
                
                # Mettre à jour la dernière connexion
                client.sudo().write({'derniere_connexion': fields.Datetime.now()})
                
                # Forcer la redirection vers le tableau de bord après connexion
                dashboard_url = '/auth/client/dashboard'
                return request.redirect(dashboard_url, local_redirect=False)
                
            except Exception as auth_error:
                _logger.error(f'Erreur lors de l\'authentification de l\'utilisateur {email}: {str(auth_error)}')
                request.session['auth_client_login_error'] = True
                request.session['auth_client_login_message'] = 'Erreur lors de la connexion. Veuillez réessayer.'
                return request.redirect('/auth/client/login')
                
        except Exception as e:
            _logger.error(f'Erreur lors de la connexion client: %s', str(e))
            return request.render('authentification.client_login_standalone', {
                'error': f'Une erreur est survenue lors de la connexion: {str(e)}',
                'values': post
            })

    @http.route('/auth/client/logout', type='http', auth="public", website=True)
    def client_logout(self, **kw):
        """Déconnecte le client"""
        # Nettoyer les données client de la session
        if 'client_id' in request.session:
            del request.session['client_id']
        if 'client_email' in request.session:
            del request.session['client_email']
        if 'client_nom' in request.session:
            del request.session['client_nom']

        request.session.logout(keep_db=True)
        return request.redirect('/auth/client/login')

    @http.route('/auth/client/create-test-client', type='http', auth="public")
    def create_test_client(self, **kw):
        """Crée un client de test pour les tests"""
        try:
            # Vérifier si le client de test existe déjà
            test_email = 'test@client.com'
            existing_client = request.env['auth.client'].sudo().search([('email', '=', test_email)], limit=1)

            if existing_client:
                # Connecter automatiquement le client existant
                request.session['client_id'] = existing_client.id
                return f"""
                <h2>✅ Client de test connecté</h2>
                <p><strong>Email:</strong> {existing_client.email}</p>
                <p><strong>Nom:</strong> {existing_client.nom} {existing_client.prenom}</p>
                <br>
                <a href="/auth/client/create-project" style="background: #007bff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">
                    🚀 Créer un nouveau projet (avec besoins)
                </a>
                <br><br>
                <a href="/auth/client/projects" style="background: #28a745; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">
                    📊 Voir les projets existants
                </a>
                """

            # Créer un nouveau client de test
            client_data = {
                'nom': 'Test',
                'prenom': 'Client',
                'email': test_email,
                'telephone': '12345678',
                'adresse': '123 Rue de Test, Tunis',
                'nomSociete': 'Société Test SARL',
                'motDePasse': 'test123',
                'active': True
            }

            # Créer le client
            client = request.env['auth.client'].sudo().create(client_data)

            # Connecter automatiquement le client
            request.session['client_id'] = client.id

            return f"""
            <h2>✅ Client de test créé et connecté</h2>
            <p><strong>Email:</strong> {client.email}</p>
            <p><strong>Nom:</strong> {client.nom} {client.prenom}</p>
            <br>
            <a href="/auth/client/create-project" style="background: #007bff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">
                🚀 Créer un nouveau projet (avec besoins)
            </a>
            <br><br>
            <a href="/auth/client/projects" style="background: #28a745; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">
                📊 Voir les projets existants
            </a>
            """

        except Exception as e:
            return f"<h2>❌ Erreur lors de la création du client de test</h2><p>{str(e)}</p>"

    @http.route('/auth/client/test-project-form', type='http', auth="public")
    def test_project_form(self, **kw):
        """Route de test pour le formulaire de projet sans authentification"""
        try:
            # Données de test pour le formulaire
            types_projet = [
                ('optimisation', 'Optimisation des Processus'),
                ('modernisation', 'Modernisation de Système'),
                ('ia', 'Intelligence Artificielle'),
                ('si', 'Système d\'Information')
            ]

            secteurs = [
                ('industrie', 'Industrie'),
                ('commerce', 'Commerce'),
                ('services', 'Services'),
                ('finance', 'Finance'),
                ('immobilier', 'Immobilier'),
                ('transport', 'Transport'),
                ('technologie', 'Technologie'),
                ('tourisme', 'Tourisme'),
                ('public', 'Secteur Public'),
                ('autre', 'Autre')
            ]

            values = {
                'types_projet': types_projet,
                'secteurs': secteurs,
                'form_data': {},
                'error': None,
                'success': None
            }

            return request.render('authentification.project_form_standalone', values)

        except Exception as e:
            return f"<h2>❌ Erreur lors du test du formulaire</h2><p>{str(e)}</p>"

    @http.route('/auth/client/test/<string:email>', type='http', auth="public", website=True)
    def test_client(self, email, **kw):
        """Test rapide d'un client spécifique"""
        try:
            client = request.env['auth.client'].sudo().search([('email', '=', email)], limit=1)
            if not client:
                return f"<h1>Client non trouvé pour email: {email}</h1>"

            user_info = "AUCUN UTILISATEUR LIÉ"
            if client.user_id:
                user_info = f"Utilisateur ID: {client.user_id.id}, Login: {client.user_id.login}, Actif: {client.user_id.active}"

            return f"""
            <html>
            <head><title>Test Client {email}</title></head>
            <body style="font-family: Arial, sans-serif; margin: 20px;">
                <h1>Test Client: {email}</h1>
                <p><strong>Client ID:</strong> {client.id}</p>
                <p><strong>Nom:</strong> {client.nom}</p>
                <p><strong>Email:</strong> {client.email}</p>
                <p><strong>User ID:</strong> {client.user_id.id if client.user_id else 'MANQUANT'}</p>
                <p><strong>Utilisateur:</strong> {user_info}</p>
                <p><a href="/auth/debug/clients" style="background: #007bff; color: white; padding: 10px; text-decoration: none; border-radius: 5px;">Voir tous les clients</a></p>
                <p><a href="/auth/client/login" style="background: #28a745; color: white; padding: 10px; text-decoration: none; border-radius: 5px;">Tester la connexion</a></p>
            </body>
            </html>
            """
        except Exception as e:
            return f"<h1>Erreur: {str(e)}</h1>"

    @http.route('/auth/client/dashboard', type='http', auth="user", website=True)
    def client_dashboard(self, **kw):
        """Tableau de bord client avec message de bienvenue et boutons"""
        try:
            # Vérifier si l'utilisateur a un client associé
            client = request.env['auth.client'].sudo().search([('user_id', '=', request.uid)], limit=1)
            
            if not client:
                return request.redirect('/auth/client/login?error=no_client_account')
            
            # Récupérer la dernière connexion
            derniere_connexion = client.derniere_connexion
            if derniere_connexion:
                derniere_connexion = fields.Datetime.context_timestamp(request, fields.Datetime.from_string(derniere_connexion)).strftime('%d/%m/%Y %H:%M')
            else:
                derniere_connexion = 'Première connexion'
                
            # Mettre à jour les informations de session
            request.session.update({
                'client_id': client.id,
                'client_email': client.email,
                'client_nom': client.nom,
                'client_prenom': client.prenom
            })
            
            # Récupérer les projets du client pour le résumé
            projects = request.env['auth.projet'].sudo().search([
                ('client_id', '=', client.id),
                ('active', '=', True)
            ], order='dateCreation desc', limit=5)

            # Calculer les statistiques
            total_projects = len(request.env['auth.projet'].sudo().search([('client_id', '=', client.id), ('active', '=', True)]))
            total_budget = sum(project.budget_total or 0 for project in projects)
            total_besoins = 0

            # Récupérer les besoins pour chaque projet
            projects_with_besoins = []
            for project in projects:
                besoins = request.env['auth.projet.besoin'].sudo().search([('projet_id', '=', project.id)])
                total_besoins += len(besoins)
                _logger.info(f"[DASHBOARD DEBUG] Projet {project.id} ({project.titre}): {len(besoins)} besoins trouvés")
                if besoins:
                    _logger.info(f"[DASHBOARD DEBUG] Détails: {[(b.id, b.description[:30]) for b in besoins]}")
                projects_with_besoins.append({
                    'project': project,
                    'besoins_count': len(besoins),
                    'besoins': besoins[:3]  # Limiter à 3 besoins pour l'affichage
                })

            _logger.info(f"[DASHBOARD DEBUG] Total besoins calculé: {total_besoins}")

            # Préparer les données pour le template
            values = {
                'page_title': 'Tableau de Bord Client',
                'full_name': f"{client.prenom} {client.nom}".strip(),
                'email': client.email,
                'client': client,
                'projects': projects_with_besoins,
                'total_projects': total_projects,
                'total_budget': total_budget,
                'total_besoins': total_besoins,
                'derniere_connexion': derniere_connexion
            }
            
            # Rendre le template du tableau de bord avec les données
            return request.render('authentification.client_dashboard', values, headers={
                'Content-Type': 'text/html; charset=utf-8',
                'X-Frame-Options': 'SAMEORIGIN',
                'X-Content-Type-Options': 'nosniff',
                'X-XSS-Protection': '1; mode=block',
            })
            
        except Exception as e:
            _logger.error(f"Erreur dans client_dashboard: {str(e)}")
            return request.redirect('/auth/client/login?error=internal_error')

    @http.route('/auth/client/projects', type='http', auth="user", website=True)
    def client_projects(self, **kw):
        """Vue des projets pour les clients authentifiés"""
        _logger.info("=== DÉBUT client_projects ===")
        try:
            _logger.info(f"Recherche du client pour l'utilisateur {request.uid}")
            # Vérifier si l'utilisateur a un client associé
            client = request.env['auth.client'].sudo().search([('user_id', '=', request.uid)], limit=1)
            _logger.info(f"Client trouvé : {client.id if client else 'Aucun'}")
            
            if not client:
                return request.redirect('/auth/client/login?error=no_client_account')
                
            # Mettre à jour les informations de session
            client_id = client.id
            client_nom = client.nom
            request.session.update({
                'client_id': client_id,
                'client_nom': client_nom,
                'client_email': client.email,
                'client_prenom': client.prenom
            })

            # Vérifier si l'utilisateur a accès à ce client
            if not client_id or str(client_id) != str(client.id):
                return request.redirect('/auth/client/login?error=unauthorized')

            # Essayer d'utiliser le modèle auth.projet s'il existe
            try:
                # Récupérer les projets du client connecté uniquement
                try:
                    _logger.info("=== DÉBUT RÉCUPÉRATION PROJETS ===")
                    _logger.info(f"Client ID: {client.id}, Type: {type(client.id)}")
                    
                    # Vérifier si le modèle auth.projet existe
                    if 'auth.projet' not in request.env:
                        _logger.error("Le modèle 'auth.projet' n'existe pas dans l'environnement")
                    else:
                        _logger.info("Le modèle 'auth.projet' est disponible")
                    
                    # Construire le domaine de recherche
                    domain = [
                        ('client_id', '=', int(client.id)),
                        ('active', '=', True)
                    ]
                    _logger.info(f"Domaine de recherche: {domain}")
                    
                    # Essayer de récupérer les projets
                    try:
                        projects = request.env['auth.projet'].sudo().search(domain)
                        _logger.info(f"{len(projects)} projets trouvés")
                        _logger.info(f"Détails des projets: {[(p.id, p.titre) for p in projects]}")
                    except Exception as e:
                        _logger.error(f"Erreur lors de la recherche des projets: {str(e)}", exc_info=True)
                        raise
                    
                    _logger.info("=== FIN RÉCUPÉRATION PROJETS ===")
                except Exception as e:
                    _logger.error(f'Erreur lors de la récupération des projets: {str(e)}', exc_info=True)
                    projects = request.env['auth.projet']

                # Construire la page HTML
                _logger.info("Construction de la page HTML")
                projects_html = ""
                if projects:
                    _logger.info(f"Traitement de {len(projects)} projets")
                    for project in projects:
                        # Récupérer les besoins du projet
                        besoins = request.env['auth.projet.besoin'].sudo().search([('projet_id', '=', project.id)])
                        besoins_count = len(besoins)
                        _logger.info(f"[DEBUG BESOINS] Projet {project.id} ({project.titre}): {besoins_count} besoins trouvés")
                        if besoins:
                            _logger.info(f"[DEBUG BESOINS] Détails: {[(b.id, b.description[:50]) for b in besoins]}")

                        # Calculer le budget total des besoins
                        budget_besoins = sum(besoin.budget or 0 for besoin in besoins)

                        # Déterminer la couleur de priorité
                        priority_colors = {
                            'faible': '#28a745',
                            'moyenne': '#ffc107',
                            'haute': '#ff9800',
                            'urgente': '#dc3545'
                        }
                        _logger.info(f"[DEBUG PRIORITE] Type: {type(project.priorite)} - Value: {project.priorite}")

                        priority_key = project.priorite
                        if isinstance(priority_key, dict):
                            priority_key = priority_key.get('value') or str(
                                priority_key)  # Ou utilisez une valeur par défaut raisonnable
                        priority_color = priority_colors.get(str(priority_key), '#6c757d')

                        # Déterminer l'icône du type
                        type_icons = {
                            'site_web': 'fas fa-globe',
                            'application_mobile': 'fas fa-mobile-alt',
                            'logiciel_metier': 'fas fa-laptop-code',
                            'ecommerce': 'fas fa-shopping-cart',
                            'formation': 'fas fa-graduation-cap',
                            'conseil': 'fas fa-comments',
                            'maintenance': 'fas fa-tools',
                            'autre': 'fas fa-project-diagram'
                        }
                        type_icon = type_icons.get(project.typeProjet, 'fas fa-project-diagram')

                        # Obtenir le libellé du secteur
                        secteur_labels = {
                            'industrie': 'Industrie et Manufacturing',
                            'commerce': 'Commerce et Distribution',
                            'services': 'Services et Consulting',
                            'finance': 'Finance et Banque',
                            'immobilier': 'Immobilier et Construction',
                            'transport': 'Transport et Logistique',
                            'technologie': 'Technologie et IT',
                            'tourisme': 'Tourisme et Hôtellerie',
                            'public': 'Secteur Public',
                            'autre': 'Autre',
                        }
                        secteur_label = secteur_labels.get(project.secteurSociete, project.secteurSociete)

                        projects_html += f"""
                        <div class="project-card">
                            <div class="project-header">
                                <h4><i class="{type_icon}"></i> {project.titre}</h4>
                                <div class="d-flex align-items-center gap-2">
                                    <span class="badge" style="background-color: #6c757d;">
                                        {dict(project._fields['state'].selection).get(project.state, project.state)}
                                    </span>
                                    <span class="priority-badge" style="background-color: {priority_color};">
                                        {project.priorite.title()}
                                    </span>
                                </div>
                            </div>
                            <div class="project-info">
                                <p><strong>ID:</strong> {project.idProjet}</p>
                                <p><strong>Secteur:</strong> {secteur_label}</p>
                                <p><strong>Type:</strong> {project.typeProjet}</p>
                                <p><strong>Budget:</strong> {project.budget_total:.2f} DT</p>
                                <p><strong>Besoins:</strong> {besoins_count} besoin(s)</p>
                                {f'<p><strong>Budget besoins:</strong> {budget_besoins} DT</p>' if budget_besoins > 0 else ''}
                                <p><strong>Créé le:</strong> {project.dateCreation.strftime('%d/%m/%Y') if project.dateCreation else 'N/A'}</p>
                                {f'<p><strong>Début:</strong> {project.dateDebut.strftime("%d/%m/%Y")}</p>' if project.dateDebut else ''}
                                {f'<p><strong>Fin:</strong> {project.dateFin.strftime("%d/%m/%Y")}</p>' if project.dateFin else ''}
                            </div>
                            {f'<div class="project-description"><strong>Description:</strong> {project.description}</div>' if project.description else ''}
                            {'<div class="project-besoins"><strong>Besoins détaillés:</strong><ul>' + ''.join([f'<li>{besoin.description} - {besoin.budget or 0} DT</li>' for besoin in besoins]) + '</ul></div>' if besoins else '<div class="project-besoins"><em>Aucun besoin défini pour ce projet.</em></div>'}
                        </div>
                        """
                else:
                    projects_html = """
                    <div class="no-projects">
                        <i class="fas fa-folder-open fa-3x text-muted mb-3"></i>
                        <h4>Aucun projet trouvé</h4>
                        <p>Vous n'avez pas encore créé de projet.</p>
                        <a href="/auth/client/create-project" class="btn btn-primary">
                            <i class="fas fa-plus"></i> Créer mon premier projet
                        </a>
                    </div>
                    """

                _logger.info("Génération du HTML final")
                return f"""
                <!DOCTYPE html>
                <html>
                <head>
                    <title>Mes Projets - {client_nom}</title>
                    <meta charset="utf-8">
                    <meta name="viewport" content="width=device-width, initial-scale=1">
                    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
                    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
                    <style>
                        body {{
                            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                            min-height: 100vh;
                            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                        }}
                        .container {{
                            max-width: 1200px;
                            margin: 30px auto;
                            background: white;
                            padding: 40px;
                            border-radius: 15px;
                            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
                        }}
                        .header {{
                            text-align: center;
                            margin-bottom: 40px;
                            border-bottom: 2px solid #e9ecef;
                            padding-bottom: 20px;
                        }}
                        .client-info {{
                            background: #ffffff;
                            padding: 30px;
                            border-radius: 12px;
                            margin: 0 auto 30px;
                            max-width: 600px;
                            text-align: center;
                            box-shadow: 0 5px 20px rgba(0,0,0,0.08);
                            border: 1px solid rgba(0,0,0,0.05);
                            position: relative;
                            overflow: hidden;
                            border-top: 4px solid #6a11cb;
                        }}
                        .client-badge {{
                            position: absolute;
                            top: 15px;
                            right: 15px;
                            background: #f0f4ff;
                            color: #6a11cb;
                            padding: 5px 12px;
                            border-radius: 20px;
                            font-size: 0.8rem;
                            font-weight: 600;
                            display: flex;
                            align-items: center;
                            gap: 5px;
                        }}
                        .client-badge i {{
                            font-size: 0.9rem;
                        }}
                        .client-icon {{
                            width: 90px;
                            height: 90px;
                            background: linear-gradient(135deg, #6a11cb 0%, #2575fc 100%);
                            border-radius: 50%;
                            display: flex;
                            align-items: center;
                            justify-content: center;
                            margin: 10px auto 20px;
                            color: white;
                            font-size: 2.2rem;
                            box-shadow: 0 5px 15px rgba(106, 17, 203, 0.3);
                            border: 4px solid rgba(255,255,255,0.9);
                        }}
                        .client-name {{
                            font-size: 1.6rem;
                            font-weight: 600;
                            color: #2c3e50;
                            margin: 15px 0 5px;
                            position: relative;
                            display: inline-block;
                            letter-spacing: -0.5px;
                        }}
                        .client-email {{
                            color: #5a5d72;
                            font-size: 1.1rem;
                            margin-top: 15px;
                            display: flex;
                            align-items: center;
                            justify-content: center;
                            gap: 10px;
                            background: #f8f9ff;
                            padding: 10px 20px;
                            border-radius: 8px;
                            display: inline-flex;
                            max-width: 100%;
                            word-break: break-word;
                        }}
                        .project-card {{
                            background: #f8f9fa;
                            border: 1px solid #dee2e6;
                            border-radius: 10px;
                            padding: 20px;
                            margin-bottom: 20px;
                            transition: all 0.3s ease;
                        }}
                        .project-card:hover {{
                            transform: translateY(-2px);
                            box-shadow: 0 4px 15px rgba(0,0,0,0.1);
                        }}
                        .project-header {{
                            display: flex;
                            justify-content: space-between;
                            align-items: center;
                            margin-bottom: 15px;
                        }}
                        .priority-badge {{
                            color: white;
                            padding: 4px 12px;
                            border-radius: 20px;
                            font-size: 0.8em;
                            font-weight: bold;
                        }}
                        .project-info {{
                            display: grid;
                            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                            gap: 10px;
                            margin-bottom: 15px;
                        }}
                        .project-description {{
                            background: white;
                            padding: 15px;
                            border-radius: 5px;
                            border-left: 3px solid #007bff;
                            margin-bottom: 10px;
                        }}
                        .project-besoins {{
                            background: #f8f9fa;
                            padding: 15px;
                            border-radius: 5px;
                            border-left: 3px solid #28a745;
                        }}
                        .project-besoins ul {{
                            margin: 10px 0 0 0;
                            padding-left: 20px;
                        }}
                        .project-besoins li {{
                            margin-bottom: 5px;
                            color: #555;
                        }}
                        .no-projects {{
                            text-align: center;
                            padding: 60px 20px;
                        }}
                        .btn {{
                            padding: 12px 24px;
                            border-radius: 8px;
                            font-weight: 500;
                            text-decoration: none;
                            display: inline-block;
                            margin: 5px;
                        }}
                        .btn-primary {{ background: #007bff; color: white; border: none; }}
                        .btn-success {{ background: #28a745; color: white; border: none; }}
                        .btn-secondary {{ background: #6c757d; color: white; border: none; }}
                        .stats {{
                            display: grid;
                            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
                            gap: 20px;
                            margin-bottom: 30px;
                        }}
                        .stat-card {{
                            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                            color: white;
                            padding: 20px;
                            border-radius: 10px;
                            text-align: center;
                        }}
                        .stat-number {{
                            font-size: 2em;
                            font-weight: bold;
                            display: block;
                        }}
                    </style>
                </head>
                <body>
                    <div class="container">
                        <div class="header">
                            <h1><i class="fas fa-folder-open me-2"></i>Mes Projets</h1>
                            <p>Gérez vos projets et suivez leur avancement</p>
                        </div>
                        
                        <div class="client-info">
                            <div class="client-badge">
                                <i class="fas fa-circle-check"></i>
                                <span>Client connecté</span>
                            </div>
                            <div class="client-icon">
                                <i class="fas fa-user-tie"></i>
                            </div>
                            <div class="client-name">{client.prenom} {client.nom}</div>
                            <div class="client-email">
                                <i class="fas fa-envelope"></i>
                                <span>{client.email}</span>
                            </div>
                        </div>

                        <div class="stats">
                            <div class="stat-card">
                                <span class="stat-number">{len(projects)}</span>
                                <span>Projet(s)</span>
                            </div>
                            <div class="stat-card">
<span class="stat-number">{sum(project.budget_total or 0 for project in projects):.0f}</span>
                                <span>Budget Total (DT)</span>
                            </div>
                            <div class="stat-card">
                                <span class="stat-number">{sum(len(request.env['auth.projet.besoin'].sudo().search([('projet_id', '=', project.id)])) for project in projects)}</span>
                                <span>Besoin(s) Total</span>
                            </div>
                        </div>

                        <div class="projects-section">
                            {projects_html}
                        </div>

                        <div class="text-center mt-4">
                            <a href="/auth/client/create-project" class="btn btn-success">
                                <i class="fas fa-plus"></i> Créer un nouveau projet
                            </a>
                            <a href="/auth/client/dashboard" class="btn btn-secondary">
                                <i class="fas fa-home"></i> Retour à l'accueil
                            </a>
                            <a href="/auth/client/logout" class="btn btn-secondary">
                                <i class="fas fa-sign-out-alt"></i> Se déconnecter
                            </a>
                        </div>
                    </div>
                </body>
                </html>
                """

            except Exception as model_error:
                _logger.error('Erreur lors de l\'accès au modèle projet: %s', str(model_error))
                return f"""
                <html>
                <head>
                    <title>Erreur - Mes Projets</title>
                    <meta charset="utf-8">
                    <meta name="viewport" content="width=device-width, initial-scale=1">
                    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
                    <style>
                        body {{ background: linear-gradient(135deg, #dc3545 0%, #c82333 100%); min-height: 100vh; }}
                        .container {{ max-width: 600px; margin: 100px auto; background: white; padding: 40px; border-radius: 15px; box-shadow: 0 10px 30px rgba(0,0,0,0.2); text-align: center; }}
                        .btn {{ padding: 12px 24px; border-radius: 8px; font-weight: 500; text-decoration: none; display: inline-block; margin: 10px; }}
                        .btn-primary {{ background: #007bff; color: white; }}
                        .btn-success {{ background: #28a745; color: white; }}
                        h2 {{ color: #dc3545; margin-bottom: 20px; }}
                    </style>
                </head>
                <body>
                    <div class="container">
                        <h2><i class="fas fa-exclamation-triangle"></i> Erreur Technique</h2>
                        <p>Une erreur est survenue lors du chargement de vos projets.</p>
                        <p><strong>Erreur:</strong> {str(model_error)}</p>
                        <p>Veuillez réessayer ou contacter le support technique.</p>
                        <a href="/auth/client/projects" class="btn btn-primary">
                            <i class="fas fa-redo"></i> Réessayer
                        </a>
                        <a href="/auth/client/create-project" class="btn btn-success">
                            <i class="fas fa-plus"></i> Créer un projet
                        </a>
                        <a href="/auth/client/login" class="btn btn-primary">
                            <i class="fas fa-home"></i> Retour à l'accueil
                        </a>
                    </div>
                </body>
                </html>
                """
        except Exception as e:
            _logger.error('Erreur lors de l\'affichage des projets: %s', str(e))
            return f"""
            <html>
            <head><title>Erreur - Mes Projets</title></head>
            <body style="font-family: Arial, sans-serif; margin: 20px;">
                <h1>❌ Erreur</h1>
                <p>Erreur lors du chargement des projets: {str(e)}</p>
                <p><a href="/auth/client/login">Retour à la connexion</a></p>
            </body>
            </html>
            """

    @http.route('/auth/client/create-project', type='http', auth="public", website=True, csrf=False)
    def create_project(self, **post):
        """Formulaire de création de projet"""
        # Initialiser la variable post si elle n'existe pas
        post = post or {}
        
        # Vérifier si le client est connecté
        client_id = request.session.get('client_id')
        client = request.env['auth.client'].sudo().browse(client_id) if client_id else None

        # Si le client n'est pas connecté, rediriger vers la page de connexion
        if not client_id or not client.exists():
            return request.render('authentification.client_login_standalone', {
                'error': 'Veuillez vous connecter pour accéder à cette page',
                'redirect': '/auth/client/create-project'
            })

        # Si c'est une soumission de formulaire (POST)
        if request.httprequest.method == 'POST':
            try:
                # Récupérer les données du formulaire
                post = request.params
                _logger.info(f'Données du formulaire reçues: {post}')
                
                # Validation des champs obligatoires
                required_fields = [
                    ('titre', 'Le titre du projet est obligatoire'),
                    ('secteurSociete', 'Le secteur d\'activité est obligatoire'),
                    ('typeProjet', 'Le type de projet est obligatoire'),
                    ('priorite', 'La priorité est obligatoire'),
                    ('budget', 'Le budget est obligatoire')
                ]
                
                missing_fields = []
                for field, error_msg in required_fields:
                    if not post.get(field):
                        missing_fields.append((field, error_msg))
                
                if missing_fields:
                    error_msg = "<ul>" + "".join([f"<li>{msg}</li>" for field, msg in missing_fields]) + "</ul>"
                    raise ValueError(error_msg)
                
                # Validation du format des données
                try:
                    budget = float(post.get('budget', 0))
                    if budget <= 0:
                        raise ValueError("Le budget doit être un nombre positif")
                except (ValueError, TypeError) as e:
                    raise ValueError("Le budget doit être un nombre valide")
                
                # Validation des dates si fournies
                date_debut = post.get('dateDebut')
                date_fin = post.get('dateFin')
                
                if date_debut and date_fin:
                    try:
                        date_debut_dt = fields.Date.from_string(date_debut)
                        date_fin_dt = fields.Date.from_string(date_fin)
                        if date_fin_dt < date_debut_dt:
                            raise ValueError("La date de fin ne peut pas être antérieure à la date de début")
                    except Exception as e:
                        _logger.error(f'Erreur de validation des dates: {str(e)}')
                        raise ValueError("Format de date invalide. Utilisez le format AAAA-MM-JJ")
                
                # Préparer les valeurs du projet
                projet_vals = {
                    'titre': post.get('titre', '').strip(),
                    'description': post.get('description', '').strip(),
                    'secteurSociete': post.get('secteurSociete'),
                    'typeProjet': post.get('typeProjet'),
                    'priorite': post.get('priorite'),
                    'dateDebut': date_debut or False,
                    'dateFin': date_fin or False,
                    'budget_total': budget,
                    'client_id': client_id,
                    'state': 'en_attente'  # État initial
                }

                # Créer le projet
                projet = request.env['auth.projet'].sudo().create(projet_vals)
                _logger.info(f'✅ Projet créé avec succès: {projet.id} - {projet.titre}')

                # Traiter les besoins du projet
                besoins_crees = 0

                # Récupérer les listes de besoins depuis le formulaire
                descriptions = request.httprequest.form.getlist('need_description[]')
                periods = request.httprequest.form.getlist('need_period[]')
                budgets = request.httprequest.form.getlist('need_budget[]')

                _logger.info(f"[CREATION BESOINS] Descriptions reçues: {descriptions}")
                _logger.info(f"[CREATION BESOINS] Périodes reçues: {periods}")
                _logger.info(f"[CREATION BESOINS] Budgets reçus: {budgets}")

                # Traiter chaque besoin
                for i, description in enumerate(descriptions):
                    description = description.strip() if description else ''
                    if description:  # Ne créer que si la description n'est pas vide
                        try:
                            # Récupérer la période et le budget correspondants
                            period = periods[i] if i < len(periods) else ''
                            budget_str = budgets[i] if i < len(budgets) else '0'

                            # Validation du budget du besoin
                            try:
                                budget_besoin = float(budget_str or 0)
                                if budget_besoin < 0:
                                    raise ValueError(f"Le budget du besoin {i+1} doit être positif")
                            except (ValueError, TypeError):
                                budget_besoin = 0  # Valeur par défaut si conversion échoue

                            # Création du besoin
                            besoin_vals = {
                                'description': description,
                                'projet_id': projet.id,
                                'dateDebut': False,  # Pas de dates spécifiques pour les besoins dans ce formulaire
                                'dateFin': False,
                                'budget': budget_besoin
                            }
                            _logger.info(f'[CREATION BESOINS] Tentative de création du besoin: {besoin_vals}')
                            besoin = request.env['auth.projet.besoin'].sudo().create(besoin_vals)
                            besoins_crees += 1
                            _logger.info(f'[CREATION BESOINS] ✅ Besoin créé avec succès: ID={besoin.id}, Description={description}, Budget={budget_besoin}')

                        except Exception as e:
                            _logger.error(f'Erreur lors de la création du besoin {i+1}: {str(e)}')
                            # Ne pas faire échouer tout le processus pour un besoin
                            continue

                # Log du nombre de besoins créés
                _logger.info(f'Nombre de besoins créés: {besoins_crees}')

                # Optionnel : Vérifier qu'au moins un besoin a été créé
                # (Commenté pour ne pas bloquer la création de projet)
                # if besoins_crees == 0:
                #     raise ValueError("Au moins un besoin doit être renseigné")
                
                # Rediriger directement vers la liste des projets avec un message de succès
                request.session['success_message'] = f'Votre projet "{projet.titre}" a été créé avec succès.'
                return request.redirect('/auth/client/projects')

            except Exception as e:
                error_type = type(e).__name__
                error_details = str(e)
                _logger.error(f'Erreur lors de la création du projet: {error_type} - {error_details}', exc_info=True)
                error_msg = f"Une erreur est survenue lors de la création du projet: {error_details}"
                # On garde les valeurs du formulaire en cas d'erreur
                post['error'] = error_msg
                # Sauvegarder les données du formulaire dans la session
                form_data = post.copy()
                # Ne pas sauvegarder le CSRF token
                form_data.pop('csrf_token', None)
                request.session['form_data'] = form_data
                # Rediriger pour éviter la soumission multiple du formulaire
                return request.redirect('/auth/client/create-project')

        # Préparer les valeurs pour le formulaire (GET ou POST avec erreur)
        default_values = {
            'client_id': client_id,
            'client_nom': f"{client.nom} {client.prenom}".strip(),
            'secteurs': [
                ('industrie', 'Industrie et Manufacturing'),
                ('commerce', 'Commerce et Distribution'),
                ('services', 'Services et Consulting'),
                ('finance', 'Finance et Banque'),
                ('immobilier', 'Immobilier et Construction'),
                ('transport', 'Transport et Logistique'),
                ('technologie', 'Technologie et IT'),
                ('tourisme', 'Tourisme et Hôtellerie'),
                ('public', 'Secteur Public'),
                ('autre', 'Autre')
            ],
            'types_projet': [
                ('site_web', 'Site Web'),
                ('application_mobile', 'Application Mobile'),
                ('logiciel_metier', 'Logiciel Métier'),
                ('ecommerce', 'E-commerce'),
                ('formation', 'Formation'),
                ('conseil', 'Conseil'),
                ('maintenance', 'Maintenance'),
                ('autre', 'Autre')
            ],
            'priorites': [
                ('faible', 'Faible'),
                ('moyenne', 'Moyenne'),
                ('haute', 'Haute'),
                ('urgente', 'Urgente')
            ],
            'error': None,
            'form_data': {}
        }

        # Charger les données du formulaire en cas d'erreur
        saved_form_data = {}
        if 'form_data' in request.session:
            saved_form_data = request.session.get('form_data', {})
            # Nettoyer les données du formulaire
            for key in list(saved_form_data.keys()):
                if key.startswith('csrf_') or key == 'form_data':
                    saved_form_data.pop(key, None)
            
            # Mettre à jour les valeurs par défaut avec les données sauvegardées
            default_values.update(saved_form_data)
            
            # Si une erreur était stockée, l'ajouter au contexte
            if 'error' in saved_form_data:
                default_values['error'] = saved_form_data['error']
            
            # Nettoyer la session après utilisation
            request.session.pop('form_data', None)
        
        # Préparer les données pour le template
        default_values['form_data'] = saved_form_data or {}
        default_values['form_data_json'] = json.dumps(default_values['form_data'])
            
        # Afficher le formulaire (GET ou POST avec erreur)
        return request.render('authentification.project_form_standalone', default_values)
        
    @http.route(['/my/offres'], type='http', auth="user", website=True)
    def client_offres(self, **post):
        """Affiche les offres du client (validées et non validées)"""
        # Vérifier si l'utilisateur est un client
        if not request.env.user.partner_id.client_ids:
            return request.redirect('/my/account')
            
        # Récupérer le client lié à l'utilisateur
        client = request.env.user.partner_id.client_ids[0]
        
        # Récupérer les offres validées et non validées
        offres_validees = request.env['consultant.offre.validee'].sudo().search([
            ('client_id', '=', client.id),
            ('statut_validation', '=', 'validee')
        ], order='date_creation desc')
        
        offres_non_validees = request.env['consultant.offre.validee'].sudo().search([
            ('client_id', '=', client.id),
            ('statut_validation', 'in', ['en_attente', 'en_cours'])
        ], order='date_creation desc')
        
        # Préparer les valeurs pour le template
        values = {
            'client': client,
            'offres_validees': offres_validees,
            'offres_non_validees': offres_non_validees,
            'main_object': client,
            'page_name': 'client_offres',
        }
        
        # Rendre le template des offres client
        return request.render("authentification.client_offres", values)
