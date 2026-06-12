# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import ValidationError
import logging

_logger = logging.getLogger(__name__)


class OffreValidee(models.Model):
    _name = 'consultant.offre.validee'
    _description = 'Offres validées par les consultants'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'titre_offre'
    _order = 'date_validation desc'

    # Référence au consultant
    consultant_id = fields.Many2one(
        'res.users',
        string='Consultant',
        required=False,
        ondelete='set null',
        help='Consultant qui a validé cette offre'
    )
    
    # Référence au client
    client_id = fields.Many2one(
        'auth.client',
        string='Client',
        required=True,
        ondelete='cascade',
        help='Client associé à cette offre'
    )
    
    # Informations de l'offre
    titre_offre = fields.Char(string='Titre de l\'offre', required=True)
    description_offre = fields.Text(string='Description de l\'offre')
    
    # Détails de l'offre
    budget_final = fields.Float(string='Budget Final', help='Budget final de l\'offre')
    date_creation = fields.Date(string='Date de création', default=fields.Date.today)
    date_expiration = fields.Date(string='Date d\'expiration')
    duree = fields.Integer(string='Durée (jours)', help='Durée en jours')
    
    type_offre = fields.Selection([
        ('web', 'Développement Web'),
        ('mobile', 'Application Mobile'),
        ('desktop', 'Application Desktop'),
        ('consulting', 'Conseil'),
        ('formation', 'Formation'),
        ('maintenance', 'Maintenance'),
        ('autre', 'Autre'),
    ], string='Type d\'offre', default='web')
    
    # Validation par le consultant
    date_validation = fields.Datetime(
        string='Date de validation',
        default=fields.Datetime.now,
        required=True
    )
    
    statut_validation = fields.Selection([
        ('en_attente', 'En attente de validation'),
        ('en_cours', 'En cours d\'analyse'),
        ('validee', 'Validée'),
        ('rejetee', 'Rejetée'),
    ], string='Statut de validation', default='en_attente', required=True)
    
    commentaire_consultant = fields.Text(
        string='Commentaire du consultant',
        help='Commentaires et recommandations du consultant'
    )
    
    # Contrôle d'accès
    def _check_consultant_access(self):
        """Vérifie que l'utilisateur a le droit d'accéder à cette offre"""
        if self.env.user.has_group('authentification_consultant.group_consultant'):
            return self.consultant_id.user_id == self.env.user
        return True
    
    @api.constrains('date_creation', 'date_expiration')
    def _check_dates(self):
        """Vérifie la cohérence des dates"""
        for record in self:
            if record.date_creation and record.date_expiration:
                if record.date_expiration < record.date_creation:
                    raise ValidationError("La date d'expiration ne peut pas être antérieure à la date de création.")

    @api.constrains('budget_final')
    def _check_budget(self):
        """Vérifie que le budget est positif"""
        for record in self:
            if record.budget_final < 0:
                raise ValidationError("Le budget final ne peut pas être négatif.")

    def name_get(self):
        """Affichage personnalisé du nom"""
        result = []
        for record in self:
            name = f"{record.titre_offre} - {record.statut_validation.title()}"
            if record.client_id:
                name += f" ({record.client_id.display_name})"
            result.append((record.id, name))
        return result

    def action_valider(self):
        """Action pour valider l'offre"""
        self.write({
            'statut_validation': 'validee',
            'date_validation': fields.Datetime.now()
        })
        return True

    def action_rejeter(self):
        """Action pour rejeter l'offre"""
        self.write({
            'statut_validation': 'rejetee',
            'date_validation': fields.Datetime.now()
        })
        return True

    def action_mettre_en_attente(self):
        """Action pour mettre l'offre en attente"""
        self.write({
            'statut_validation': 'en_attente',
            'date_validation': fields.Datetime.now()
        })
        return True
