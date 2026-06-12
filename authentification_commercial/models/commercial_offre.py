# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from datetime import datetime, timedelta
import logging

_logger = logging.getLogger(__name__)


class CommercialOffre(models.Model):
    _name = 'commercial.offre'
    _description = 'Offre Commerciale'
    _order = 'dateCreation desc'
    
    _sql_constraints = [
        ('budget_positive', 'CHECK(budgetFinal > 0)', 'Le budget doit être supérieur à 0'),
        ('duree_positive', 'CHECK(duree > 0)', 'La durée doit être supérieure à 0')
    ]

    # Champs principaux
    idOffre = fields.Char(
        string='ID Offre',
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: self.env['ir.sequence'].next_by_code('commercial.offre') or 'OFF-000'
    )

    project_id = fields.Many2one(
        'auth.projet',
        string='Projet',
        required=True,
        ondelete='cascade',  # Permet la suppression en cascade
        help='Projet associé à cette offre'
    )

    client_id = fields.Many2one(
        'auth.client',
        string='Client',
        related='project_id.client_id',
        store=True,
        readonly=True
    )

    description = fields.Text(
        string='Description',
        required=True,
        help='Description détaillée de l\'offre'
    )

    typeOffre = fields.Selection([
        ('standard', 'Standard'),
        ('premium', 'Premium'),
        ('personnalisee', 'Personnalisée')
    ], string='Type d\'offre', required=True, default='standard')

    budgetFinal = fields.Float(
        string='Budget Final (TND)',
        required=True,
        help='Budget final de l\'offre'
    )

    duree = fields.Integer(
        string='Durée (jours)',
        required=True,
        help='Durée estimée en jours'
    )

    dateCreation = fields.Datetime(
        string='Date de création',
        default=fields.Datetime.now,
        readonly=True
    )

    dateExpiration = fields.Date(
        string='Date d\'expiration',
        compute='_compute_date_expiration',
        store=True
    )

    state = fields.Selection([
        ('draft', 'Brouillon'),
        ('sent', 'Envoyée'),
        ('accepted', 'Acceptée'),
        ('rejected', 'Refusée'),
        ('expired', 'Expirée')
    ], string='État', default='draft')

    # Champs de relation
    commercial_id = fields.Many2one(
        'auth.commercial',
        string='Commercial',
        required=True,
        help='Commercial qui a créé l\'offre'
    )

    consultant_id = fields.Many2one(
        'auth.consultant',
        string='Consultant validateur',
        help='Consultant qui valide l\'offre'
    )

    # Lignes de service
    line_ids = fields.One2many(
        'commercial.offre.line',
        'offre_id',
        string='Lignes de service'
    )

    # Montant total calculé
    montant_total = fields.Float(
        string='Montant Total (TND)',
        compute='_compute_montant_total',
        store=True,
        help='Montant total calculé à partir des lignes de service'
    )

    # Champs calculés
    total_amount = fields.Float(
        string='Montant total',
        compute='_compute_montant_total',
        store=True
    )

    @api.depends('dateCreation')
    def _compute_date_expiration(self):
        for record in self:
            if record.dateCreation:
                record.dateExpiration = record.dateCreation.date() + timedelta(days=30)
            else:
                record.dateExpiration = False
                
    @api.depends('line_ids.subtotal')
    def _compute_montant_total(self):
        for offre in self:
            offre.montant_total = sum(ligne.subtotal for ligne in offre.line_ids)



    @api.constrains('budgetFinal', 'project_id')
    def _check_budget_constraint(self):
        """Vérifier que le budget final ne dépasse pas le budget total du projet"""
        for record in self:
            if record.project_id and record.project_id.budget_total > 0 and record.budgetFinal > record.project_id.budget_total:
                raise ValidationError(_(
                    "❌ ERREUR BUDGET\n\n"
                    "Le budget final de l'offre (%.2f TND) dépasse le budget total du projet (%.2f TND).\n\n"
                    "Veuillez ajuster le budget de l'offre pour qu'il soit inférieur ou égal au budget du projet."
                ) % (record.budgetFinal, record.project_id.budget_total))

    @api.constrains('budgetFinal')
    def _check_budget_positive(self):
        """Vérifier que le budget final est positif"""
        for record in self:
            if record.budgetFinal <= 0:
                raise ValidationError(_(
                    "❌ ERREUR BUDGET\n\n"
                    "Le budget final doit être supérieur à 0 TND.\n\n"
                    "Valeur actuelle: %.2f TND"
                ) % record.budgetFinal)

    @api.constrains('duree')
    def _check_duree_positive(self):
        """Vérifier que la durée est positive"""
        for record in self:
            if record.duree <= 0:
                raise ValidationError(_(
                    "❌ ERREUR DURÉE\n\n"
                    "La durée de l'offre doit être supérieure à 0 jours.\n\n"
                    "Valeur actuelle: %d jours"
                ) % record.duree)

    @api.constrains('description')
    def _check_description_length(self):
        """Vérifier que la description a une longueur minimale"""
        for record in self:
            if not record.description or len(record.description.strip()) < 10:
                raise ValidationError(_(
                    "❌ ERREUR DESCRIPTION\n\n"
                    "La description de l'offre doit contenir au moins 10 caractères.\n\n"
                    "Longueur actuelle: %d caractères"
                ) % (len(record.description.strip()) if record.description else 0))

    @api.constrains('line_ids')
    def _check_minimum_services(self):
        """Vérifier qu'au moins un service est ajouté"""
        for record in self:
            if not record.line_ids:
                raise ValidationError(_(
                    "❌ ERREUR SERVICES\n\n"
                    "L'offre doit contenir au moins un service.\n\n"
                    "Veuillez ajouter au moins une ligne de service à votre offre."
                ))

    @api.constrains('dateExpiration')
    def _check_expiration_date(self):
        """Vérifier que la date d'expiration est dans le futur"""
        for record in self:
            if record.dateExpiration and record.dateExpiration <= fields.Date.today():
                raise ValidationError(_(
                    "❌ ERREUR DATE D'EXPIRATION\n\n"
                    "La date d'expiration doit être dans le futur.\n\n"
                    "Date d'expiration: %s\n"
                    "Date actuelle: %s"
                ) % (record.dateExpiration.strftime('%d/%m/%Y'), fields.Date.today().strftime('%d/%m/%Y')))

    def action_confirm(self):
        """Confirmer l'offre (passe de brouillon à confirmée)"""
        self.ensure_one()
        if self.state == 'draft':
            self.state = 'sent'
        return True

    def action_validate(self):
        """Valider l'offre (passe de confirmée à validée)"""
        self.ensure_one()
        if self.state == 'sent':
            self.state = 'accepted'
        return True

    def unlink(self):
        """Supprimer une offre commerciale"""
        try:
            # Log de la suppression pour traçabilité
            for offre in self:
                _logger.info(f'Suppression de l\'offre {offre.idOffre} (ID: {offre.id})')

                # Supprimer d'abord les lignes d'offre associées
                if offre.line_ids:
                    _logger.info(f'Suppression de {len(offre.line_ids)} lignes d\'offre associées')
                    offre.line_ids.sudo().unlink()

            # Puis supprimer l'offre elle-même
            result = super(CommercialOffre, self).unlink()
            _logger.info('Suppression de l\'offre terminée avec succès')
            return result

        except Exception as e:
            _logger.error(f'Erreur lors de la suppression de l\'offre: {str(e)}')
            raise ValidationError(_('Erreur lors de la suppression de l\'offre: %s') % str(e))

    def action_cancel(self):
        """Annuler l'offre"""
        self.ensure_one()
        if self.state not in ['cancel', 'done']:
            self.state = 'cancel'
        return True

    def action_done(self):
        """Marquer l'offre comme terminée"""
        self.ensure_one()
        if self.state == 'accepted':
            self.state = 'done'
        return True

    def action_send(self):
        """Envoyer l'offre au client (alias de action_confirm pour compatibilité)"""
        return self.action_confirm()

    def action_accept(self):
        """Accepter l'offre (alias de action_validate pour compatibilité)"""
        return self.action_validate()

    def action_reject(self):
        """Rejeter l'offre (alias de action_cancel pour compatibilité)"""
        return self.action_cancel()


class CommercialOffreLine(models.Model):
    _name = 'commercial.offre.line'
    _description = 'Ligne d\'offre commerciale'

    offre_id = fields.Many2one(
        'commercial.offre',
        string='Offre',
        required=True,
        ondelete='cascade'
    )

    # Utiliser directement le service commercial
    service_id = fields.Many2one(
        'service.commercial',
        string='Service',
        required=True
    )

    # Garder product_id pour compatibilité mais le rendre optionnel
    product_id = fields.Many2one(
        'product.product',
        string='Produit Odoo',
        related='service_id.product_id',
        store=True,
        readonly=True
    )

    name = fields.Char(
        string='Description',
        related='service_id.name',
        store=True
    )

    quantity = fields.Float(
        string='Quantité',
        default=1.0,
        required=True
    )

    price_unit = fields.Float(
        string='Prix unitaire (TND)',
        required=True
    )

    subtotal = fields.Float(
        string='Sous-total',
        compute='_compute_subtotal',
        store=True
    )

    @api.depends('quantity', 'price_unit')
    def _compute_subtotal(self):
        for line in self:
            line.subtotal = line.quantity * line.price_unit

    # ===== CONTRÔLES ET VALIDATIONS =====

    @api.constrains('quantity')
    def _check_quantity_positive(self):
        """Vérifier que la quantité est positive"""
        for record in self:
            if record.quantity <= 0:
                raise ValidationError(_(
                    "❌ ERREUR QUANTITÉ\n\n"
                    "La quantité du service '%s' doit être supérieure à 0.\n\n"
                    "Valeur actuelle: %.2f"
                ) % (record.service_id.name if record.service_id else 'Service', record.quantity))

    @api.constrains('price_unit')
    def _check_price_positive(self):
        """Vérifier que le prix unitaire est positif"""
        for record in self:
            if record.price_unit <= 0:
                raise ValidationError(_(
                    "❌ ERREUR PRIX\n\n"
                    "Le prix unitaire du service '%s' doit être supérieur à 0 TND.\n\n"
                    "Valeur actuelle: %.2f TND"
                ) % (record.service_id.name if record.service_id else 'Service', record.price_unit))

    @api.constrains('quantity')
    def _check_quantity_reasonable(self):
        """Vérifier que la quantité est raisonnable"""
        for record in self:
            if record.quantity > 1000:
                raise ValidationError(_(
                    "❌ ERREUR QUANTITÉ EXCESSIVE\n\n"
                    "La quantité du service '%s' semble excessive (%.2f).\n\n"
                    "Veuillez vérifier que cette quantité est correcte.\n"
                    "Maximum recommandé: 1000"
                ) % (record.service_id.name if record.service_id else 'Service', record.quantity))

    @api.constrains('price_unit')
    def _check_price_reasonable(self):
        """Vérifier que le prix unitaire est raisonnable"""
        for record in self:
            if record.price_unit > 100000:
                raise ValidationError(_(
                    "❌ ERREUR PRIX EXCESSIF\n\n"
                    "Le prix unitaire du service '%s' semble excessif (%.2f TND).\n\n"
                    "Veuillez vérifier que ce prix est correct.\n"
                    "Maximum recommandé: 100,000 TND"
                ) % (record.service_id.name if record.service_id else 'Service', record.price_unit))
