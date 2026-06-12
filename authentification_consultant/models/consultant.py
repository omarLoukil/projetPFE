# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from odoo.http import request
import hashlib
import logging
import re

_logger = logging.getLogger(__name__)


class AuthConsultant(models.Model):
    _name = 'auth.consultant'
    _description = 'Consultant/Expert Authentication'
    _rec_name = 'nom'
    
    def _clean_dashboard_cache(self):
        """
        Nettoie le cache du tableau de bord consultant
        Cette méthode est appelée par la tâche planifiée
        """
        try:
            # Nettoyer le cache des assets
            self.env['ir.asset'].clear_caches()
            
            # Nettoyer le cache des vues
            self.env['ir.ui.view'].clear_caches()
            
            # Forcer la régénération du cache JS
            self.env['ir.attachment'].search([
                ('url', 'like', '/web/content/%/authentification_consultant%')
            ]).unlink()
            
            _logger.info("Cache du tableau de bord consultant nettoyé avec succès")
            return True
        except Exception as e:
            _logger.error(f"Erreur lors du nettoyage du cache: {str(e)}")
            return False
    
    def get_offres_en_cours(self):
        """Retourne les offres commerciales en cours pour ce consultant"""
        self.ensure_one()
        # Récupérer les offres commerciales en attente de validation
        offres = self.env['commercial.offre'].sudo().search([
            ('state', 'in', ['draft', 'sent'])
        ], order='dateCreation DESC')
        _logger.info(f"{len(offres)} offres commerciales trouvées")

        # Formater les données pour le template
        formatted_offres = []
        for offre in offres:
            formatted_offres.append({
                'id': offre.id,
                'name': offre.idOffre or 'Sans titre',
                'partner_id': {
                    'id': offre.client_id.id if offre.client_id else False,
                    'name': f"{offre.client_id.prenom} {offre.client_id.nom}" if offre.client_id else 'Client non spécifié',
                    'email': offre.client_id.email if offre.client_id else ''
                },
                'date_validation': offre.dateCreation or fields.Datetime.now(),
                'amount_total': offre.budgetFinal or 0.0,
                'state': offre.state or 'draft',
                'currency_id': {
                    'id': self.env.ref('base.TND').id,
                    'symbol': 'TND'
                }
            })

        _logger.info(f"Offres formatées: {formatted_offres}")
        return formatted_offres
    
    def get_statistics(self):
        """Retourne les statistiques du consultant"""
        self.ensure_one()

        # Récupérer les offres commerciales validées par ce consultant
        domain = [('consultant_id', '=', self.id)]

        # Compter les offres par statut
        total = self.env['commercial.offre'].sudo().search_count(domain)
        en_cours = self.env['commercial.offre'].sudo().search_count(domain + [
            ('state', '=', 'sent')
        ])
        en_attente = self.env['commercial.offre'].sudo().search_count(domain + [
            ('state', '=', 'draft')
        ])
        validees = self.env['commercial.offre'].sudo().search_count(domain + [
            ('state', '=', 'accepted')
        ])

        # Calculer les revenus du mois en cours
        date_now = fields.Datetime.now()
        domain_mois = domain + [
            ('dateCreation', '>=', date_now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)),
            ('dateCreation', '<=', date_now),
            ('state', '=', 'accepted')
        ]
        offres_mois = self.env['commercial.offre'].sudo().search(domain_mois)
        revenus_mois = sum(offre.budgetFinal for offre in offres_mois if offre.budgetFinal)

        stats = {
            'total_offres': total,
            'offres_en_cours': en_cours,
            'offres_en_attente': en_attente,
            'offres_validees': validees,
            'revenus_mois': revenus_mois,
            'note_moyenne': self.note_moyenne or 0.0,
            'heures_mois': 0.0  # À implémenter si nécessaire
        }
        _logger.info(f"Statistiques pour {self.name}: {stats}")
        return stats
    
    @api.model
    def authenticate_consultant(self, email, password):
        """
        Authentifie un consultant avec son email et mot de passe.
        Retourne le consultant si l'authentification réussit, False sinon.
        """
        _logger.info("=== DÉBUT AUTHENTIFICATION CONSULTANT ===")
        _logger.info(f"Email reçu: {email}")
        _logger.info(f"Type du mot de passe: {type(password)}")
        _logger.info(f"Valeur du mot de passe: {'*' * len(str(password)) if password else 'None'}")
        
        # S'assurer que le mot de passe est une chaîne non vide
        if password is None:
            _logger.error("Le mot de passe est None")
            return False
            
        if not isinstance(password, str):
            _logger.warning(f"Conversion du mot de passe en chaîne (type avant: {type(password)})")
            try:
                password = str(password)
                _logger.info("Conversion du mot de passe en chaîne effectuée")
            except Exception as e:
                _logger.error(f"Erreur lors de la conversion du mot de passe en chaîne: {str(e)}")
                return False

        if not email or not password:
            _logger.warning("Email ou mot de passe manquant")
            return False

        try:
            # Rechercher le consultant par email
            _logger.info(f"Recherche du consultant avec l'email: {email}")
            consultant = self.sudo().search([('email', '=', email.lower().strip())], limit=1)
            _logger.info(f"Résultat de la recherche: {consultant}")

            if not consultant:
                _logger.warning(f'Aucun consultant trouvé avec l\'email: {email}')
                return False

            _logger.info(f"Consultant trouvé: {consultant.nom} {consultant.prenom} (ID: {consultant.id})")
            _logger.info("Mot de passe stocké: [FILTRÉ]")

            # Vérification du mot de passe (support à la fois les mots de passe en clair et hachés)
            stored_password = consultant.motDePasse or ''
            
            # Si le mot de passe stocké n'est pas haché (moins de 64 caractères)
            if len(stored_password) < 64:
                if stored_password != password:
                    _logger.warning('Mot de passe incorrect (en clair)')
                    return False
                # Mettre à jour le mot de passe en le hachant
                consultant.write({
                    'motDePasse': self._hash_password(password),
                    'derniere_connexion': fields.Datetime.now()
                })
            else:
                # Vérifier le mot de passe haché
                hashed_password = self._hash_password(password)
                if stored_password != hashed_password:
                    _logger.warning('Mot de passe incorrect (haché)')
                    return False
                # Mettre à jour la dernière connexion
                consultant.write({'derniere_connexion': fields.Datetime.now()})

            _logger.info(f'Authentification réussie pour: {email}')
            
            # Vérifier l'existence de l'utilisateur
            _logger.info("Vérification de l'existence de l'utilisateur...")
            user = request.env['res.users'].sudo().search([('login', '=', email)], limit=1)
            
            # Préparer les valeurs de l'utilisateur
            user_vals = {
                'name': f"{consultant.prenom} {consultant.nom}",
                'login': consultant.email,
                'email': consultant.email,
                'groups_id': [(4, request.env.ref('authentification_consultant.group_consultant').id)],
                'active': True,
            }
            
            # Ne pas inclure le mot de passe s'il est vide ou None
            if password is not None:
                user_vals['password'] = str(password)  # S'assurer que le mot de passe est une chaîne
            
            _logger.info(f"Valeurs de l'utilisateur préparées: { {k: '***' if k == 'password' else v for k, v in user_vals.items()} }")
            
            if user:
                _logger.info(f"Mise à jour de l'utilisateur existant ID: {user.id}")
                user.write(user_vals)
                consultant.user_id = user.id
            else:
                _logger.info("Création d'un nouvel utilisateur")
                user = request.env['res.users'].sudo().create(user_vals)
                consultant.user_id = user.id
                
            _logger.info(f"Utilisateur traité avec succès - ID: {user.id}")
            
        except Exception as e:
            _logger.error(f"Erreur lors de la gestion de l'utilisateur: {str(e)}")
            return False

        try:
            _logger.info(f"Tentative d'authentification de la session pour l'utilisateur: {user.login}")
            request.session.authenticate(request.db, user.login, password)
            _logger.info("Authentification de session réussie")
            _logger.info("=== FIN AUTHENTIFICATION CONSULTANT - SUCCÈS ===")
            return consultant
        except Exception as e:
            _logger.error(f"Erreur lors de l'authentification de la session: {str(e)}")
            _logger.info("=== FIN AUTHENTIFICATION CONSULTANT - ÉCHEC ===")
            _logger.error(f"Erreur lors de l'authentification: {str(e)}", exc_info=True)
            return False

    # ===== ATTRIBUTS SELON SPÉCIFICATIONS MÉMOIRE =====

    @api.model
    def _hash_password(self, password):
        """
        Hash un mot de passe avec SHA-256
        :param password: Mot de passe en clair
        :return: Hash SHA-256 du mot de passe
        """
        if not password:
            return False
        
        # Utilisation de SHA-256 pour le hachage
        return hashlib.sha256(password.encode('utf-8')).hexdigest()

    def write(self, vals):
        """Surcharge de la méthode write pour hacher le mot de passe s'il est modifié"""
        if 'motDePasse' in vals and vals['motDePasse']:
            vals['motDePasse'] = self._hash_password(vals['motDePasse'])
        return super(AuthConsultant, self).write(vals)
    
    # Champs d'authentification
    motDePasse = fields.Char(
        string='Mot de passe',
        required=True,
        help='Mot de passe du consultant'
    )
    
    # Champs principaux requis
    email = fields.Char(
        string='Email',
        required=True,
        help='Email du consultant (requis selon spécifications)'
    )
    nom = fields.Char(
        string='Nom',
        required=True,
        help='Nom du consultant (requis selon spécifications)'
    )
    prenom = fields.Char(
        string='Prénom',
        required=True,
        help='Prénom du consultant (requis selon spécifications)'
    )
    specialite = fields.Selection([
        # Nouvelles spécialités
        ('analyse_projets', 'Analyse de Projets'),
        ('conseil_business', 'Conseil Business'),
        ('expertise_technique', 'Expertise Technique'),
        # Anciennes spécialités (pour compatibilité)
        ('conseil', 'Conseil'),
        ('formation', 'Formation'),
        ('maintenance', 'Maintenance'),
    ], string='Spécialité', required=True, help='Spécialité du consultant')
    tauxHoraire = fields.Float(
        string='Taux Horaire (DT/h)',
        required=True,
        help='Taux horaire du consultant en dinars tunisiens par heure'
    )
    telephone = fields.Char(
        string='Téléphone',
        required=True,
        help='Téléphone du consultant (requis selon spécifications)'
    )

    # OffresValidees : Liste des offres validées (référence aux offres commerciales)
    # Note: Utilise maintenant le modèle commercial.offre
    def get_offres_validees(self):
        """Retourne les offres commerciales validées par ce consultant"""
        return self.env['commercial.offre'].sudo().search([
            ('consultant_id', '=', self.id),
            ('state', '=', 'accepted')
        ])

    # ===== CHAMPS ADDITIONNELS POUR FONCTIONNALITÉS =====

    # Identification
    idConsultant = fields.Char(
        string='ID Consultant',
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: self._get_next_consultant_id()
    )

    # Authentification
    dateInscription = fields.Datetime(string='Date d\'inscription', default=fields.Datetime.now)
    derniere_connexion = fields.Datetime(string='Dernière connexion')
    active = fields.Boolean(string='Actif', default=True)

    # Relation avec utilisateur Odoo
    user_id = fields.Many2one('res.users', string='Utilisateur Odoo', ondelete='cascade')

    # Informations professionnelles étendues
    specialites_secondaires = fields.Text(string='Spécialités secondaires')
    experience_annees = fields.Integer(string='Années d\'expérience')
    certifications = fields.Text(string='Certifications')
    langues = fields.Char(string='Langues parlées')

    # Disponibilité et planning
    disponible = fields.Boolean(string='Disponible', default=True)
    heures_semaine = fields.Float(string='Heures par semaine', default=40.0)
    date_debut_disponibilite = fields.Date(string='Disponible à partir du')

    # Évaluation et performance
    note_moyenne = fields.Float(
        string='Note moyenne',
        compute='_compute_note_moyenne',
        store=True
    )
    nombre_offres_validees = fields.Integer(
        string='Nombre d\'offres validées',
        compute='_compute_statistiques',
        store=True
    )
    total_heures_travaillees = fields.Float(
        string='Total heures travaillées',
        compute='_compute_statistiques',
        store=True
    )
    revenus_total = fields.Float(
        string='Revenus total',
        compute='_compute_revenus_total',
        store=True
    )

    # Préférences
    types_projets_preferes = fields.Selection([
        ('web', 'Développement Web'),
        ('mobile', 'Applications Mobiles'),
        ('desktop', 'Applications Desktop'),
        ('consulting', 'Conseil'),
        ('formation', 'Formation'),
        ('maintenance', 'Maintenance'),
        ('tous', 'Tous types'),
    ], string='Types de projets préférés', default='tous')

    # Informations de contact étendues
    adresse = fields.Text(string='Adresse')
    ville = fields.Char(string='Ville')
    code_postal = fields.Char(string='Code postal')
    pays = fields.Char(string='Pays', default='Tunisie')
    site_web = fields.Char(string='Site web')
    linkedin = fields.Char(string='LinkedIn')

    @api.model
    def _get_next_consultant_id(self):
        """Génère le prochain ID consultant"""
        sequence = self.env['ir.sequence'].next_by_code('auth.consultant')
        return sequence or 'CON0001'

    @api.constrains('nom', 'prenom')
    def _check_nom_prenom(self):
        """Valide que nom et prénom ne sont pas vides et contiennent seulement des lettres"""
        for record in self:
            if not record.nom or not record.nom.strip():
                raise ValidationError(_('Le nom est obligatoire.'))
            if not record.prenom or not record.prenom.strip():
                raise ValidationError(_('Le prénom est obligatoire.'))
            # Vérifier que nom et prénom contiennent seulement des lettres et espaces
            if not re.match(r'^[a-zA-ZÀ-ÿ\s]+$', record.nom.strip()):
                raise ValidationError(_('Le nom ne doit contenir que des lettres.'))
            if not re.match(r'^[a-zA-ZÀ-ÿ\s]+$', record.prenom.strip()):
                raise ValidationError(_('Le prénom ne doit contenir que des lettres.'))

    @api.constrains('telephone')
    def _check_telephone(self):
        """Valide le format du téléphone (8 chiffres exactement)"""
        for record in self:
            if record.telephone:
                # Nettoyer le numéro (enlever espaces, tirets, etc.)
                clean_phone = re.sub(r'[^\d]', '', record.telephone)
                # Vérifier qu'il y a exactement 8 chiffres
                if len(clean_phone) != 8 or not clean_phone.isdigit():
                    raise ValidationError(_('Le numéro de téléphone doit contenir exactement 8 chiffres.'))

    @api.constrains('email')
    def _check_email_format_and_unique(self):
        """Vérifie le format et l'unicité de l'email"""
        for record in self:
            if record.email:
                # Vérifier le format de l'email
                email_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
                if not re.match(email_regex, record.email):
                    raise ValidationError(_('Le format de l\'email n\'est pas valide.'))

                # Vérifier l'unicité
                existing = self.search([('email', '=', record.email), ('id', '!=', record.id)])
                if existing:
                    raise ValidationError(f"Un consultant avec l'email {record.email} existe déjà.")

    @api.constrains('tauxHoraire')
    def _check_taux_horaire(self):
        """Vérifie que le taux horaire est positif et raisonnable"""
        for record in self:
            if record.tauxHoraire <= 0:
                raise ValidationError(_('Le taux horaire doit être supérieur à 0.'))
            if record.tauxHoraire > 1000:
                raise ValidationError(_('Le taux horaire semble trop élevé (maximum 1000 DT/h).'))

    @api.constrains('motDePasse')
    def _check_mot_de_passe(self):
        """Valide que le mot de passe a au moins 6 caractères"""
        for record in self:
            if record.motDePasse and len(record.motDePasse) < 6:
                raise ValidationError(_('Le mot de passe doit contenir au moins 6 caractères.'))

    def _compute_note_moyenne(self):
        """Calcule la note moyenne basée sur les offres validées"""
        for record in self:
            # Pour l'instant, note moyenne fixe - à implémenter selon besoins
            record.note_moyenne = 4.5

    def _compute_statistiques(self):
        """Calcule les statistiques du consultant"""
        for record in self:
            offres_validees = record.get_offres_validees()
            record.nombre_offres_validees = len(offres_validees)
            record.total_heures_travaillees = sum(offres_validees.mapped('duree'))

    def _compute_revenus_total(self):
        """Calcule les revenus totaux"""
        for record in self:
            offres_validees = record.get_offres_validees()
            record.revenus_total = sum(offres_validees.mapped('budgetFinal'))

    @api.model
    def create(self, vals):
        """Surcharge de la méthode create pour créer l'utilisateur Odoo associé"""
        # Créer le consultant
        consultant = super(AuthConsultant, self).create(vals)

        # Créer l'utilisateur Odoo associé
        try:
            user_vals = {
                'name': f"{consultant.prenom} {consultant.nom}",
                'login': consultant.email,
                'email': consultant.email,
                'password': vals.get('motDePasse', ''),
                'groups_id': [(4, self.env.ref('authentification_consultant.group_consultant').id)],
                'active': True,
            }
            user = self.env['res.users'].sudo().create(user_vals)
            consultant.user_id = user.id
            _logger.info(f'Utilisateur Odoo créé pour le consultant {consultant.email}: {user.id}')
        except Exception as e:
            _logger.error(f'Erreur lors de la création de l\'utilisateur Odoo: {str(e)}')

        return consultant



    @api.model
    def create_user_account(self, vals):
        """Crée un compte utilisateur Odoo pour le consultant"""
        try:
            # Créer le partner
            partner_vals = {
                'name': f"{vals.get('prenom', '')} {vals.get('nom', '')}".strip(),
                'email': vals.get('email'),
                'phone': vals.get('telephone'),
                'is_company': False,
                'customer_rank': 0,
                'supplier_rank': 1,  # Consultant = fournisseur
            }
            partner = self.env['res.partner'].sudo().create(partner_vals)

            # Créer l'utilisateur avec droits consultant
            user_vals = {
                'name': partner.name,
                'login': vals.get('email'),
                'email': vals.get('email'),
                'partner_id': partner.id,
                'password': vals.get('motDePasse'),
                'active': True,
                'groups_id': [
                    (6, 0, [
                        self.env.ref('base.group_user').id,    # Internal User
                        self.env.ref('project.group_project_user').id,  # Project User
                    ])
                ]
            }
            user = self.env['res.users'].sudo().create(user_vals)

            _logger.info(f'Compte utilisateur consultant créé pour: {vals.get("email")}')
            return user, partner
            
        except Exception as e:
            _logger.error(f'Erreur lors de la création du compte utilisateur: {str(e)}')
            raise ValidationError(_('Erreur lors de la création du compte utilisateur. Veuillez réessayer ou contacter l\'administrateur.'))

    def get_offres_en_cours(self):
        """Récupère les offres en cours pour le consultant"""
        self.ensure_one()
        return self.env['consultant.offre.validee'].search([
            ('consultant_id', '=', self.id),
            ('statut_validation', '=', 'en_cours')
        ])

    def get_statistics(self):
        """Calcule les statistiques pour le tableau de bord"""
        self.ensure_one()
        offres = self.OffresValidees
        return {
            'total_offres': len(offres),
            'offres_validees': len(offres.filtered(lambda o: o.statut_validation == 'validee')),
            'offres_en_cours': len(offres.filtered(lambda o: o.statut_validation == 'en_cours')),
            'revenus_mois': sum(offres.filtered(
                lambda o: o.date_validation and 
                o.date_validation.month == fields.Date.today().month and
                o.date_validation.year == fields.Date.today().year
            ).mapped('cout_validation') or [0]),
            'note_moyenne': self.note_moyenne,
            'heures_mois': sum(offres.filtered(
                lambda o: o.date_validation and
                o.date_validation.month == fields.Date.today().month and
                o.date_validation.year == fields.Date.today().year
            ).mapped('temps_analyse') or [0])
        }

    def name_get(self):
        """Affichage personnalisé du nom"""
        result = []
        for record in self:
            name = f"{record.prenom} {record.nom} ({record.specialite})"
            result.append((record.id, name))
        return result
