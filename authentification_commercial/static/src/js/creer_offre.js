// Gestion des services dans le formulaire de création d'offre commerciale
(function() {
    'use strict';
    
    // Variables globales
    let serviceCounter = 0;
    let services = window.servicesData || [];
    
    // Fonction utilitaire pour le débogage
    function debug(message, type = 'info') {
        if (typeof updateDebugMessage === 'function') {
            updateDebugMessage(message, type);
        } else {
            console.log(`[${type.toUpperCase()}] ${message}`);
        }
    }
    
    // Fonction d'initialisation principale
    function init() {
        debug('=== INITIALISATION DU SCRIPT PRINCIPAL ===', 'info');
        
        // Vérifier si le DOM est prêt
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', init);
            return;
        }
        
        debug(`Nombre de services chargés: ${services.length}`, 'info');
        
        // Initialiser les événements
        if (initServiceEvents()) {
            // Ajouter un service par défaut si aucun n'existe
            if (document.querySelectorAll('.service-line').length === 0) {
                debug('Ajout d\'un service par défaut', 'info');
                addNewService();
            } else {
                debug('Services existants détectés, pas d\'ajout par défaut', 'info');
            }
            
            debug('Script principal initialisé avec succès', 'success');
            // Binding de la validation du formulaire à la soumission
            const form = document.getElementById('offreForm');
            if (form) { form.addEventListener('submit', validateForm); }
        } else {
            debug('Échec de l\'initialisation des événements', 'error');
        }
    }

    // Fonction pour initialiser les services par défaut
    function initDefaultServices() {
        debug('Vérification des services existants...', 'info');
        
        const existingServices = document.querySelectorAll('.service-line');
        if (existingServices.length > 0) {
            debug(`${existingServices.length} services existants détectés`, 'info');
            
            // Mettre à jour les services existants
            existingServices.forEach(line => {
                updateServiceLine(line);
            });
            
            return existingServices.length;
        }
        
        // Aucun service existant, en ajouter un nouveau
        debug('Aucun service existant, ajout d\'un service par défaut', 'info');
        return addNewService() ? 1 : 0;
    }

    // Fonction pour initialiser les événements
    function initServiceEvents() {
        debug('Initialisation des événements...', 'info');
        
        // Gestion du bouton d'ajout de service
        const addBtn = document.getElementById('addServiceBtn');
        if (addBtn) {
            addBtn.addEventListener('click', function(e) {
                e.preventDefault();
                e.stopPropagation();
                debug('Ajout d\'un nouveau service', 'info');
                addNewService();
            });
            debug('Bouton \'Ajouter un service\' initialisé', 'success');
        } else {
            debug('ERREUR: Bouton \'Ajouter un service\' non trouvé', 'error');
            return false;
        }
        
        // Déléguer les événements pour les champs dynamiques
        const servicesContainer = document.getElementById('servicesContainer');
        if (servicesContainer) {
            // Gérer les changements de service
            servicesContainer.addEventListener('change', function(e) {
                if (e.target.matches('select.service-select')) {
                    updateServiceLine(e.target.closest('.service-line'));
                } else if (e.target.matches('input.service-qty, input.service-price')) {
                    updateServiceLine(e.target.closest('.service-line'));
                }
            });
            
            // Gérer les clics sur les boutons de suppression
            servicesContainer.addEventListener('click', function(e) {
                if (e.target.closest('.remove-service')) {
                    e.preventDefault();
                    const line = e.target.closest('.service-line');
                    if (line && document.querySelectorAll('.service-line').length > 1) {
                        line.remove();
                        debug('Ligne de service supprimée', 'info');
                        updateBudgetDisplay();
                    } else {
                        debug('Au moins un service est requis', 'warning');
                    }
                }
            });
            
            debug('Événements des services initialisés', 'success');
        } else {
            debug('ERREUR: Conteneur des services non trouvé', 'error');
            return false;
        }
        
        return true;
    }

    // Fonction pour mettre à jour une ligne de service
    function updateServiceLine(line) {
        if (!line) return;
        
        const select = line.querySelector('select.service-select');
        const qtyInput = line.querySelector('input.service-qty');
        const priceInput = line.querySelector('input.service-price');
        const subtotalSpan = line.querySelector('.service-subtotal');
        const descriptionInput = line.querySelector('textarea.service-description');
        
        if (!select || !qtyInput || !priceInput || !subtotalSpan) return;
        
        // S'assurer que la quantité est un entier positif
        if (qtyInput.value && qtyInput.value.includes('.')) {
            qtyInput.value = Math.max(1, Math.abs(parseInt(qtyInput.value) || 1));
        }
        
        // Mettre à jour le prix si un service est sélectionné
        if (select.value) {
            const selectedOption = select.options[select.selectedIndex];
            const price = parseFloat(selectedOption.dataset.price || 0);
            const unit = selectedOption.dataset.unit || 'unité';
            const description = selectedOption.dataset.description || '';
            
            // Mettre à jour le prix unitaire
            priceInput.value = price.toFixed(3);
            priceInput.dataset.unit = unit;
            
            // Mettre à jour le texte de l'unité
            const unitSpan = line.querySelector('.input-group-text');
            if (unitSpan) {
                unitSpan.textContent = `TND/${unit}`;
            }
            
            // Mettre à jour la description
            if (descriptionInput && description) {
                descriptionInput.value = description;
            }
            
            // Afficher le prix unitaire
            const priceDisplay = line.querySelector('.price-display');
            if (priceDisplay) {
                priceDisplay.value = price.toFixed(3);
            }
        }
        
        // Calculer le sous-total
        const qty = parseInt(qtyInput.value) || 1;
        const price = parseFloat(priceInput.value) || 0;
        const subtotal = qty * price;
        
        // Mettre à jour l'affichage du sous-total
        subtotalSpan.textContent = subtotal.toFixed(3) + ' TND';
        
        // Mettre à jour l'affichage du budget
        updateBudgetDisplay();
    }

    // Fonction pour mettre à jour l'affichage du budget
    function updateBudgetDisplay() {
        try {
            let total = 0;
            const budgetInput = document.getElementById('budget');
            
            // Lire le budget du projet
            const budgetElem = document.getElementById('budgetProject');
            const budget = budgetElem ? parseFloat(budgetElem.dataset.budget) || 0 : 0;
            
            // Calculer le total des services
            document.querySelectorAll('.service-line').forEach(line => {
                const priceInput = line.querySelector('.service-price');
                const qtyInput = line.querySelector('.service-qty');
                const subtotalSpan = line.querySelector('.service-subtotal');
                
                if (priceInput && qtyInput && subtotalSpan) {
                    const price = parseFloat(priceInput.value) || 0;
                    const qty = parseFloat(qtyInput.value) || 0;
                    const subtotal = price * qty;
                    
                    subtotalSpan.textContent = subtotal.toFixed(3) + ' TND';
                    total += subtotal;
                }
            });
            
            // Mettre à jour le total
            const totalElement = document.getElementById('totalAmount');
            if (totalElement) {
                totalElement.textContent = total.toFixed(3) + ' TND';
            }
            
            // Vérifier le dépassement de budget
            const budgetAlert = document.getElementById('budgetAlert');
            const confirmBtn = document.getElementById('confirmBtn');
            if (budgetAlert && confirmBtn) {
                if (total > budget) {
                    budgetAlert.classList.remove('d-none');
                    const overAmount = total - budget;
                    budgetAlert.querySelector('.alert-amount').textContent = overAmount.toFixed(3);
                    debug(`Dépassement de budget: ${overAmount.toFixed(3)} TND`, 'warning');
                    confirmBtn.disabled = true;
                } else {
                    budgetAlert.classList.add('d-none');
                    confirmBtn.disabled = false;
                }
            }
            
            // Mettre à jour le budget restant
            const remainingBudget = budget - total;
            const remainingBudgetElement = document.getElementById('remainingBudget');
            if (remainingBudgetElement) {
                remainingBudgetElement.textContent = remainingBudget.toFixed(3) + ' TND';
                remainingBudgetElement.className = remainingBudget >= 0 ? 'text-success' : 'text-danger';
            }
            
            return total;
            
        } catch (error) {
            debug('Erreur dans updateBudgetDisplay: ' + error.message, 'error');
            return 0;
        }
    }

    // Fonction pour ajouter un nouveau service
    function addNewService() {
        // Incrémenter le compteur de services
        const serviceIndex = document.querySelectorAll('.service-line').length + 1;
        debug(`Ajout d'un nouveau service (${serviceIndex})`, 'info');
        
        // Créer la nouvelle ligne de service
        const serviceLine = document.createElement('div');
        serviceLine.className = 'service-line row mb-3 p-3 border rounded';
        serviceLine.dataset.serviceIndex = serviceIndex;
        
        // Générer les options des services
        let optionsHtml = '<option value="">Sélectionnez un service</option>';
        services.forEach(service => {
            optionsHtml += `
                <option value="${service.id}" 
                        data-price="${service.prix_unitaire}"
                        data-unit="${service.unite_mesure || 'unité'}"
                        data-description="${service.description || ''}">
                    ${service.name} - ${service.prix_unitaire} TND/${service.unite_mesure || 'unité'}
                </option>`;
        });
        
        // HTML de la ligne de service
        serviceLine.innerHTML = `
            <div class="d-flex justify-content-between align-items-center mb-3">
                <h6 class="text-primary mb-0">Service ${serviceIndex}</h6>
                <button type="button" class="btn btn-outline-danger btn-sm remove-service-btn" onclick="removeService(this.closest('.service-line'))">
                    <i class="fas fa-trash"></i>
                </button>
            </div>
            <div class="col-md-4 mb-2">
                <label for="service_${serviceIndex}" class="form-label">Service</label>
                <select class="form-select service-select" id="service_${serviceIndex}" name="service_${serviceIndex}" onchange="updateServiceInfo(this.closest('.service-line'))">
                    ${optionsHtml}
                </select>
            </div>
            <div class="col-md-2 mb-2">
                <label for="duree_service_${serviceIndex}" class="form-label">Quantité</label>
                <input type="number" class="form-control quantity-input" id="duree_service_${serviceIndex}" name="duree_service_${serviceIndex}"
                       min="1" step="1" value="1" 
                       oninput="this.value=Math.max(1,Math.abs(parseInt(this.value)||1)); updateSubtotal(this.closest('.service-line'));"
                       onchange="updateSubtotal(this.closest('.service-line'))"/>
            </div>
            <div class="col-md-3 mb-2">
                <label class="form-label">Prix unitaire (TND)</label>
                <div class="input-group">
                    <input type="text" class="form-control price-display" id="prix_display_${serviceIndex}" readonly="readonly" value="0.000"/>
                    <span class="input-group-text">TND</span>
                </div>
                <input type="hidden" id="prix_${serviceIndex}" name="prix_${serviceIndex}" value="0"/>
            </div>
            <div class="col-md-3 mb-2">
                <label class="form-label">Sous-total (TND)</label>
                <div class="input-group">
                    <input type="text" class="form-control subtotal-display" id="subtotal_${serviceIndex}" readonly="readonly" value="0.000"/>
                    <span class="input-group-text">TND</span>
                </div>
            </div>
            <!-- Description du service -->
            <div class="col-12 mt-2">
                <div class="alert alert-info p-2 mb-0 service-description" style="display: none; font-size: 0.9em;">
                    <div class="d-flex justify-content-between align-items-start">
                        <div>
                            <strong class="d-block mb-1">Description :</strong>
                            <span class="service-desc-text">Sélectionnez un service pour voir sa description</span>
                        </div>
                    </div>
                </div>
            </div>`;
        
        // Ajouter la ligne au conteneur
        const servicesContainer = document.getElementById('servicesContainer');
        if (servicesContainer) {
            servicesContainer.appendChild(serviceLine);
            debug('Ligne de service ajoutée avec succès', 'success');
            
            // Mettre à jour les boutons de suppression
            updateRemoveButtons();
            
            // Mettre à jour les totaux
            updateServicesTotal();
            
            return serviceLine;
        } else {
            debug('ERREUR: Conteneur des services non trouvé', 'error');
            return null;
        }
    }

    // Supprimer un service
    function removeService(serviceLine) {
        if (!serviceLine) return;
        
        // Ne pas supprimer le dernier service
        const serviceLines = document.querySelectorAll('.service-line');
        if (serviceLines.length <= 1) {
            alert('Vous devez avoir au moins un service dans votre offre.');
            return;
        }
        
        // Supprimer la ligne de service
        serviceLine.remove();
        
        // Mettre à jour les index des services restants
        const remainingLines = document.querySelectorAll('.service-line');
        remainingLines.forEach((line, index) => {
            const title = line.querySelector('h6');
            if (title) title.textContent = `Service ${index + 1}`;
        });
        
        // Mettre à jour les totaux
        updateServicesTotal();
    }

    // Valider le formulaire avant soumission
    function validateForm(e) {
        // Vérifier que tous les champs requis sont remplis
        const requiredFields = document.querySelectorAll('[required]');
        let isValid = true;

        requiredFields.forEach(field => {
            if (!field.value.trim()) {
                field.classList.add('is-invalid');
                isValid = false;
            } else {
                field.classList.remove('is-invalid');
            }
        });

        // Vérifier que le budget n'est pas dépassé
        const bp = document.getElementById('budgetProject');
        const budget = bp ? parseFloat(bp.dataset.budget) || 0 : 0;
        const total = calculateTotalServices();

        if (total > budget) {
            alert('Le montant total dépasse le budget disponible !');
            isValid = false;
        }

        if (!isValid) {
            e.preventDefault();
            return false;
        }

        return true;
    }
    
    // Fonction pour mettre à jour les informations d'un service sélectionné
    function updateServiceInfo(line) {
        const select = line.querySelector('.service-select');
        if (!select) return;
        
        // Si aucun service n'est sélectionné, on réinitialise les champs
        if (!select.value) {
            resetServiceFields(line);
            return;
        }
        
        const selectedOption = select.options[select.selectedIndex];
        const price = parseFloat(selectedOption.getAttribute('data-price')) || 0;
        const unit = selectedOption.getAttribute('data-unit') || 'unité';
        const description = selectedOption.getAttribute('data-description') || 'Aucune description disponible';
        
        debug(`Mise à jour du service: prix=${price}, unité=${unit}`, 'info');
        
        // Mettre à jour le champ de prix unitaire
        const priceDisplay = line.querySelector('.price-display');
        const priceHidden = line.querySelector('input[type="hidden"][name^="prix_"]');
        
        if (priceDisplay) priceDisplay.value = price.toFixed(3);
        if (priceHidden) priceHidden.value = price;
        
        // Mettre à jour la description du service
        const descDiv = line.querySelector('.service-description');
        const descText = line.querySelector('.service-desc-text');
        
        if (descDiv) descDiv.style.display = 'block';
        if (descText) descText.textContent = description;
        
        // Mettre à jour le sous-total
        updateSubtotal(line);
    }
    
    // Fonction pour réinitialiser les champs d'un service
    function resetServiceFields(line) {
        const priceDisplay = line.querySelector('.price-display');
        const priceHidden = line.querySelector('input[type="hidden"][name^="prix_"]');
        const descriptionDiv = line.querySelector('.service-description');
        const descText = line.querySelector('.service-desc-text');
        const subtotalDisplay = line.querySelector('.subtotal-display');
        const qtyInput = line.querySelector('.quantity-input');
        
        if (priceDisplay) priceDisplay.value = '0.000';
        if (priceHidden) priceHidden.value = '0';
        if (subtotalDisplay) subtotalDisplay.value = '0.000';
        if (qtyInput) qtyInput.value = '1';
        if (descriptionDiv) descriptionDiv.style.display = 'none';
        if (descText) descText.textContent = 'Sélectionnez un service pour voir sa description';
    }
    
    // Fonction pour mettre à jour le sous-total d'une ligne
    function updateSubtotal(line) {
        const qtyInput = line.querySelector('input.quantity-input');
        const priceInput = line.querySelector('input[type="hidden"][name*="prix_"]');
        const subtotalDisplay = line.querySelector('.subtotal-display');
        
        if (!qtyInput || !priceInput || !subtotalDisplay) return;
        
        const qty = parseInt(qtyInput.value) || 0;
        const price = parseFloat(priceInput.value) || 0;
        const subtotal = qty * price;
        
        subtotalDisplay.value = subtotal.toFixed(3);
        
        // Mettre à jour le total des services
        updateServicesTotal();
    }
    
    // Fonction pour calculer le total des services
    function updateServicesTotal() {
        let total = 0;
        
        // Calculer le total de tous les sous-totaux
        document.querySelectorAll('.subtotal-display').forEach(display => {
            const value = parseFloat(display.value) || 0;
            total += value;
        });
        
        // Mettre à jour l'affichage du total
        const servicesTotalElement = document.getElementById('servicesTotal');
        if (servicesTotalElement) {
            servicesTotalElement.textContent = total.toFixed(3) + ' TND';
        }
        
        // Mettre à jour le budget restant
        updateRemainingBudget(total);
        
        return total;
    }
    
    // Fonction pour mettre à jour le budget restant
    function updateRemainingBudget(servicesTotal) {
        const projectBudgetElement = document.getElementById('projectBudgetValue');
        const remainingBudgetElement = document.getElementById('remainingBudget');
        const budgetAlert = document.getElementById('budgetAlert');
        const overBudgetAmount = document.getElementById('overBudgetAmount');
        
        if (!projectBudgetElement || !remainingBudgetElement) return;
        
        const projectBudget = parseFloat(projectBudgetElement.value) || 0;
        const remaining = projectBudget - servicesTotal;
        
        // Mettre à jour l'affichage du budget restant
        remainingBudgetElement.textContent = remaining.toFixed(3) + ' TND';
        
        // Gérer l'alerte de dépassement de budget
        if (remaining < 0) {
            remainingBudgetElement.className = 'text-danger';
            if (budgetAlert) {
                budgetAlert.style.display = 'block';
            }
            if (overBudgetAmount) {
                overBudgetAmount.textContent = Math.abs(remaining).toFixed(3) + ' TND';
            }
        } else {
            remainingBudgetElement.className = 'text-success';
            if (budgetAlert) {
                budgetAlert.style.display = 'none';
            }
        }
        
        return remaining;
    }
    
    // Fonction pour valider que le total des services ne dépasse pas le budget
    function validateBudget() {
        const servicesTotal = updateServicesTotal();
        const projectBudgetElement = document.getElementById('projectBudgetValue');
        
        if (!projectBudgetElement) return true;
        
        const projectBudget = parseFloat(projectBudgetElement.value) || 0;
        
        if (servicesTotal > projectBudget) {
            // Empêcher la soumission du formulaire
            const submitButton = document.querySelector('button[type="submit"]');
            if (submitButton) {
                submitButton.disabled = true;
            }
            return false;
        }
        
        // Réactiver le bouton de soumission si nécessaire
        const submitButton = document.querySelector('button[type="submit"]');
        if (submitButton) {
            submitButton.disabled = false;
        }
        
        return true;
    }
    
    // Fonction pour initialiser les événements des champs de service
    function initServiceEvents() {
        // Gérer les changements de sélection de service
        document.querySelectorAll('.service-select').forEach(select => {
            select.addEventListener('change', function() {
                updateServiceInfo(this.closest('.service-line'));
            });
        });
        
        // Gérer les changements de quantité
        document.querySelectorAll('.quantity-input').forEach(input => {
            input.addEventListener('input', function() {
                this.value = Math.max(1, Math.abs(parseInt(this.value) || 1));
                updateSubtotal(this.closest('.service-line'));
            });
        });
    }
    
    // Initialisation du script
    document.addEventListener('DOMContentLoaded', function() {
        init();
        initServiceEvents();
    });
})();