# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class CommercialOffer(models.Model):
    _name = 'commercial.offre'
    _description = 'Offre Commerciale'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    
    # Champs nécessaires pour mail.thread
    message_main_attachment_id = fields.Many2one(
        'ir.attachment', string='Main Attachment',
        help='Main attachment displayed in the form view')
    message_has_error = fields.Boolean('Message Delivery error',
        help='If checked, some messages have a delivery error.')
    message_has_error_counter = fields.Integer('Number of errors with the message',
        compute='_compute_message_has_error_counter', store=False)
    message_has_sms_error = fields.Boolean('SMS Delivery error',
        help='If checked, some SMS have a delivery error.')
    message_attachment_count = fields.Integer('Attachment Count',
        compute='_compute_message_attachment_count', store=False)

    name = fields.Char(string='Référence', required=True, copy=False, readonly=True, default=lambda self: _('New'))
    customer_id = fields.Many2one('res.partner', string='Client', required=True, tracking=True)
    commercial_id = fields.Many2one('res.users', string='Commercial', default=lambda self: self.env.user, tracking=True)
    offer_date = fields.Date(string="Date de l'offre", required=True, default=fields.Date.today, tracking=True)
    validity_date = fields.Date(string='Date de validité', tracking=True)
    state = fields.Selection([
        ('draft', 'Brouillon'),
        ('sent', 'Envoyée'),
        ('pending', 'En attente'),
        ('approved', 'Approuvée'),
        ('rejected', 'Rejetée'),
        ('cancelled', 'Annulée'),
    ], string='Statut', default='draft', tracking=True)
    project_id = fields.Many2one('project.project', string='Projet Associé', tracking=True, ondelete='set null')
    total_amount = fields.Monetary(string='Montant Total', compute='_compute_total_amount', store=True, tracking=True)
    currency_id = fields.Many2one('res.currency', string='Devise', required=True, default=lambda self: self.env.company.currency_id)
    company_id = fields.Many2one('res.company', string='Entreprise', required=True, default=lambda self: self.env.company)
    offer_line_ids = fields.One2many('commercial.offre.line', 'offer_id', string="Lignes d'offre", copy=True)
    notes = fields.Html(string='Notes et Conditions')
    attachment_ids = fields.Many2many('ir.attachment', string='Pièces jointes')

    @api.model
    def create(self, vals):
        if vals.get('name', _('New')) == _('New'):
            vals['name'] = self.env['ir.sequence'].next_by_code('commercial.offre') or _('New')
        result = super(CommercialOffer, self).create(vals)
        return result

    @api.depends('offer_line_ids.subtotal')
    def _compute_total_amount(self):
        for offer in self:
            offer.total_amount = sum(line.subtotal for line in offer.offer_line_ids)

    def action_send(self):
        for record in self:
            record.write({'state': 'sent'})
            record.message_post(body=_("Offre envoyée au client."), subtype_xmlid='mail.mt_note')

    def action_review(self):
        for record in self:
            record.write({'state': 'pending'})
            record.message_post(body=_("Offre en attente de révision par le client."), subtype_xmlid='mail.mt_note')

    def action_approve(self):
        for record in self:
            record.write({'state': 'approved'})
            record.message_post(body=_("Offre approuvée."), subtype_xmlid='mail.mt_note')

    def action_reject(self):
        for record in self:
            record.write({'state': 'rejected'})
            record.message_post(body=_("Offre rejetée."), subtype_xmlid='mail.mt_note')

    def action_cancel(self):
        for record in self:
            record.write({'state': 'cancelled'})
            record.message_post(body=_("Offre annulée."), subtype_xmlid='mail.mt_note')

    def action_reset_to_draft(self):
        for record in self:
            record.write({'state': 'draft'})
            record.message_post(body=_("Offre remise en brouillon."), subtype_xmlid='mail.mt_note')
            
    def _compute_message_has_error_counter(self):
        for record in self:
            record.message_has_error_counter = 0
            
    def _compute_message_attachment_count(self):
        for record in self:
            record.message_attachment_count = 0


class CommercialOfferLine(models.Model):
    _name = 'commercial.offre.line'
    _description = "Ligne d'Offre Commerciale"

    offer_id = fields.Many2one('commercial.offre', string='Offre', required=True, ondelete='cascade')
    product_id = fields.Many2one('product.product', string='Produit', required=True)
    name = fields.Char(string='Description', required=True)
    quantity = fields.Float(string='Quantité', required=True, default=1.0)
    unit_price = fields.Monetary(string='Prix Unitaire', required=True)
    subtotal = fields.Monetary(string='Sous-total', compute='_compute_subtotal', store=True)
    currency_id = fields.Many2one(related='offer_id.currency_id', string='Devise', readonly=True)

    @api.depends('quantity', 'unit_price')
    def _compute_subtotal(self):
        for line in self:
            line.subtotal = line.quantity * line.unit_price

    @api.onchange('product_id')
    def _onchange_product_id(self):
        if self.product_id:
            self.name = self.product_id.name
            self.unit_price = self.product_id.list_price
