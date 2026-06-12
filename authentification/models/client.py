# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
import re
import logging
from datetime import datetime

_logger = logging.getLogger(__name__)


class AuthClient(models.Model):
    _name = 'auth.client'
    _description = 'Client Authentification'
    _rec_name = 'nom'

    # Champs requis
    idClient = fields.Char(
        string='ID Client',
        required=True,
        readonly=True,
        default=lambda self: self._generate_client_id(),
        help='Identifiant unique du client'
    )
    nom = fields.Char(
        string='Nom',
        required=True,
        help='Nom de famille du client'
    )
    prenom = fields.Char(
        string='Prénom',
        required=True,
        help='Prénom du client'
    )
    nomSociete = fields.Char(
        string='Nom Société',
        required=False,
        help='Nom de la société du client (optionnel)'
    )
    email = fields.Char(
        string='Email',
        required=True,
        help='Adresse email du client'
    )
    telephone = fields.Char(
        string='Téléphone',
        required=True,
        help='Numéro de téléphone (8 chiffres)'
    )
    adresse = fields.Text(
        string='Adresse',
        required=True,
        help='Adresse complète du client'
    )
    dateInscription = fields.Date(
        string='Date d\'inscription',
        default=fields.Date.today,
        required=True,
        help='Date d\'inscription du client'
    )
    motDePasse = fields.Char(
        string='Mot de passe',
        required=True,
        help='Mot de passe pour l\'authentification'
    )

    # Champs additionnels
    active = fields.Boolean(
        string='Actif',
        default=True,
        help='Indique si le client est actif'
    )
    
    # Relation avec les projets
    projet_ids = fields.One2many(
        'auth.projet',
        'client_id',
        string='Projets',
        help='Liste des projets associés à ce client'
    )
    
    # Relation avec les offres
    offre_validee_ids = fields.One2many(
        'consultant.offre.validee',
        'client_id',
        string='Offres Validées',
        domain=[('statut_validation', '=', 'validee')],
        help='Liste des offres validées pour ce client'
    )
    
    offre_non_validee_ids = fields.One2many(
        'consultant.offre.validee',
        'client_id',
        string='Offres Non Validées',
        domain=[('statut_validation', 'in', ['en_attente', 'en_cours'])],
        help='Liste des offres en attente de validation pour ce client'
    )
    
    # Relations avec les offres (compatibilité)
    offre_ids = fields.One2many(
        'consultant.offre.validee',
        'client_id',
        string='Toutes les offres',
        help='Toutes les offres liées à ce client'
    )
    derniere_connexion = fields.Datetime(
        string='Dernière connexion',
        help='Date et heure de la dernière connexion'
    )
    user_id = fields.Many2one(
        'res.users',
        string='Utilisateur Odoo',
        help='Utilisateur Odoo associé au client'
    )

    @api.model
    def _generate_client_id(self):
        """Génère un ID client unique"""
        # La séquence a déjà le préfixe CLI, pas besoin de l'ajouter
        sequence = self.env['ir.sequence'].next_by_code('auth.client') or 'CLI0001'
        return sequence

    @api.constrains('email')
    def _check_email(self):
        """Valide le format de l'email"""
        for record in self:
            if record.email:
                email_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
                if not re.match(email_regex, record.email):
                    raise ValidationError(_('Le format de l\'email n\'est pas valide.'))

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
    
    @api.model
    def get_client_by_email(self, email):
        """
        Récupère un client par son adresse email
        :param email: Adresse email du client
        :return: Enregistrement du client ou False si non trouvé
        """
        if not email:
            return False
        return self.search([('email', '=', email.lower().strip()), ('active', '=', True)], limit=1)

    @api.constrains('nom', 'prenom')
    def _check_nom_prenom(self):
        """Valide que nom et prénom ne sont pas vides"""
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

    @api.constrains('adresse')
    def _check_adresse(self):
        """Valide que l'adresse n'est pas vide"""
        for record in self:
            if not record.adresse or not record.adresse.strip():
                raise ValidationError(_('L\'adresse est obligatoire.'))
            if len(record.adresse.strip()) < 10:
                raise ValidationError(_('L\'adresse doit contenir au moins 10 caractères.'))

    @api.constrains('email')
    def _check_unique_email(self):
        """Vérifie l'unicité de l'email"""
        for record in self:
            if record.email:
                existing = self.search([('email', '=', record.email), ('id', '!=', record.id)])
                if existing:
                    raise ValidationError(_('Un client avec cet email existe déjà.'))

    def verify_password(self, password):
        """
        Vérifie si le mot de passe fourni correspond au mot de passe du client
        :param password: Mot de passe à vérifier
        :return: True si le mot de passe est correct, False sinon
        """
        self.ensure_one()
        # Comparaison directe des mots de passe (non hachés pour l'instant)
        return self.motDePasse == password

    def authenticate_client(self, email, password):
        """Authentifie un client avec email et mot de passe"""
        client = self.search([('email', '=', email)], limit=1)
        if client and client.verify_password(password):
            # Mettre à jour la dernière connexion
            client.write({'derniere_connexion': fields.Datetime.now()})
            return client
        return False

    @api.model
    def create_user_account(self, client_data):
        """Crée un compte utilisateur Odoo pour le client"""
        try:
            # Vérifier si l'utilisateur existe déjà
            existing_user = self.env['res.users'].sudo().search([('login', '=', client_data.get('email'))])
            if existing_user:
                _logger.info(f'Utilisateur existant trouvé pour {client_data.get("email")}')
                return existing_user, existing_user.partner_id

            # Créer le partenaire d'abord
            partner_vals = {
                'name': client_data.get('nom'),
                'email': client_data.get('email'),
                'phone': client_data.get('telephone'),
                'street': client_data.get('adresse'),
                'is_company': bool(client_data.get('nomSociete')),
                'customer_rank': 1,
            }

            if client_data.get('nomSociete'):
                partner_vals['name'] = client_data.get('nomSociete')
                partner_vals['commercial_company_name'] = client_data.get('nomSociete')

            partner = self.env['res.partner'].sudo().create(partner_vals)
            _logger.info(f'Partner créé avec ID: {partner.id}')

            # Créer l'utilisateur
            user_vals = {
                'name': client_data.get('nom'),
                'login': client_data.get('email'),
                'email': client_data.get('email'),
                'password': client_data.get('motDePasse'),
                'active': True,
                'partner_id': partner.id,
                'groups_id': [(6, 0, [self.env.ref('base.group_portal').id])],
            }

            user = self.env['res.users'].sudo().create(user_vals)
            _logger.info(f'Utilisateur créé avec ID: {user.id} pour email: {client_data.get("email")}')

            return user, partner

        except Exception as e:
            _logger.error(f'Erreur lors de la création du compte utilisateur: {str(e)}')
            raise

    def name_get(self):
        """Personnalise l'affichage du nom"""
        result = []
        for record in self:
            name = f"{record.prenom} {record.nom}"
            if record.nomSociete:
                name += f" ({record.nomSociete})"
            result.append((record.id, name))
        return result
