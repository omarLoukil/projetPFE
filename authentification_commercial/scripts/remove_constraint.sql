-- Supprimer la contrainte de clé étrangère
ALTER TABLE commercial_offre DROP CONSTRAINT IF EXISTS commercial_offre_project_id_fkey;

-- Recréer la contrainte avec ON DELETE SET NULL
ALTER TABLE commercial_offre 
ADD CONSTRAINT commercial_offre_project_id_fkey 
FOREIGN KEY (project_id) 
REFERENCES commercial_project(id) 
ON DELETE SET NULL; 