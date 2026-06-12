-- Script de nettoyage forcé pour supprimer les tables problématiques
-- À exécuter directement dans PostgreSQL si nécessaire

-- Supprimer la table service_selection_line si elle existe
DROP TABLE IF EXISTS service_selection_line CASCADE;

-- Supprimer les enregistrements dans ir_model_fields
DELETE FROM ir_model_fields WHERE model = 'service.selection.line';

-- Supprimer les enregistrements dans ir_model
DELETE FROM ir_model WHERE model = 'service.selection.line';

-- Supprimer les vues liées
DELETE FROM ir_ui_view WHERE model = 'service.selection.line';

-- Supprimer les droits d'accès
DELETE FROM ir_model_access WHERE model_id IN (
    SELECT id FROM ir_model WHERE model = 'service.selection.line'
);

-- Supprimer les contraintes liées
DELETE FROM ir_model_constraint WHERE model IN (
    SELECT id FROM ir_model WHERE model = 'service.selection.line'
);

-- Nettoyer le cache
DELETE FROM ir_attachment WHERE res_model = 'service.selection.line';

-- Commit des changements
COMMIT;
