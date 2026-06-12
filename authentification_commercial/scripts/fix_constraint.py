#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import logging
import os
from odoo import api, SUPERUSER_ID

_logger = logging.getLogger(__name__)

def fix_constraint(env):
    """Corrige la contrainte de clé étrangère."""
    try:
        # Lire le fichier SQL
        sql_file = os.path.join(os.path.dirname(__file__), 'remove_constraint.sql')
        with open(sql_file, 'r') as f:
            sql_commands = f.read()

        # Exécuter les commandes SQL
        env.cr.execute(sql_commands)
        env.cr.commit()
        
        _logger.info("Contrainte de clé étrangère corrigée avec succès.")
        return True
    except Exception as e:
        _logger.error(f"Erreur lors de la correction de la contrainte : {str(e)}")
        env.cr.rollback()
        return False

def main(env):
    """Fonction principale."""
    with api.Environment.manage():
        env = api.Environment(env.cr, SUPERUSER_ID, {})
        return fix_constraint(env)

if __name__ == '__main__':
    import sys
    import odoo
    odoo.tools.config.parse_config()
    with odoo.api.Environment.manage():
        env = odoo.api.Environment(odoo.registry('base').cursor(), SUPERUSER_ID, {})
        main(env) 