# -*- coding: utf-8 -*-

def migrate(cr, version):
    """
    Met à jour la contrainte de clé étrangère pour permettre la suppression en cascade
    """
    # Vérifie si la contrainte existe déjà
    cr.execute("""
        SELECT 1 
        FROM information_schema.table_constraints 
        WHERE constraint_name = 'commercial_offre_project_id_fkey' 
        AND table_name = 'commercial_offre';
    """)
    
    if cr.fetchone():
        # Supprime la contrainte existante
        cr.execute("""
            ALTER TABLE commercial_offre 
            DROP CONSTRAINT commercial_offre_project_id_fkey;
        """)
    
    # Crée la nouvelle contrainte avec ON DELETE CASCADE
    cr.execute("""
        ALTER TABLE commercial_offre 
        ADD CONSTRAINT commercial_offre_project_id_fkey 
        FOREIGN KEY (project_id) 
        REFERENCES commercial_project(id) 
        ON DELETE CASCADE;
    """)
