# -*- coding: utf-8 -*-

from odoo import http, _
from odoo.http import request, Response
import logging
import json
from odoo.exceptions import AccessDenied, UserError, ValidationError
import re
from datetime import datetime, timedelta
from werkzeug import urls

_logger = logging.getLogger(__name__)

class AuthConsultantController(http.Controller):
    """
    Contrôleur principal pour l'authentification des consultants.
    Les fonctionnalités liées au tableau de bord ont été déplacées dans le contrôleur dashboard.py
    """
    
    @http.route('/web/dataset/call_kw', type='json', auth="user", methods=['POST'], csrf=False)
    def get_consultant_dashboard_data(self, **kw):
        """
        Redirige les appels vers l'ancienne route vers la nouvelle API
        Cette méthode est conservée pour la rétrocompatibilité
        """
        try:
            # Vérifier que l'utilisateur est bien un consultant
            if not request.env.user.has_group('authentification_consultant.group_consultant'):
                raise AccessDenied(_("Accès refusé. Vous devez être un consultant pour accéder à cette fonctionnalité."))
            
            # Utiliser le contrôleur de tableau de bord
            dashboard_controller = request.env['ir.http']._call_endpoint_routing(
                '/auth/consultant/dashboard/data',
                request.params,
                request.httprequest.method,
                request.httprequest
            )
            
            return dashboard_controller
            
        except Exception as e:
            _logger.error("Erreur lors de la redirection vers le tableau de bord: %s", str(e))
            return {
                'error': True,
                'message': _('Une erreur est survenue lors du chargement du tableau de bord: %s') % str(e)
            }

    # ===== AUTHENTIFICATION CONSULTANTS/EXPERTS =====

    # ===== ROUTES DU TABLEAU DE BORD =====
    
    @http.route(['/consultant/dashboard', '/consultant/dashboard/'], type='http', auth="user", website=True)
    def consultant_dashboard(self, **kw):
        """
        Affiche le tableau de bord du consultant
        """
        try:
            # Vérifier que l'utilisateur est bien un consultant
            if not request.env.user.has_group('authentification_consultant.group_consultant'):
                _logger.warning("Accès refusé au tableau de bord pour l'utilisateur: %s", request.env.user.login)
                return request.redirect('/auth/consultant/login')
                
            # Rediriger vers l'action client du tableau de bord
            return request.redirect('/web#action=authentification_consultant.action_consultant_dashboard_new')
            
        except Exception as e:
            _logger.error("Erreur lors de l'affichage du tableau de bord: %s", str(e), exc_info=True)
            return request.render('http_routing.500', {'error': str(e)})
    
    @http.route('/auth/consultant/login', type='http', auth="public", website=True, csrf=False)
    def consultant_login_form(self, **post):
        """Affiche le formulaire de connexion consultant sans navbar"""
        if request.httprequest.method == 'POST':
            return self._process_consultant_login(post)

        # Vérifier s'il y a un message de succès d'inscription
        message = request.httprequest.args.get('message')
        success_message = None
        if message == 'inscription_reussie':
            success_message = 'Inscription réussie ! Vous pouvez maintenant vous connecter.'

        # GET request - Affichage du formulaire sans navbar
        return request.render('authentification_consultant.consultant_login_standalone', {
            'values': {},
            'errors': {},
            'success_message': success_message
        })

    def _process_consultant_login(self, post):
        """Traite la connexion d'un consultant"""
        try:
            _logger.info("=== DÉBUT TRAITEMENT CONNEXION ===")
            _logger.info(f"Données POST reçues: {post}")
            
            email = post.get('email')
            password = post.get('motDePasse')
            
            _logger.info(f"Email extrait: {email}")
            _logger.info(f"Type du mot de passe: {type(password)}")
            _logger.info(f"Valeur du mot de passe: {'*' * len(str(password)) if password else 'None'}")

            if not email or not password:
                _logger.warning("Email ou mot de passe manquant")
                return request.render('authentification_consultant.consultant_login_standalone', {
                    'error': 'Email et mot de passe sont obligatoires',
                    'values': post
                })

            # S'assurer que le mot de passe est une chaîne et non vide
            if password is None:
                _logger.error("Le mot de passe est None")
                return request.render('authentification_consultant.consultant_login_standalone', {
                    'error': 'Mot de passe invalide',
                    'values': post
                })
                
            if not isinstance(password, str):
                _logger.warning(f"Conversion du mot de passe en chaîne (type avant: {type(password)})")
                password = str(password)
                _logger.info("Conversion du mot de passe en chaîne effectuée")
                
            # Authentifier le consultant
            _logger.info("Appel de authenticate_consultant...")
            try:
                consultant = request.env['auth.consultant'].sudo().authenticate_consultant(email, password)
                _logger.info(f"Résultat de authenticate_consultant: {consultant}")
            except Exception as e:
                _logger.error(f"Erreur lors de l'authentification du consultant: {str(e)}", exc_info=True)
                return request.render('authentification_consultant.consultant_login_standalone', {
                    'error': 'Erreur lors de l\'authentification. Veuillez réessayer.',
                    'values': post
                })
            _logger.info(f"Résultat authentification: {consultant}")

            if consultant and consultant.user_id:
                # Stocker l'ID du consultant dans la session
                request.session['consultant_id'] = consultant.id
                _logger.info(f"Consultant authentifié avec succès: {consultant.nom} {consultant.prenom}")
                
                # Mettre à jour la session avec l'utilisateur Odoo
                request.session.uid = consultant.user_id.id
                request.uid = consultant.user_id.id
                request.session.login = consultant.user_id.login
                
                # S'assurer que le SID est une chaîne pour _compute_session_token
                session_sid = str(request.session.sid)
                request.session.session_token = consultant.user_id._compute_session_token(session_sid)
                
                # Rafraîchir le contexte utilisateur
                request.env.user = consultant.user_id
                
                _logger.info(f"Session SID: {session_sid}")
                _logger.info(f"Session token généré avec succès")
                
                _logger.info(f"Utilisateur Odoo associé: {consultant.user_id.login} (ID: {consultant.user_id.id})")
                _logger.info(f"Groupes de l'utilisateur: {consultant.user_id.groups_id.mapped('name')}")
                
                # Rediriger vers le tableau de bord consultant personnalisé
                return request.redirect('/auth/consultant/dashboard')
            else:
                error = 'Identifiants invalides ou compte non configuré. Veuillez contacter l\'administrateur.'
                _logger.warning("Échec de l'authentification pour l'email: %s - Consultant: %s", email, consultant)

            return request.render('authentification_consultant.consultant_login_standalone', {
                'error': error,
                'values': post
            })

        except Exception as e:
            _logger.error('Erreur lors de la connexion consultant: %s', str(e))
            return request.render('authentification_consultant.consultant_login_standalone', {
                'error': f'Une erreur est survenue lors de la connexion: {str(e)}',
                'values': post
            })

    @http.route('/auth/consultant/register', type='http', auth="public", website=True, csrf=False)
    def consultant_register_form(self, **post):
        """Affiche le formulaire d'inscription consultant"""
        if request.httprequest.method == 'POST':
            return self._process_consultant_registration(post)

        # GET request - Affichage du formulaire
        return request.render('authentification_consultant.consultant_register_form_v2', {
            'values': {},
            'errors': {}
        })

    def _process_consultant_registration(self, post):
        """Traite l'inscription d'un nouveau consultant"""
        try:
            # Validation des données
            errors = self._validate_consultant_registration_data(post)

            if errors:
                return request.render('authentification_consultant.consultant_register_form_v2', {
                    'errors': errors,
                    'values': post
                })

            # Créer le consultant avec les champs requis
            consultant_vals = {
                'nom': post.get('nom'),
                'prenom': post.get('prenom'),
                'email': post.get('email'),
                'telephone': post.get('telephone'),
                'tauxHoraire': float(post.get('tauxHoraire') or 0),
                'specialite': post.get('specialite'),
                'motDePasse': post.get('motDePasse'),
            }

            # Créer le consultant dans la base de données
            consultant = request.env['auth.consultant'].sudo().create(consultant_vals)

            _logger.info(f'Consultant créé avec succès: {post.get("email")}')


            # Rediriger vers la connexion avec message de succès
            return request.redirect('/auth/consultant/login?message=inscription_reussie')

        except Exception as e:
            _logger.error('Erreur lors de l\'inscription consultant: %s', str(e))
            return request.render('authentification_consultant.consultant_register_form_v2', {
                'error': f'Une erreur est survenue lors de l\'inscription: {str(e)}',
                'values': post
            })

    def _validate_consultant_registration_data(self, post):
        """Valide les données d'inscription consultant"""
        errors = {}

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
                # Vérifier l'unicité
                existing_consultant = request.env['auth.consultant'].sudo().search([('email', '=', post.get('email'))])
                if existing_consultant:
                    errors['email'] = 'Un consultant avec cet email existe déjà'

        # Validation du téléphone (8 chiffres exactement)
        if not post.get('telephone'):
            errors['telephone'] = 'Le téléphone est obligatoire'
        else:
            # Nettoyer le numéro (enlever espaces, tirets, etc.)
            clean_phone = re.sub(r'[^\d]', '', post.get('telephone'))
            if len(clean_phone) != 8 or not clean_phone.isdigit():
                errors['telephone'] = 'Le numéro de téléphone doit contenir exactement 8 chiffres'

        # Validation du taux horaire
        if not post.get('tauxHoraire') or post.get('tauxHoraire').strip() == '':
            errors['tauxHoraire'] = 'Le taux horaire est obligatoire'
        else:
            try:
                taux = float(post.get('tauxHoraire'))
                if taux <= 0:
                    errors['tauxHoraire'] = 'Le taux horaire doit être supérieur à 0'
                elif taux > 1000:
                    errors['tauxHoraire'] = 'Le taux horaire semble trop élevé (maximum 1000 DT/h)'
            except (ValueError, TypeError):
                errors['tauxHoraire'] = 'Le taux horaire doit être un nombre valide'

        # Validation de la spécialité
        if not post.get('specialite'):
            errors['specialite'] = 'La spécialité est obligatoire'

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

    @http.route('/auth/consultant/dashboard', type='http', auth="user", website=True)
    def consultant_dashboard(self, **kw):
        """
        Affiche le tableau de bord consultant avec les offres commerciales
        """
        try:
            # Vérifier que l'utilisateur est bien un consultant
            if not request.env.user.has_group('authentification_consultant.group_consultant'):
                _logger.warning("Tentative d'accès non autorisé au tableau de bord consultant par l'utilisateur %s", request.env.user.login)
                return request.redirect('/auth/consultant/login')

            # Récupérer le consultant associé à l'utilisateur
            consultant = request.env['auth.consultant'].sudo().search([
                ('user_id', '=', request.env.user.id)
            ], limit=1)

            if not consultant:
                _logger.error("Aucun consultant trouvé pour l'utilisateur %s", request.env.user.login)
                return request.redirect('/auth/consultant/login')

            # Récupérer toutes les offres commerciales en attente de validation
            offres_commerciales = request.env['commercial.offre'].sudo().search([
                ('state', 'in', ['draft', 'sent'])  # Offres en attente de validation
            ], order='dateCreation desc')

            _logger.info(f"Consultant {consultant.nom} - {len(offres_commerciales)} offres trouvées")

            # Préparer les valeurs pour le template
            values = {
                'consultant': {
                    'id': consultant.id,
                    'name': f"{consultant.prenom} {consultant.nom}",
                    'prenom': getattr(consultant, 'prenom', ''),
                    'nom': getattr(consultant, 'nom', ''),
                    'email': consultant.email or '',
                    'specialite': getattr(consultant, 'specialite', 'Non spécifiée'),
                    'tauxHoraire': getattr(consultant, 'tauxHoraire', 0),
                    'telephone': getattr(consultant, 'telephone', ''),
                },
                'offres_commerciales': offres_commerciales,
                'is_consultant': True,
                'debug': request.env.user.has_group('base.group_system'),
            }

            # Rendre le template du tableau de bord avec les données
            return request.render('authentification_consultant.consultant_dashboard_with_offers', values)

        except Exception as e:
            _logger.exception("Erreur lors de l'affichage du tableau de bord: %s", str(e))
            return request.render('auth_consultant.error_template', {
                'error': 'Une erreur est survenue lors du chargement du tableau de bord.',
                'error_details': str(e) if request.env.user.has_group('base.group_system') else ''
            })

    @http.route('/auth/consultant/offre/<int:offre_id>/details', type='http', auth="user", website=True)
    def offre_details(self, offre_id, **kw):
        """Affiche les détails d'une offre commerciale avec le projet associé"""
        try:
            # Vérifier que l'utilisateur est bien un consultant
            if not request.env.user.has_group('authentification_consultant.group_consultant'):
                return request.redirect('/auth/consultant/login')

            # Récupérer l'offre
            offre = request.env['commercial.offre'].sudo().browse(offre_id)
            if not offre.exists():
                return request.render('http_routing.404')

            # Préparer les valeurs pour le template
            values = {
                'offre': offre,
                'projet': offre.project_id,
                'client': offre.client_id,
                'commercial': offre.commercial_id,
                'lignes_service': offre.line_ids,
            }

            return request.render('authentification_consultant.offre_details_card', values)

        except Exception as e:
            _logger.exception("Erreur lors de l'affichage des détails de l'offre: %s", str(e))
            return request.render('http_routing.500', {'error': str(e)})

    @http.route('/auth/consultant/offre/<int:offre_id>/valider', type='http', auth="user", website=True, methods=['POST'], csrf=True)
    def valider_offre(self, offre_id, **kw):
        """Valide une offre commerciale"""
        try:
            # Vérifier que l'utilisateur est bien un consultant
            if not request.env.user.has_group('authentification_consultant.group_consultant'):
                _logger.warning(f"Tentative d'accès non autorisé à la validation d'offre par {request.env.user.login}")
                return request.redirect('/auth/consultant/login')

            # Récupérer le consultant
            consultant = request.env['auth.consultant'].sudo().search([
                ('user_id', '=', request.env.user.id)
            ], limit=1)

            if not consultant:
                _logger.error(f"Aucun consultant trouvé pour l'utilisateur {request.env.user.login}")
                return request.redirect('/auth/consultant/login')

            # Récupérer l'offre
            offre = request.env['commercial.offre'].sudo().browse(offre_id)
            if not offre.exists():
                _logger.error(f"Offre avec ID {offre_id} non trouvée")
                return request.redirect('/auth/consultant/dashboard?error=offre_not_found')

            # Vérifier que l'offre peut être validée
            if offre.state not in ['draft', 'sent']:
                _logger.warning(f"Tentative de validation d'une offre dans un état incorrect: {offre.state}")
                return request.redirect('/auth/consultant/dashboard?error=invalid_state')

            # Valider l'offre
            offre.write({
                'state': 'accepted',
                'consultant_id': consultant.id
            })

            _logger.info(f"Offre {offre.idOffre or offre.id} validée par le consultant {consultant.nom}")

            # Rediriger vers le tableau de bord avec message de succès
            return request.redirect('/auth/consultant/dashboard?message=offre_validee')

        except Exception as e:
            _logger.exception("Erreur lors de la validation de l'offre: %s", str(e))
            return request.redirect('/auth/consultant/dashboard?error=validation_failed')

    @http.route('/auth/consultant/offre/<int:offre_id>/refuser', type='http', auth="user", website=True, methods=['POST'], csrf=True)
    def refuser_offre(self, offre_id, **kw):
        """Refuse une offre commerciale"""
        try:
            # Vérifier que l'utilisateur est bien un consultant
            if not request.env.user.has_group('authentification_consultant.group_consultant'):
                _logger.warning(f"Tentative d'accès non autorisé au refus d'offre par {request.env.user.login}")
                return request.redirect('/auth/consultant/login')

            # Récupérer le consultant
            consultant = request.env['auth.consultant'].sudo().search([
                ('user_id', '=', request.env.user.id)
            ], limit=1)

            if not consultant:
                _logger.error(f"Aucun consultant trouvé pour l'utilisateur {request.env.user.login}")
                return request.redirect('/auth/consultant/login')

            # Récupérer l'offre
            offre = request.env['commercial.offre'].sudo().browse(offre_id)
            if not offre.exists():
                _logger.error(f"Offre avec ID {offre_id} non trouvée")
                return request.redirect('/auth/consultant/dashboard?error=offre_not_found')

            # Vérifier que l'offre peut être refusée
            if offre.state not in ['draft', 'sent']:
                _logger.warning(f"Tentative de refus d'une offre dans un état incorrect: {offre.state}")
                return request.redirect('/auth/consultant/dashboard?error=invalid_state')

            # Refuser l'offre
            offre.write({
                'state': 'rejected',
                'consultant_id': consultant.id
            })

            _logger.info(f"Offre {offre.idOffre or offre.id} refusée par le consultant {consultant.nom}")

            # Rediriger vers le tableau de bord avec message de succès
            return request.redirect('/auth/consultant/dashboard?message=offre_refusee')

        except Exception as e:
            _logger.exception("Erreur lors du refus de l'offre: %s", str(e))
            return request.redirect('/auth/consultant/dashboard?error=refus_failed')

    @http.route('/auth/consultant/logout', type='http', auth="public", website=True)
    def consultant_logout(self, **kw):
        """Déconnecte le consultant"""
        # Supprimer l'ID consultant de la session
        if 'consultant_id' in request.session:
            del request.session['consultant_id']
        return request.redirect('/auth/consultant/login')

    def format_date(self, date_str):
        """Formate une date pour l'affichage dans le template"""
        if not date_str:
            return 'N/A'
            
        try:
            if isinstance(date_str, str):
                date_obj = fields.Datetime.from_string(date_str)
            else:
                date_obj = date_str
                
            return date_obj.strftime('%d/%m/%Y %H:%M')
        except Exception as e:
            _logger.error("Erreur de formatage de date: %s", str(e))
            return str(date_str)
