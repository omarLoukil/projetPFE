#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import logging
from odoo import api, SUPERUSER_ID

_logger = logging.getLogger(__name__)

def archive_orphaned_offers(env):
    """Archive les offres dont le projet n'existe plus."""
    try:
        CommercialOffre = env['commercial.offre']
        count = CommercialOffre._archive_orphaned_offers()
        _logger.info(f"Archivage de {count} offres orphelines terminé avec succès.")
        return count
    except Exception as e:
        _logger.error(f"Erreur lors de l'archivage des offres orphelines : {str(e)}")
        return 0

def main(env):
    """Fonction principale."""
    with api.Environment.manage():
        env = api.Environment(env.cr, SUPERUSER_ID, {})
        return archive_orphaned_offers(env)

if __name__ == '__main__':
    import sys
    import odoo
    odoo.tools.config.parse_config()
    with odoo.api.Environment.manage():
        env = odoo.api.Environment(odoo.registry('base').cursor(), SUPERUSER_ID, {})
        main(env) 