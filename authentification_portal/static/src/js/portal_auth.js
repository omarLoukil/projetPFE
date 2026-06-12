/**
 * Script JavaScript pour le portail d'authentification
 * Gère le basculement entre les types d'authentification (Client, Commercial, Consultant)
 */

document.addEventListener('DOMContentLoaded', function() {
    // Initialisation : Commercial affiché par défaut
    initializePortal();
});

/**
 * Initialise le portail avec Commercial par défaut
 */
function initializePortal() {
    // S'assurer que Commercial est affiché par défaut
    const commercialContent = document.getElementById('commercial-content');
    if (commercialContent) {
        commercialContent.classList.add('active');
    }
    
    // Masquer les autres contenus
    const clientContent = document.getElementById('client-content');
    const consultantContent = document.getElementById('consultant-content');
    
    if (clientContent) clientContent.classList.remove('active');
    if (consultantContent) consultantContent.classList.remove('active');
    
    // Retirer la classe active de tous les onglets
    document.querySelectorAll('.auth-tab').forEach(tab => {
        tab.classList.remove('active');
    });
}

/**
 * Bascule vers un type d'authentification spécifique
 * @param {string} type - Le type d'authentification ('client', 'consultant')
 */
function switchAuthType(type) {
    // Masquer tous les contenus
    document.querySelectorAll('.auth-content').forEach(content => {
        content.classList.remove('active');
    });
    
    // Retirer la classe active de tous les onglets
    document.querySelectorAll('.auth-tab').forEach(tab => {
        tab.classList.remove('active');
    });
    
    // Afficher le contenu sélectionné
    const targetContent = document.getElementById(type + '-content');
    if (targetContent) {
        targetContent.classList.add('active');
    }
    
    // Activer l'onglet sélectionné
    const targetTab = document.querySelector('[data-type="' + type + '"]');
    if (targetTab) {
        targetTab.classList.add('active');
    }
    
    // Animation de transition douce
    addTransitionEffect(type);
}

/**
 * Ajoute un effet de transition lors du changement
 * @param {string} type - Le type d'authentification
 */
function addTransitionEffect(type) {
    const container = document.querySelector('.auth-table-container');
    if (container) {
        container.style.opacity = '0.7';
        setTimeout(() => {
            container.style.opacity = '1';
        }, 150);
    }
}

/**
 * Retourne au Commercial (fonction utilitaire)
 */
function returnToCommercial() {
    // Masquer tous les contenus
    document.querySelectorAll('.auth-content').forEach(content => {
        content.classList.remove('active');
    });
    
    // Retirer la classe active de tous les onglets
    document.querySelectorAll('.auth-tab').forEach(tab => {
        tab.classList.remove('active');
    });
    
    // Afficher Commercial
    const commercialContent = document.getElementById('commercial-content');
    if (commercialContent) {
        commercialContent.classList.add('active');
    }
}

// Rendre les fonctions disponibles globalement
window.switchAuthType = switchAuthType;
window.returnToCommercial = returnToCommercial;
