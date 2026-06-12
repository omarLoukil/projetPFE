// Logging pour le tableau de bord commercial
odoo.define('authentification_commercial.dashboard_logger', function (require) {
    'use strict';

    var core = require('web.core');
    var _t = core._t;

    // Fonction principale
    function startDashboardLogger() {
        console.log("=== Tableau de bord Commercial - Début du logging ===");
        
        // Attendre que le DOM soit complètement chargé
        $(document).ready(function() {
            // Log des projets
            const projets = $('.table tbody tr');
            console.log(`Nombre de projets trouvés: ${projets.length}`);
            
            projets.each(function(index) {
                const $cells = $(this).find('td');
                if ($cells.length >= 5) {
                    console.log(`\nProjet #${index + 1}:`);
                    console.log(`- Nom: ${$.trim($cells.eq(0).text())}`);
                    console.log(`- Client: ${$.trim($cells.eq(1).text())}`);
                    console.log(`- Budget: ${$.trim($cells.eq(2).text())}`);
                    console.log(`- Date début: ${$.trim($cells.eq(3).text())}`);
                    console.log(`- Durée: ${$.trim($cells.eq(4).text())}`);
                }
            });
            
            // Vérifier si les données sont disponibles dans l'objet Odoo
            if (typeof odoo !== 'undefined') {
                console.log("\nVersion Odoo:", odoo.info);
                
                // Essayer de récupérer les données du tableau de bord
                try {
                    const dashboardData = $('.o_controller_renderer').data();
                    console.log("Données du tableau de bord:", dashboardData);
                } catch (e) {
                    console.error("Erreur lors de la récupération des données:", e);
                }
            }
            
            console.log("=== Tableau de bord Commercial - Fin du logging ===");
        });
    }

    // Démarrer le logger
    startDashboardLogger();

    // Exposer la fonction pour une utilisation manuelle si nécessaire
    return {
        startDashboardLogger: startDashboardLogger
    };
});
