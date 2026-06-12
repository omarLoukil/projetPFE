from odoo import models, fields, api
from odoo.exceptions import ValidationError
from odoo.tools.translate import _
import logging

_logger = logging.getLogger(__name__)

class CommercialProject(models.Model):
    _name = 'commercial.project'
    _description = 'Projet Commercial'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Nom du projet', required=True, tracking=True)
    client_id = fields.Many2one('res.partner', string='Client', required=True, tracking=True)
    commercial_id = fields.Many2one('auth.commercial', string='Commercial', required=True, tracking=True)
    date_debut = fields.Date(string='Date de début', tracking=True)
    date_fin = fields.Date(string='Date de fin', tracking=True)
    state = fields.Selection([
        ('draft', 'Brouillon'),
        ('in_progress', 'En cours'),
        ('done', 'Terminé'),
        ('cancelled', 'Annulé')
    ], string='État', default='draft', tracking=True)
    description = fields.Text(string='Description')
    montant_total = fields.Float(string='Montant total', compute='_compute_montant_total', store=True)
    duree = fields.Integer(string='Durée (jours)', compute='_compute_duree', store=True)
    offre_ids = fields.One2many('commercial.offre', 'project_id', string='Offres')
    active = fields.Boolean(default=True)

    @api.depends('offre_ids.montant_total')
    def _compute_montant_total(self):
        for project in self:
            # Récupérer toutes les offres actives liées au projet
            offres = project.offre_ids.filtered(lambda o: o.active)
            # Calculer la somme des montants totaux des offres
            total = sum(offre.montant_total for offre in offres if offre.montant_total)
            project.montant_total = total
            _logger.info(f"Calcul du montant total pour le projet {project.id}: {total} TND (basé sur {len(offres)} offres)")

    @api.depends('date_debut', 'date_fin')
    def _compute_duree(self):
        for project in self:
            if project.date_debut and project.date_fin:
                delta = fields.Date.from_string(project.date_fin) - fields.Date.from_string(project.date_debut)
                project.duree = delta.days + 1  # +1 pour inclure le premier jour
            else:
                project.duree = 0

    @api.constrains('date_debut', 'date_fin')
    def _check_dates(self):
        for record in self:
            if record.date_debut and record.date_fin and record.date_debut > record.date_fin:
                raise ValidationError(_("La date de début doit être antérieure à la date de fin."))

    def action_draft(self):
        self.write({'state': 'draft'})

    def action_in_progress(self):
        self.write({'state': 'in_progress'})

    def action_done(self):
        self.write({'state': 'done'})

    def action_cancel(self):
        self.write({'state': 'cancelled'})

    def action_archive(self):
        # Archiver d'abord toutes les offres associées
        for project in self:
            if project.offre_ids:
                project.offre_ids.write({'active': False})
            project.active = False

    def unlink(self):
        # Désactiver temporairement les contraintes de clé étrangère
        self.env.cr.execute("""
            SET CONSTRAINTS ALL DEFERRED;
        """)
        
        try:
            # D'abord, supprimer les offres associées
            for project in self:
                # Supprimer définitivement les offres associées
                # On utilise sudo() pour éviter les problèmes de droits
                project.offre_ids.sudo().unlink()
            
            # Puis supprimer le projet
            return super(CommercialProject, self).unlink()
            
        except Exception as e:
            # En cas d'erreur, annuler les changements
            self.env.cr.rollback()
            raise e
            
        finally:
            # Réactiver les contraintes
            self.env.cr.execute("""
                SET CONSTRAINTS ALL IMMEDIATE;
            """)

    @api.ondelete(at_uninstall=True)
    def _unlink_except_active(self):
        for record in self:
            if record.active:
                raise ValidationError(_("Vous ne pouvez pas supprimer un projet actif. Archivez-le d'abord."))
            if record.offre_ids.filtered(lambda o: o.active):
                raise ValidationError(_("Vous ne pouvez pas supprimer un projet qui a des offres actives. Archivez-les d'abord.")) 