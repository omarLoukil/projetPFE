# -*- coding: utf-8 -*-

def migrate(cr, version):
    """
    Met à jour la contrainte de clé étrangère pour permettre la suppression en cascade
    """
    # Désactiver la contrainte existante
    cr.execute("""
        ALTER TABLE commercial_offre 
        DROP CONSTRAINT IF EXISTS commercial_offre_project_id_fkey;
    """)
    
    # Recréer la contrainte avec ON DELETE CASCADE
    cr.execute("""
        ALTER TABLE commercial_offre 
        ADD CONSTRAINT commercial_offre_project_id_fkey 
        FOREIGN KEY (project_id) 
        REFERENCES commercial_project(id) 
        ON DELETE CASCADE;
    """)
