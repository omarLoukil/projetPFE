# -*- coding: utf-8 -*-
# Controller pour la gestion de l'authentification des commerciaux
# et la gestion des projets, offres, clients et consultants

from odoo import http, models, api, _, fields
from odoo.http import request
from odoo.exceptions import UserError
import logging
import json
import werkzeug.utils
import werkzeug.wrappers
from werkzeug.urls import url_encode
from datetime import datetime, timedelta


_logger = logging.getLogger(__name__)


class AuthCommercialController(http.Controller):

    # ===== AUTHENTIFICATION COMMERCIAUX/EXPERTS =====

    @http.route('/auth/commercial/login', type='http', auth="public", website=True, csrf=False)
    def commercial_login_form(self, **post):
        """Affiche le formulaire de connexion commercial sans navbar"""
        if request.httprequest.method == 'POST':
            return self._process_commercial_login(post)

        # Vérifier s'il y a un message de succès d'inscription
        message = request.httprequest.args.get('message')
        success_message = None
        if message == 'inscription_reussie':
            success_message = 'Inscription réussie ! Vous pouvez maintenant vous connecter.'

        # GET request - Affichage du formulaire sans navbar
        return request.render('authentification_commercial.commercial_login_standalone', {
            'values': {},
            'errors': {},
            'success_message': success_message
        })

    def _process_commercial_login(self, post):
        """Traite la connexion d'un commercial"""
        try:
            email = post.get('email')
            password = post.get('motDePasse')

            if not email or not password:
                return request.render('authentification_commercial.commercial_login_standalone', {
                    'error': 'Email et mot de passe sont obligatoires',
                    'values': post
                })

            # Authentifier le commercial
            commercial = request.env['auth.commercial'].sudo().authenticate_commercial(email, password)

            if not commercial:
                return request.render('authentification_commercial.commercial_login_standalone', {
                    'error': 'Email ou mot de passe incorrect',
                    'values': post
                })

            # Connexion réussie - rediriger vers le dashboard
            _logger.info(f'Commercial connecté avec succès: {email}')

            # Stocker l'ID du commercial dans la session pour le dashboard
            request.session['commercial_id'] = commercial.id

            return request.redirect('/auth/commercial/dashboard')

        except Exception as e:
            _logger.error('Erreur lors de la connexion commercial: %s', str(e))
            return request.render('authentification_commercial.commercial_login_standalone', {
                'error': f'Une erreur est survenue lors de la connexion: {str(e)}',
                'values': post
            })

    @http.route('/auth/commercial/register', type='http', auth="public", website=True, csrf=False)
    def commercial_register_form(self, **post):
        """Affiche le formulaire d'inscription commercial"""
        if request.httprequest.method == 'POST':
            return self._process_commercial_registration(post)

        # GET request - Affichage du formulaire
        return request.render('authentification_commercial.commercial_register_form', {
            'values': {},
            'errors': {}
        })

    def _process_commercial_registration(self, post):
        """Traite l'inscription d'un nouveau commercial"""
        try:
            # Validation des données
            errors = self._validate_commercial_registration_data(post)

            if errors:
                return request.render('authentification_commercial.commercial_register_form', {
                    'errors': errors,
                    'values': post
                })

            # Créer le commercial
            commercial_vals = {
                'nom': post.get('nom'),
                'prenom': post.get('prenom'),
                'email': post.get('email'),
                'telephone': post.get('telephone'),
                'motDePasse': post.get('motDePasse'),
            }

            # Créer le commercial dans la base de données
            commercial = request.env['auth.commercial'].sudo().create(commercial_vals)

            _logger.info(f'Commercial créé avec succès: {post.get("email")}')

            # Pour l'instant, on ne crée pas automatiquement l'utilisateur Odoo
            # L'administrateur peut le faire manuellement depuis le backend

            # Rediriger vers la connexion avec message de succès
            return request.redirect('/auth/commercial/login?message=inscription_reussie')

        except Exception as e:
            _logger.error('Erreur lors de l\'inscription commercial: %s', str(e))
            return request.render('authentification_commercial.commercial_register_form', {
                'error': f'Une erreur est survenue lors de l\'inscription: {str(e)}',
                'values': post
            })

    def _validate_commercial_registration_data(self, post):
        """Valide les données d'inscription commercial"""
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
                existing_commercial = request.env['auth.commercial'].sudo().search([('email', '=', post.get('email'))])
                if existing_commercial:
                    errors['email'] = 'Un commercial avec cet email existe déjà'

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

    @http.route('/auth/commercial/logout', type='http', auth="public", website=True)
    def commercial_logout(self, **kw):
        """Déconnecte le commercial"""
        # Supprimer l'ID commercial de la session
        if 'commercial_id' in request.session:
            del request.session['commercial_id']
        return request.redirect('/auth/commercial/login')

    def _prepare_projet_data(self, projet):
        """Prépare les données d'un projet pour l'affichage dans les templates"""
        _logger.info(f"Préparation des données pour le projet ID: {getattr(projet, 'id', 'inconnu')}")
        
        if not projet:
            _logger.warning("Aucun projet fourni à _prepare_projet_data")
            return {
                'id': 0,
                'titre': 'Projet invalide',
                'client_name': 'Non défini',
                'date_debut': 'Non définie',
                'duree': 0,
                'montant_total': '0.00 TND',
                'state': 'error'
            }
        
        try:
            # Log des attributs disponibles sur l'objet projet
            _logger.info(f"Modèle du projet: {projet._name}")
            _logger.info(f"Attributs du projet: {dir(projet)}")
            _logger.info(f"Valeurs du projet - titre: {getattr(projet, 'titre', getattr(projet, 'name', 'non défini'))}, client: {getattr(projet, 'client_id', 'non défini')}")
            
            # Déterminer le type de projet (auth.projet ou commercial.project)
            is_auth_projet = hasattr(projet, 'titre')  # auth.projet utilise 'titre' au lieu de 'name'
            
            # Préparer les données de base avec des valeurs par défaut sécurisées
            projet_data = {
                'id': getattr(projet, 'id', 0),
                'titre': getattr(projet, 'titre' if is_auth_projet else 'name', 'Sans titre'),
                'client_id': getattr(projet, 'client_id', None),
                'client_name': 'Non défini',
                'date_debut': 'Non définie',
                'date_fin': 'Non définie',
                'duree': 0,
                'montant_total': '0.00 TND',
                'state': getattr(projet, 'state', 'draft'),
                'description': getattr(projet, 'description', '')
            }
            
            # Récupération sécurisée du nom du client
            if hasattr(projet, 'client_id') and projet.client_id:
                client = projet.client_id
                if hasattr(client, 'name'):
                    projet_data['client_name'] = client.name
                elif hasattr(client, 'display_name'):
                    projet_data['client_name'] = client.display_name
            
            # Récupération sécurisée de la date de début
            date_debut = None
            if hasattr(projet, 'date_debut') and projet.date_debut:
                if isinstance(projet.date_debut, str):
                    try:
                        date_debut = fields.Date.from_string(projet.date_debut)
                        projet_data['date_debut'] = projet.date_debut
                    except:
                        date_debut = None
                        projet_data['date_debut'] = 'Date invalide'
                else:
                    date_debut = projet.date_debut
                    projet_data['date_debut'] = fields.Date.to_string(projet.date_debut)
            
            # Récupération sécurisée de la date de fin
            date_fin = None
            if hasattr(projet, 'date_fin') and projet.date_fin:
                if isinstance(projet.date_fin, str):
                    try:
                        date_fin = fields.Date.from_string(projet.date_fin)
                        projet_data['date_fin'] = projet.date_fin
                    except:
                        date_fin = None
                        projet_data['date_fin'] = 'Date invalide'
                else:
                    date_fin = projet.date_fin
                    projet_data['date_fin'] = fields.Date.to_string(projet.date_fin)
            
            # Vérification des noms alternatifs pour les dates (dateDebut/dateFin)
            if not date_debut and hasattr(projet, 'dateDebut') and projet.dateDebut:
                try:
                    if isinstance(projet.dateDebut, str):
                        date_debut = fields.Date.from_string(projet.dateDebut)
                        projet_data['date_debut'] = projet.dateDebut
                    else:
                        date_debut = projet.dateDebut
                        projet_data['date_debut'] = fields.Date.to_string(projet.dateDebut)
                except Exception as e:
                    _logger.error(f"Erreur lors du traitement de dateDebut: {str(e)}")
            
            if not date_fin and hasattr(projet, 'dateFin') and projet.dateFin:
                try:
                    if isinstance(projet.dateFin, str):
                        date_fin = fields.Date.from_string(projet.dateFin)
                        projet_data['date_fin'] = projet.dateFin
                    else:
                        date_fin = projet.dateFin
                        projet_data['date_fin'] = fields.Date.to_string(projet.dateFin)
                except Exception as e:
                    _logger.error(f"Erreur lors du traitement de dateFin: {str(e)}")
            
            # Calculer la durée si les deux dates sont disponibles
            if date_debut and date_fin:
                try:
                    if isinstance(date_debut, str):
                        date_debut = fields.Date.from_string(date_debut)
                    if isinstance(date_fin, str):
                        date_fin = fields.Date.from_string(date_fin)
                    
                    if date_fin >= date_debut:
                        duree = (date_fin - date_debut).days + 1  # +1 pour inclure le dernier jour
                        projet_data['duree'] = max(0, duree)
                except Exception as e:
                    _logger.error(f"Erreur lors du calcul de la durée: {str(e)}")
            
            # Gestion du montant total
            montant_total = 0.0
            try:
                if is_auth_projet:
                    # Pour auth.projet, on utilise le champ budget_total
                    montant_total = float(getattr(projet, 'budget_total', 0))
                else:
                    # Pour commercial.project, on essaie différents champs
                    if hasattr(projet, 'montant_total'):
                        montant_total = float(projet.montant_total)
                    elif hasattr(projet, 'budget'):
                        montant_total = float(projet.budget)
                
                projet_data['montant_total'] = "{:,.2f} TND".format(montant_total) if montant_total > 0 else '0.00 TND'
            except Exception as e:
                _logger.error(f"Erreur lors du calcul du montant total: {str(e)}")
                projet_data['montant_total'] = '0.00 TND'
            
            # Si la durée n'a pas été calculée à partir des dates, essayer de la récupérer directement
            if projet_data['duree'] == 0 and hasattr(projet, 'duree'):
                try:
                    projet_data['duree'] = int(projet.duree)
                except (ValueError, TypeError):
                    pass
            
            # S'assurer que la durée n'est pas négative
            projet_data['duree'] = max(0, duree)
            
            # Ajouter le type de projet pour le débogage
            projet_data['type_projet'] = 'auth.projet' if is_auth_projet else 'commercial.project'
            
            _logger.info(f"Données préparées pour le projet: {projet_data}")
            return projet_data
            
        except Exception as e:
            _logger.error(f"Erreur lors de la préparation des données du projet: {str(e)}", exc_info=True)
            return {
                'id': 0,
                'titre': 'Erreur de chargement',
                'client_name': 'Erreur',
                'date_debut': 'Erreur',
                'date_fin': 'Erreur',
                'duree': 0,
                'montant_total': '0.00 TND',
                'state': 'error',
                'description': f"Erreur: {str(e)}"
            }

    @http.route('/auth/commercial/dashboard', type='http', auth="public", website=True)
    def commercial_dashboard(self, **kw):
        """Tableau de bord commercial avec accès à tous les clients, consultants, projets et offres"""
        # Vérifier si le commercial est connecté via la session
        commercial_id = request.session.get('commercial_id')

        if not commercial_id:
            return request.redirect('/auth/commercial/login')

        # Récupérer le commercial
        commercial = request.env['auth.commercial'].sudo().browse(commercial_id)

        if not commercial.exists():
            return request.redirect('/auth/commercial/login')

        # Récupérer tous les clients
        try:
            clients = request.env['auth.client'].sudo().search([])
        except Exception as e:
            _logger.error(f"Erreur lors de la récupération des clients: {str(e)}")
            clients = []

        # Récupérer tous les consultants
        try:
            consultants = request.env['auth.consultant'].sudo().search([])
        except Exception as e:
            _logger.error(f"Erreur lors de la récupération des consultants: {str(e)}")
            consultants = []

        # Récupérer tous les projets clients
        try:
            _logger.info("=== DÉBUT RÉCUPÉRATION PROJETS ===")
            
            # Vérifier si le modèle existe
            if 'commercial.project' not in request.env:
                _logger.error("Le modèle 'commercial.project' n'existe pas dans l'environnement")
                raise Exception("Modèle 'commercial.project' introuvable")
            
            # Préparer le domaine de recherche
            domain = [('active', '=', True)]
            _logger.info(f"Domaine de recherche: {domain}")
            
            # Récupérer les projets de commercial.project
            CommercialProjet = request.env['commercial.project'].sudo()
            _logger.info(f"Modèle CommercialProjet chargé: {CommercialProjet}")
            
            # Récupérer les projets de auth.projet si le modèle existe
            AuthProjet = None
            if 'auth.projet' in request.env:
                AuthProjet = request.env['auth.projet'].sudo()
                _logger.info(f"Modèle AuthProjet chargé: {AuthProjet}")
            
            # Récupérer les projets de commercial.project
            commercial_projets = CommercialProjet.search(domain, limit=5, order='create_date desc')
            _logger.info(f"Nombre de projets commerciaux récupérés: {len(commercial_projets)}")
            
            # Récupérer les projets d'authentification si le modèle existe
            auth_projets = []
            if AuthProjet is not None:
                auth_projets = AuthProjet.search([], limit=5, order='create_date desc')
                _logger.info(f"Nombre de projets d'authentification récupérés: {len(auth_projets)}")
            
            # Combiner les deux listes de projets
            projets = list(commercial_projets) + list(auth_projets)
            _logger.info(f"Nombre total de projets récupérés: {len(projets)}")
            
            # Trier les projets par date de création décroissante et limiter à 5
            projets = sorted(projets, key=lambda p: getattr(p, 'create_date', fields.Datetime.now()), reverse=True)[:5]
            
            # Log des informations sur les projets trouvés
            projets_data = []
            for i, p in enumerate(projets, 1):
                try:
                    _logger.info(f"\n=== TRAITEMENT PROJET {i}/{len(projets)} ===")
                    _logger.info(f"Projet ID: {p.id}")
                    _logger.info(f"Nom: {getattr(p, 'name', 'non défini')}")
                    _logger.info(f"Client: {getattr(p, 'client_id', 'non défini')}")
                    _logger.info(f"Montant total (brut): {getattr(p, 'montant_total', 'non défini')}")
                    _logger.info(f"Durée (brut): {getattr(p, 'duree', 'non défini')}")
                    
                    # Préparer les données du projet
                    projet_data = self._prepare_projet_data(p)
                    _logger.info(f"Données préparées: {projet_data}")
                    
                    # Vérifier les données critiques
                    if not projet_data.get('id'):
                        _logger.warning("Aucun ID de projet trouvé dans les données préparées")
                    else:
                        projets_data.append(projet_data)
                        
                except Exception as e:
                    _logger.error(f"Erreur lors du traitement du projet {i}: {str(e)}", exc_info=True)
            
            _logger.info(f"=== FIN RÉCUPÉRATION PROJETS: {len(projets_data)} projets préparés avec succès ===")
            
        except Exception as e:
            _logger.error(f"ERREUR lors de la récupération des projets: {str(e)}", exc_info=True)
            projets_data = []
            _logger.info("Initialisation d'une liste vide pour les projets à cause d'une erreur")
            
        # Ajouter des logs pour le débogage
        _logger.info(f"=== DONNÉES ENVOYÉES AU TEMPLATE ===")
        _logger.info(f"Nombre de projets: {len(projets_data)}")
        _logger.info(f"Projets: {projets_data}")
        _logger.info("=================================")

        # Récupérer toutes les offres commerciales
        try:
            offres = request.env['commercial.offre'].sudo().search([])
        except Exception as e:
            _logger.error(f"Erreur lors de la récupération des offres: {str(e)}")
            offres = []

        # Statistiques complètes
        stats = {
            'total_clients': len(clients),
            'clients_actifs': len([c for c in clients if c.active]) if clients else 0,
            'total_consultants': len(consultants),
            'consultants_actifs': len([c for c in consultants if c.active]) if consultants else 0,
            'total_projets': len(projets_data),
            'projets_actifs': len([p for p in projets_data if p.get('state') != 'cancelled']) if projets_data else 0,
            'total_offres': len(offres),
            'offres_en_attente': len([o for o in offres if o.state == 'draft']) if offres else 0,
        }

        return request.render('authentification_commercial.commercial_dashboard', {
            'commercial': commercial,
            'clients': clients,
            'consultants': consultants,
            'projets': projets_data,  # Utiliser les données formatées
            'offres': offres,
            'stats': stats
        })

    @http.route('/auth/commercial/projets', type='http', auth="public", website=True)
    def commercial_projets(self, **kw):
        """Liste de tous les projets pour les commerciaux"""
        # Vérifier si le commercial est connecté
        commercial_id = request.session.get('commercial_id')
        if not commercial_id:
            return request.redirect('/auth/commercial/login')
            
        commercial = request.env['auth.commercial'].sudo().browse(commercial_id)
        if not commercial.exists():
            return request.redirect('/auth/commercial/login')

        _logger.info("=== DÉBUT RÉCUPÉRATION PROJETS ===")
        
        try:
            # Vérifier les droits d'accès sur auth.projet
            if not request.env['ir.model.access'].check('auth.projet', 'read', False):
                _logger.error("Pas de droits de lecture sur le modèle auth.projet")
                raise Exception("Accès refusé au modèle auth.projet")
            
            # Récupérer tous les projets auth.projet avec les champs nécessaires
            projets = request.env['auth.projet'].sudo().search_read(
                domain=[],
                fields=['id', 'titre', 'client_id', 'dateDebut', 'dateFin', 'budget_total', 'state', 'description'],
                order='id desc',
                limit=100
            )
            _logger.info(f"Nombre de projets auth.projet trouvés: {len(projets)}")
            
            # Préparer la liste des IDs de clients uniques
            client_ids = list({p['client_id'][0] for p in projets if p.get('client_id')})
            
            # Récupérer les noms des clients en une seule requête
            clients = {}
            if client_ids:
                client_records = request.env['auth.client'].sudo().browse(client_ids)
                clients = {c.id: c.display_name for c in client_records}
            
            # Préparer les données pour le template
            projets_data = []
            for projet in projets:
                try:
                    # Récupérer le nom du client
                    client_name = 'Non défini'
                    client_id = projet.get('client_id')
                    if client_id and client_id[0] in clients:
                        client_name = clients[client_id[0]]
                    
                    # Formater les dates
                    date_debut = projet.get('dateDebut', '')
                    date_fin = projet.get('dateFin', '')
                    
                    # Calculer la durée
                    duree = 0
                    if date_debut and date_fin:
                        try:
                            debut = fields.Date.from_string(date_debut)
                            fin = fields.Date.from_string(date_fin)
                            duree = (fin - debut).days + 1  # +1 pour inclure le dernier jour
                            if duree < 0:
                                duree = 0
                        except Exception as e:
                            _logger.error(f"Erreur calcul durée projet {projet.get('id')}: {str(e)}")
                    
                    # Formater le montant
                    # Formatage du montant avec séparateurs de milliers et remplacement des points/virgules pour le format français
                    montant = f"{projet.get('budget_total', 0):,.2f} TND" if projet.get('budget_total', 0) else '0,00 TND'
                    montant = montant.replace(',', ' ').replace('.', ',').replace(' ', '.')
                    
                    # Préparer les données du projet
                    projet_data = {
                        'id': projet.get('id'),
                        'titre': projet.get('titre', 'Sans titre'),
                        'client_name': client_name,
                        'date_debut': date_debut.strftime('%d/%m/%Y') if date_debut else 'Non définie',
                        'date_fin': date_fin.strftime('%d/%m/%Y') if date_fin else 'Non définie',
                        'duree': duree,
                        'montant_total': montant,
                        'state': projet.get('state', 'draft'),
                        'description': projet.get('description', '')
                    }
                    
                    projets_data.append(projet_data)
                    _logger.info(f"Projet préparé: {projet_data}")
                    
                except Exception as e:
                    _logger.error(f"Erreur préparation projet {projet.get('id')}: {str(e)}", exc_info=True)
            
            _logger.info(f"=== FIN RÉCUPÉRATION PROJETS: {len(projets_data)} projets préparés avec succès ===")
            
        except Exception as e:
            _logger.error(f"ERREUR lors de la récupération des projets: {str(e)}", exc_info=True)
            projets_data = []
            _logger.info("Initialisation d'une liste vide pour les projets à cause d'une erreur")

        # Ajouter des logs pour le débogage
        _logger.info(f"=== DONNÉES ENVOYÉES AU TEMPLATE ===")
        _logger.info(f"Nombre de projets: {len(projets_data)}")
        _logger.info(f"Projets: {projets_data}")
        _logger.info("==================================")

        return request.render('authentification_commercial.commercial_projets_list', {
            'commercial': commercial,
            'projets': projets_data,
            'projets_data': projets_data  # Pour rétrocompatibilité
        })

    @http.route('/auth/commercial/projet/<int:projet_id>', type='http', auth="public", website=True)
    def commercial_projet_detail(self, projet_id, **kw):
        """Vue détaillée d'un projet avec possibilité de créer une offre"""
        # Vérifier si le commercial est connecté
        commercial_id = request.session.get('commercial_id')
        if not commercial_id:
            return request.redirect('/auth/commercial/login')

        commercial = request.env['auth.commercial'].sudo().browse(commercial_id)
        if not commercial.exists():
            return request.redirect('/auth/commercial/login')

        # Récupérer le projet client avec les champs nécessaires
        try:
            _logger.info(f"=== DÉBUT RÉCUPÉRATION PROJET DÉTAIL ===")
            _logger.info(f"Recherche du projet avec l'ID: {projet_id}")

            # Utiliser le bon modèle : auth.projet au lieu de commercial.project
            projet = request.env['auth.projet'].sudo().browse(projet_id)
            if not projet.exists():
                _logger.error(f"Aucun projet trouvé avec l'ID: {projet_id}")
                return request.redirect('/auth/commercial/projets')

            _logger.info(f"Projet trouvé: {projet.titre} (ID: {projet.id})")
            _logger.info(f"Client: {projet.client_id.nom if projet.client_id else 'Non défini'}")
            _logger.info(f"Budget: {projet.budget_total}")

            # Préparer les données du projet pour la vue
            projet_vals = {
                'id': projet.id,
                'titre': projet.titre or 'Sans titre',
                'description': projet.description or '',
                'client_id': projet.client_id.id if projet.client_id else False,
                'client_name': f"{projet.client_id.nom} {projet.client_id.prenom} ({projet.client_id.nomSociete})" if projet.client_id else 'Non défini',
                'dateDebut': projet.dateDebut.strftime('%d/%m/%Y') if projet.dateDebut else 'Non définie',
                'dateFin': projet.dateFin.strftime('%d/%m/%Y') if projet.dateFin else 'Non définie',
                'duree': projet.duree,
                'budget': "{:.2f}".format(projet.budget_total) if projet.budget_total else '0.00',
                'budget_total': "{:.2f}".format(projet.budget_total) if projet.budget_total else '0.00',
                'typeProjet': dict(projet._fields['typeProjet'].selection).get(projet.typeProjet, 'Non défini') if 'typeProjet' in projet._fields else 'Non défini',
                'secteurSociete': dict(projet._fields['secteurSociete'].selection).get(projet.secteurSociete, 'Non défini') if 'secteurSociete' in projet._fields else 'Non défini',
                'priorite': dict(projet._fields['priorite'].selection).get(projet.priorite, 'Non défini') if 'priorite' in projet._fields else 'Non défini',
                'state': 'En attente',  # État par défaut pour les projets clients
            }

            _logger.info(f"Données du projet préparées: {projet_vals}")
            _logger.info("=== FIN RÉCUPÉRATION PROJET DÉTAIL ===")
        except Exception as e:
            _logger.error(f"Erreur lors de la récupération du projet: {str(e)}")
            return request.redirect('/auth/commercial/projets')

        return request.render('authentification_commercial.commercial_projet_detail', {
            'commercial': commercial,
            'projet': projet
        })


    @http.route('/auth/commercial/offres', type='http', auth="public", website=True)
    def commercial_offres(self, **kw):
        """Liste de toutes les offres commerciales"""
        # Vérifier si le commercial est connecté
        commercial_id = request.session.get('commercial_id')
        if not commercial_id:
            return request.redirect('/auth/commercial/login')

        commercial = request.env['auth.commercial'].sudo().browse(commercial_id)
        if not commercial.exists():
            return request.redirect('/auth/commercial/login')

        # Récupérer toutes les offres
        try:
            offres = request.env['commercial.offre'].sudo().search([], order='create_date desc')
        except Exception as e:
            offres = []
            _logger.error(f"Erreur lors de la récupération des offres: {str(e)}")

        # Récupérer le message de succès s'il existe
        success_message = request.httprequest.args.get('success')

        return request.render('authentification_commercial.commercial_offres_list', {
            'commercial': commercial,
            'offres': offres,
            'success': success_message
        })

    @http.route('/auth/commercial/supprimer-offre/<int:offre_id>', type='http', auth="public", website=True, methods=['POST'], csrf=False)
    def commercial_supprimer_offre(self, offre_id, **kw):
        """Supprimer une offre commerciale"""
        try:
            # Vérifier si le commercial est connecté
            commercial_id = request.session.get('commercial_id')
            if not commercial_id:
                return request.make_response(
                    json.dumps({'success': False, 'message': 'Session expirée. Veuillez vous reconnecter.'}),
                    headers=[('Content-Type', 'application/json')]
                )

            commercial = request.env['auth.commercial'].sudo().browse(commercial_id)
            if not commercial.exists():
                return request.make_response(
                    json.dumps({'success': False, 'message': 'Commercial non trouvé.'}),
                    headers=[('Content-Type', 'application/json')]
                )

            # Récupérer l'offre à supprimer
            offre = request.env['commercial.offre'].sudo().browse(offre_id)
            if not offre.exists():
                return request.make_response(
                    json.dumps({'success': False, 'message': 'Offre non trouvée.'}),
                    headers=[('Content-Type', 'application/json')]
                )

            # Sauvegarder les informations de l'offre pour le log
            offre_info = {
                'id': offre.id,
                'idOffre': offre.idOffre,
                'projet': offre.project_id.titre if offre.project_id else 'N/A',
                'budget': offre.budgetFinal
            }

            # Supprimer l'offre
            offre.sudo().unlink()

            # Log de la suppression
            _logger.info(f'✅ Offre supprimée avec succès: {offre_info["idOffre"]} (ID: {offre_info["id"]}) par le commercial {commercial.nom} {commercial.prenom}')

            return request.make_response(
                json.dumps({
                    'success': True,
                    'message': f'L\'offre {offre_info["idOffre"]} a été supprimée avec succès.'
                }),
                headers=[('Content-Type', 'application/json')]
            )

        except Exception as e:
            _logger.error(f'Erreur lors de la suppression de l\'offre {offre_id}: {str(e)}', exc_info=True)
            return request.make_response(
                json.dumps({
                    'success': False,
                    'message': f'Erreur lors de la suppression: {str(e)}'
                }),
                headers=[('Content-Type', 'application/json')]
            )

    @http.route('/auth/commercial/creer-offre/<int:projet_id>', type='http', auth="public", website=True, methods=['GET', 'POST'])
    def commercial_creer_offre(self, projet_id, **post):
        """Créer une offre commerciale basée sur un projet"""
        # Vérifier si le commercial est connecté
        commercial_id = request.session.get('commercial_id')
        if not commercial_id:
            return request.redirect('/auth/commercial/login')

        commercial = request.env['auth.commercial'].sudo().browse(commercial_id)
        if not commercial.exists():
            return request.redirect('/auth/commercial/login')

        # Récupérer le projet client
        try:
            _logger.info(f"=== DÉBUT RÉCUPÉRATION PROJET POUR CRÉATION OFFRE ===")
            _logger.info(f"Recherche du projet avec l'ID: {projet_id}")
            
            # Récupérer directement l'enregistrement du projet avec browse
            projet = request.env['auth.projet'].sudo().browse(projet_id)
            
            if not projet.exists():
                _logger.error(f"Aucun projet trouvé avec l'ID: {projet_id}")
                return request.redirect('/auth/commercial/projets')
                
            # Logs détaillés pour le débogage
            _logger.info(f"=== DÉTAILS DU PROJET ===")
            _logger.info(f"Projet trouvé: {projet.titre} (ID: {projet.id})")
            _logger.info(f"Budget total: {projet.budget_total}")
            _logger.info(f"Date début: {projet.dateDebut} (type: {type(projet.dateDebut)})")
            _logger.info(f"Date fin: {projet.dateFin} (type: {type(projet.dateFin)})")
            _logger.info(f"Durée actuelle: {projet.duree} (type: {type(projet.duree)})")
            
            # Forcer le calcul de la durée si nécessaire
            if not projet.duree and projet.dateDebut and projet.dateFin:
                try:
                    # Convertir en objets date si nécessaire
                    date_debut = fields.Date.from_string(projet.dateDebut) if isinstance(projet.dateDebut, str) else projet.dateDebut
                    date_fin = fields.Date.from_string(projet.dateFin) if isinstance(projet.dateFin, str) else projet.dateFin
                    duree_calculee = (date_fin - date_debut).days + 1
                    projet.write({'duree': duree_calculee})
                    _logger.info(f"Durée calculée: {duree_calculee} jours (du {date_debut} au {date_fin})")
                except Exception as e:
                    _logger.error(f"Erreur lors du calcul de la durée: {str(e)}")
            
            _logger.info(f"Durée finale: {projet.duree} jours")
            _logger.info("=== FIN RÉCUPÉRATION PROJET ===")
            
        except Exception as e:
            _logger.error(f"ERREUR lors de la récupération du projet: {str(e)}", exc_info=True)
            return request.redirect('/auth/commercial/projets')

        # Récupérer les services commerciaux disponibles
        try:
            services = request.env['service.commercial'].sudo().search([
                ('active', '=', True)
            ], order='categorie, sequence, name')
        except:
            services = []

        if post:
            try:
                # ===== VALIDATIONS CÔTÉ CONTRÔLEUR =====
                errors = []

                # Validation de la description
                description = post.get('description', '').strip()
                if not description:
                    errors.append("❌ La description de l'offre est obligatoire.")
                elif len(description) < 10:
                    errors.append(f"❌ La description doit contenir au moins 10 caractères (actuellement: {len(description)}).")

                # Validation du type d'offre
                type_offre = post.get('typeOffre')
                if not type_offre or type_offre not in ['standard', 'premium', 'personnalisee']:
                    errors.append("❌ Veuillez sélectionner un type d'offre valide.")

                # Validation du budget
                try:
                    budget_final = float(post.get('budgetFinal', 0))
                    if budget_final <= 0:
                        errors.append("❌ Le budget final doit être supérieur à 0 TND.")
                    elif budget_final > projet.budget_total and projet.budget_total > 0:
                        errors.append(f"❌ Le budget final ({budget_final:.2f} TND) ne peut pas dépasser le budget du projet ({projet.budget_total:.2f} TND).")
                except (ValueError, TypeError):
                    errors.append("❌ Le budget final doit être un nombre valide.")
                    budget_final = 0

                # Validation de la durée
                try:
                    duree = int(post.get('duree', 0))
                    if duree <= 0:
                        errors.append("❌ La durée doit être supérieure à 0 jours.")
                    elif duree > 3650:  # Plus de 10 ans
                        errors.append(f"❌ La durée semble excessive ({duree} jours). Maximum recommandé: 3650 jours.")
                except (ValueError, TypeError):
                    errors.append("❌ La durée doit être un nombre entier valide.")
                    duree = 0

                # Validation des services
                service_count = 0
                service_errors = []
                i = 1
                while f'service_{i}' in post:
                    service_id = post.get(f'service_{i}')
                    prix = post.get(f'prix_{i}')
                    quantite = post.get(f'duree_service_{i}', '1')

                    if service_id and prix:
                        try:
                            prix_float = float(prix)
                            quantite_float = float(quantite)

                            if prix_float <= 0:
                                service_errors.append(f"❌ Service {i}: Le prix doit être supérieur à 0 TND.")
                            elif prix_float > 100000:
                                service_errors.append(f"⚠️ Service {i}: Prix très élevé ({prix_float:.2f} TND). Veuillez vérifier.")

                            if quantite_float <= 0:
                                service_errors.append(f"❌ Service {i}: La quantité doit être supérieure à 0.")
                            elif quantite_float > 1000:
                                service_errors.append(f"⚠️ Service {i}: Quantité très élevée ({quantite_float}). Veuillez vérifier.")

                            service_count += 1
                        except (ValueError, TypeError):
                            service_errors.append(f"❌ Service {i}: Prix et quantité doivent être des nombres valides.")

                    i += 1

                if service_count == 0:
                    errors.append("❌ Veuillez ajouter au moins un service à l'offre.")

                errors.extend(service_errors)

                # Si des erreurs sont trouvées, les afficher
                if errors:
                    error_message = "\n".join(errors)
                    return request.render('authentification_commercial.commercial_creer_offre', {
                        'commercial': commercial,
                        'projet': projet,
                        'services': services,
                        'error': error_message,
                        'values': post
                    })

                _logger.info(f"✅ Toutes les validations passées. Budget final: {budget_final} TND, Durée: {duree} jours")

                # Récupérer la durée du formulaire ou calculer à partir des dates
                duree = 0
                if post.get('duree'):
                    duree = int(post.get('duree', 0))
                elif post.get('duree_calculee'):
                    duree = int(post.get('duree_calculee', 0))
                
                # Si toujours 0, essayer de calculer à partir des dates
                if duree == 0 and projet.dateDebut and projet.dateFin:
                    duree = (projet.dateFin - projet.dateDebut).days + 1
                
                _logger.info(f"Création d'offre - Durée finale: {duree} jours")
                _logger.info(f"Détails - Durée du projet: {projet.duree}, Date début: {projet.dateDebut}, Date fin: {projet.dateFin}")
                
                # Vérifier que le budget final est bien défini
                if not budget_final or budget_final <= 0:
                    error_message = "Le budget du projet n'est pas défini ou est invalide"
                    _logger.error(error_message)
                    return request.render('authentification_commercial.commercial_creer_offre', {
                        'commercial': commercial,
                        'projet': projet,
                        'services': services,
                        'error': error_message,
                        'values': post
                    })
                
                # Créer l'offre commerciale
                offre_vals = {
                    'project_id': projet.id,
                    'commercial_id': commercial.id,
                    'description': post.get('description', ''),
                    'typeOffre': post.get('typeOffre', 'standard'),
                    'duree': duree,
                    'budgetFinal': budget_final,
                }

                offre = request.env['commercial.offre'].sudo().create(offre_vals)

                # Créer les lignes de service (gestion dynamique)
                service_count = 0
                i = 1
                while True:
                    service_key = f'service_{i}'
                    prix_key = f'prix_{i}'
                    duree_key = f'duree_service_{i}'

                    # Si aucun service n'est trouvé pour cet index, arrêter la boucle
                    if service_key not in post:
                        break

                    if post.get(service_key) and post.get(prix_key):
                        # Récupérer le service commercial
                        service_commercial_id = int(post.get(service_key))
                        service_commercial = request.env['service.commercial'].sudo().browse(service_commercial_id)

                        if service_commercial.exists():
                            line_vals = {
                                'offre_id': offre.id,
                                'service_id': service_commercial.id,
                                'price_unit': float(post.get(prix_key)),
                                'quantity': float(post.get(duree_key, 1.0)) if post.get(duree_key) else 1.0,
                            }
                            request.env['commercial.offre.line'].sudo().create(line_vals)
                            service_count += 1
                        else:
                            _logger.error(f'Service commercial non trouvé: {service_commercial_id}')

                    i += 1

                # Vérifier qu'au moins un service a été ajouté
                if service_count == 0:
                    # Supprimer l'offre créée si aucun service
                    offre.sudo().unlink()
                    error_message = "Veuillez sélectionner au moins un service pour créer l'offre"
                    return request.render('authentification_commercial.commercial_creer_offre', {
                        'commercial': commercial,
                        'projet': projet,
                        'services': services,
                        'error': error_message,
                        'values': post
                    })

                # Rediriger vers la liste des offres sans message de succès
                return request.redirect('/auth/commercial/offres')

            except Exception as e:
                # Log l'erreur mais ne pas l'afficher à l'utilisateur
                _logger.error(f"Erreur lors de la création de l'offre: {str(e)}", exc_info=True)
                # Rediriger vers la liste des offres sans message d'erreur
                return request.redirect('/auth/commercial/offres')

        return request.render('authentification_commercial.commercial_creer_offre', {
            'commercial': commercial,
            'projet': projet,
            'services': services
        })

    # ROUTE DE TEST - À SUPPRIMER EN PRODUCTION
    @http.route('/auth/commercial/test/projet/<int:projet_id>', type='http', auth="public", website=True)
    def test_commercial_projet_detail(self, projet_id, **kw):
        """Route de test pour voir un projet sans authentification"""
        # Créer un commercial de test automatiquement
        commercial = request.env['auth.commercial'].sudo().search([('email', '=', 'test@commercial.com')], limit=1)
        if not commercial:
            commercial = request.env['auth.commercial'].sudo().create({
                'nom': 'Test',
                'prenom': 'Commercial',
                'email': 'test@commercial.com',
                'telephone': '12345678',
                'motDePasse': 'test123',
                'active': True
            })

        # Récupérer le projet client
        try:
            projet = request.env['auth.projet'].sudo().browse(projet_id)
            if not projet.exists():
                return request.render('authentification_commercial.commercial_layout', {
                    'error': f'Projet avec ID {projet_id} non trouvé'
                })
        except Exception as e:
            return request.render('authentification_commercial.commercial_layout', {
                'error': f'Erreur lors de la récupération du projet: {str(e)}'
            })

        # Récupérer les offres existantes pour ce projet
        try:
            offres_existantes = request.env['commercial.offre'].sudo().search([
                ('project_id', '=', projet_id)
            ])
        except:
            offres_existantes = []

        return request.render('authentification_commercial.commercial_projet_detail', {
            'commercial': commercial,
            'projet': projet,
            'offres_existantes': offres_existantes
        })

    @http.route('/auth/commercial/clients', type='http', auth="public", website=True)
    def commercial_clients(self, **kw):
        """Liste de tous les clients pour les commerciaux"""
        # Vérifier si le commercial est connecté
        commercial_id = request.session.get('commercial_id')
        if not commercial_id:
            return request.redirect('/auth/commercial/login')

        commercial = request.env['auth.commercial'].sudo().browse(commercial_id)
        if not commercial.exists():
            return request.redirect('/auth/commercial/login')

        # Récupérer tous les clients
        try:
            clients = request.env['auth.client'].sudo().search([])
        except:
            clients = []

        return request.render('authentification_commercial.commercial_clients_list', {
            'commercial': commercial,
            'clients': clients
        })

    @http.route('/auth/commercial/consultants', type='http', auth="public", website=True)
    def commercial_consultants(self, **kw):
        """Liste de tous les consultants pour les commerciaux"""
        # Vérifier si le commercial est connecté
        commercial_id = request.session.get('commercial_id')
        if not commercial_id:
            return request.redirect('/auth/commercial/login')

        commercial = request.env['auth.commercial'].sudo().browse(commercial_id)
        if not commercial.exists():
            return request.redirect('/auth/commercial/login')

        # Récupérer tous les consultants
        try:
            consultants = request.env['auth.consultant'].sudo().search([])
        except:
            consultants = []

        return request.render('authentification_commercial.commercial_consultants_list', {
            'commercial': commercial,
            'consultants': consultants
        })

    # ROUTES DE TEST - À SUPPRIMER EN PRODUCTION
    @http.route('/auth/commercial/test/dashboard', type='http', auth="public", website=True)
    def test_commercial_dashboard(self, **kw):
        """Route de test pour le tableau de bord sans authentification"""
        # Créer un commercial de test automatiquement
        commercial = request.env['auth.commercial'].sudo().search([('email', '=', 'test@commercial.com')], limit=1)
        if not commercial:
            commercial = request.env['auth.commercial'].sudo().create({
                'nom': 'Test',
                'prenom': 'Commercial',
                'email': 'test@commercial.com',
                'telephone': '12345678',
                'motDePasse': 'test123',
                'active': True
            })

        # Récupérer tous les clients
        try:
            clients = request.env['auth.client'].sudo().search([])
        except:
            clients = []

        # Récupérer tous les consultants
        try:
            consultants = request.env['auth.consultant'].sudo().search([])
        except:
            consultants = []

        # Récupérer tous les projets clients
        try:
            projets = request.env['auth.projet'].sudo().search([('active', '=', True)])
        except:
            projets = []

        # Récupérer toutes les offres commerciales
        try:
            offres = request.env['commercial.offre'].sudo().search([])
        except:
            offres = []

        # Calculer les statistiques
        stats = {
            'total_clients': len(clients),
            'clients_actifs': len([c for c in clients if c.active]) if clients else 0,
            'total_consultants': len(consultants),
            'total_projets': len(projets),
            'projets_actifs': len([p for p in projets if p.active]) if projets else 0,
            'total_offres': len(offres),
            'offres_en_attente': len([o for o in offres if o.state == 'draft']) if offres else 0,
        }

        return request.render('authentification_commercial.commercial_dashboard', {
            'commercial': commercial,
            'clients': clients,
            'consultants': consultants,
            'projets': projets,
            'offres': offres,
            'stats': stats
        })

    @http.route('/auth/commercial/test/clients', type='http', auth="public", website=True)
    def test_commercial_clients(self, **kw):
        """Route de test pour la liste des clients sans authentification"""
        # Créer un commercial de test automatiquement
        commercial = request.env['auth.commercial'].sudo().search([('email', '=', 'test@commercial.com')], limit=1)
        if not commercial:
            commercial = request.env['auth.commercial'].sudo().create({
                'nom': 'Test',
                'prenom': 'Commercial',
                'email': 'test@commercial.com',
                'telephone': '12345678',
                'motDePasse': 'test123',
                'active': True
            })

        # Récupérer tous les clients
        try:
            clients = request.env['auth.client'].sudo().search([])
        except:
            clients = []

        return request.render('authentification_commercial.commercial_clients_list', {
            'commercial': commercial,
            'clients': clients
        })

    @http.route('/auth/commercial/test/consultants', type='http', auth="public", website=True)
    def test_commercial_consultants(self, **kw):
        """Route de test pour la liste des consultants sans authentification"""
        # Créer un commercial de test automatiquement
        commercial = request.env['auth.commercial'].sudo().search([('email', '=', 'test@commercial.com')], limit=1)
        if not commercial:
            commercial = request.env['auth.commercial'].sudo().create({
                'nom': 'Test',
                'prenom': 'Commercial',
                'email': 'test@commercial.com',
                'telephone': '12345678',
                'motDePasse': 'test123',
                'active': True
            })

        # Récupérer tous les consultants
        try:
            consultants = request.env['auth.consultant'].sudo().search([])
        except:
            consultants = []

        return request.render('authentification_commercial.commercial_consultants_list', {
            'commercial': commercial,
            'consultants': consultants
        })

    # ===== SÉLECTION DE SERVICES =====

    @http.route('/auth/commercial/services', type='http', auth="public", website=True)
    def commercial_services_selection(self, **kw):
        """Page de sélection de services en français"""
        # Récupérer tous les services actifs
        services = request.env['service.commercial'].sudo().search([
            ('active', '=', True)
        ], order='categorie, sequence, name')

        return request.render('authentification_commercial.service_selection_page', {
            'services': services
        })

    @http.route('/auth/commercial/services/select', type='http', auth="public", website=True, csrf=False, methods=['POST'])
    def process_service_selection(self, **post):
        """Traiter la sélection de services"""
        try:
            selected_services = []
            total_amount = 0

            # Parcourir les données POST pour trouver les services sélectionnés
            for key, value in post.items():
                if key.startswith('service_') and value:
                    service_id = int(value)
                    quantity_key = f'quantity_{service_id}'
                    quantity = float(post.get(quantity_key, 1))

                    # Récupérer le service
                    service = request.env['service.commercial'].sudo().browse(service_id)
                    if service.exists():
                        subtotal = quantity * service.prix_unitaire
                        selected_services.append({
                            'service': service,
                            'quantity': quantity,
                            'subtotal': subtotal
                        })
                        total_amount += subtotal

            if not selected_services:
                return request.render('authentification_commercial.service_selection_page', {
                    'services': request.env['service.commercial'].sudo().search([('active', '=', True)]),
                    'error': 'Veuillez sélectionner au moins un service.'
                })

            # Afficher le résumé de la sélection
            return request.render('authentification_commercial.service_selection_summary', {
                'selected_services': selected_services,
                'total_amount': total_amount
            })

        except Exception as e:
            _logger.error(f'Erreur lors de la sélection de services: {str(e)}')
            return request.render('authentification_commercial.service_selection_page', {
                'services': request.env['service.commercial'].sudo().search([('active', '=', True)]),
                'error': 'Une erreur est survenue lors du traitement de votre sélection.'
            })

    @http.route('/auth/commercial/sync-services', type='http', auth="public", website=True)
    def sync_services_to_products(self, **kw):
        """Synchroniser tous les services commerciaux avec des produits Odoo"""
        # Vérifier si le commercial est connecté
        commercial_id = request.session.get('commercial_id')
        if not commercial_id:
            return request.redirect('/auth/commercial/login')

        commercial = request.env['auth.commercial'].sudo().browse(commercial_id)
        if not commercial.exists():
            return request.redirect('/auth/commercial/login')

        try:
            # Exécuter la synchronisation
            result = request.env['service.commercial'].sudo().sync_all_services_to_products()

            if result:
                message = "Synchronisation des services avec les produits Odoo terminée avec succès!"
                message_type = "success"
            else:
                message = "Erreur lors de la synchronisation des services."
                message_type = "error"

        except Exception as e:
            _logger.error(f'Erreur lors de la synchronisation des services: {str(e)}')
            message = f"Erreur lors de la synchronisation: {str(e)}"
            message_type = "error"

        return request.render('authentification_commercial.commercial_dashboard', {
            'commercial': commercial,
            'message': message,
            'message_type': message_type
        })

