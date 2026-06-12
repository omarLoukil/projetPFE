# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
import hashlib
import logging
import re

_logger = logging.getLogger(__name__)


class AuthCommercial(models.Model):
    _name = 'auth.commercial'
    _description = 'Commercial/Expert Authentication'
    _rec_name = 'nom'

    # Champs principaux
    idCommercial = fields.Char(
        string='ID Commercial',
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: self._get_next_commercial_id()
    )
    nom = fields.Char(string='Nom', required=True)
    prenom = fields.Char(string='Prénom', required=True)
    email = fields.Char(string='Email', required=True)
    telephone = fields.Char(string='Téléphone', required=True)

    # Champs professionnels
    poste = fields.Selection([
        ('commercial', 'Commercial'),
        ('expert', 'Expert'),
        ('manager', 'Manager'),
        ('directeur', 'Directeur'),
    ], string='Poste', default='commercial', required=False)

    departement = fields.Char(string='Département')
    dateEmbauche = fields.Date(string='Date d\'embauche', default=fields.Date.today)
    salaire = fields.Float(string='Salaire')

    # Champs d'authentification
    motDePasse = fields.Char(string='Mot de passe', required=True)
    dateInscription = fields.Datetime(string='Date d\'inscription', default=fields.Datetime.now)
    derniere_connexion = fields.Datetime(string='Dernière connexion')
    active = fields.Boolean(string='Actif', default=True)

    # Relation avec utilisateur Odoo
    user_id = fields.Many2one('res.users', string='Utilisateur Odoo', ondelete='cascade')

    # Permissions spéciales
    peut_voir_tous_clients = fields.Boolean(string='Peut voir tous les clients', default=True)
    peut_modifier_clients = fields.Boolean(string='Peut modifier les clients', default=True)
    peut_supprimer_clients = fields.Boolean(string='Peut supprimer les clients', default=False)
    est_administrateur = fields.Boolean(string='Est administrateur', default=True)

    @api.model
    def _get_next_commercial_id(self):
        """Génère le prochain ID commercial"""
        sequence = self.env['ir.sequence'].next_by_code('auth.commercial')
        return sequence or 'COM0001'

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
                    raise ValidationError(f"Un commercial avec l'email {record.email} existe déjà.")

    @api.constrains('motDePasse')
    def _check_mot_de_passe(self):
        """Valide que le mot de passe a au moins 6 caractères"""
        for record in self:
            if record.motDePasse and len(record.motDePasse) < 6:
                raise ValidationError(_('Le mot de passe doit contenir au moins 6 caractères.'))

    @api.model
    def create(self, vals):
        """Surcharge create pour hasher le mot de passe"""
        if 'motDePasse' in vals:
            vals['motDePasse'] = self._hash_password(vals['motDePasse'])
        return super(AuthCommercial, self).create(vals)

    def write(self, vals):
        """Surcharge write pour hasher le mot de passe"""
        if 'motDePasse' in vals:
            vals['motDePasse'] = self._hash_password(vals['motDePasse'])
        return super(AuthCommercial, self).write(vals)

    def _hash_password(self, password):
        """Hash le mot de passe avec SHA-256"""
        return hashlib.sha256(password.encode()).hexdigest()

    @api.model
    def authenticate_commercial(self, email, password):
        """Authentifie un commercial"""
        try:
            hashed_password = self._hash_password(password)
            commercial = self.search([
                ('email', '=', email),
                ('motDePasse', '=', hashed_password),
                ('active', '=', True)
            ], limit=1)

            if commercial:
                # Mettre à jour la dernière connexion
                commercial.write({'derniere_connexion': fields.Datetime.now()})
                _logger.info(f'Commercial connecté: {email}')
                return commercial
            else:
                _logger.warning(f'Échec de connexion commercial: {email}')
                return False

        except Exception as e:
            _logger.error(f'Erreur lors de l\'authentification commercial: {str(e)}')
            return False

    @api.model
    def create_user_account(self, vals):
        """Crée un compte utilisateur Odoo avec droits administrateur"""
        try:
            # Créer le partner
            partner_vals = {
                'name': f"{vals.get('prenom', '')} {vals.get('nom', '')}".strip(),
                'email': vals.get('email'),
                'phone': vals.get('telephone'),
                'is_company': False,
                'customer_rank': 0,
                'supplier_rank': 0,
            }
            partner = self.env['res.partner'].sudo().create(partner_vals)

            # Créer l'utilisateur avec droits administrateur
            user_vals = {
                'name': partner.name,
                'login': vals.get('email'),
                'email': vals.get('email'),
                'partner_id': partner.id,
                'password': vals.get('motDePasse', 'temp123'),
                'active': True,
                'groups_id': [
                    (6, 0, [
                        self.env.ref('base.group_system').id,  # Administration / Settings
                        self.env.ref('base.group_user').id,    # Internal User
                    ])
                ]
            }
            user = self.env['res.users'].sudo().create(user_vals)

            _logger.info(f'Compte utilisateur administrateur créé pour: {vals.get("email")}')
            return user, partner

        except Exception as e:
            _logger.error(f'Erreur lors de la création du compte utilisateur: {str(e)}')
            raise ValidationError(f'Impossible de créer le compte utilisateur: {str(e)}')

    def get_accessible_clients(self):
        """Retourne tous les clients accessibles (tous pour les commerciaux)"""
        if self.peut_voir_tous_clients:
            # Accès à tous les clients du module authentification
            return self.env['auth.client'].search([])
        else:
            return self.env['auth.client'].browse([])

    def get_statistics(self):
        """Retourne les statistiques pour le tableau de bord"""
        clients = self.get_accessible_clients()
        return {
            'total_clients': len(clients),
            'clients_actifs': len(clients.filtered('active')),
            'nouveaux_clients_mois': len(clients.filtered(
                lambda c: c.dateInscription and
                c.dateInscription.month == fields.Date.today().month and
                c.dateInscription.year == fields.Date.today().year
            )),
        }

    @api.model
    def name_get(self):
        """Affichage personnalisé du nom"""
        result = []
        for record in self:
            name = f"{record.prenom} {record.nom} ({record.idCommercial})"
            result.append((record.id, name))
        return result
