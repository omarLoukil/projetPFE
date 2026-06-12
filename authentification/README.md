# Module d'Authentification Client

## Description

Ce module fournit un système d'authentification complet pour les clients avec les fonctionnalités suivantes :

- Formulaire d'inscription client avec validation
- Système de connexion sécurisé
- Gestion des mots de passe
- Redirection automatique vers le module page d'accueil
- Interface d'administration pour gérer les clients

## Fonctionnalités

### Modèle Client (`auth.client`)

Le modèle client contient les champs suivants :
- `idClient` : Identifiant unique généré automatiquement (CLI0001, CLI0002, etc.)
- `nom` : Nom du client (obligatoire)
- `nomSociete` : Nom de la société (optionnel)
- `email` : Adresse email (obligatoire, unique)
- `telephone` : Numéro de téléphone (obligatoire)
- `adresse` : Adresse complète (obligatoire)
- `dateInscription` : Date d'inscription (automatique)
- `motDePasse` : Mot de passe pour l'authentification
- `derniere_connexion` : Date/heure de la dernière connexion
- `user_id` : Utilisateur Odoo associé

### Contrôleurs Web

#### Inscription (`/auth/client/register`)
- Formulaire d'inscription avec validation côté serveur et client
- Création automatique d'un compte utilisateur Odoo
- Connexion automatique après inscription
- Redirection vers le module page d'accueil

#### Connexion (`/auth/client/login`)
- Formulaire de connexion simple
- Authentification sécurisée
- Mise à jour de la dernière connexion
- Redirection vers le module page d'accueil

#### Déconnexion (`/auth/client/logout`)
- Déconnexion sécurisée
- Redirection vers la page de connexion

### Validations

Le module inclut plusieurs validations :
- Format d'email valide
- Format de téléphone valide
- Unicité de l'email
- Mot de passe minimum 6 caractères
- Confirmation du mot de passe

### Interface d'Administration

- Vue liste des clients avec filtres et recherche
- Vue formulaire pour éditer les informations client
- Action pour réinitialiser les mots de passe
- Menu dédié dans l'interface d'administration

## Installation

1. Placez le module dans le dossier `extra_addons`
2. Redémarrez le serveur Odoo
3. Allez dans Apps et recherchez "Authentification Client"
4. Cliquez sur "Installer"

## Utilisation

### Pour les clients :
1. Accédez à `/auth/client/register` pour créer un compte
2. Remplissez le formulaire d'inscription
3. Vous serez automatiquement connecté et redirigé vers page d'accueil
4. Pour les connexions suivantes, utilisez `/auth/client/login`

### Pour les administrateurs :
1. Allez dans le menu "Authentification > Clients"
2. Consultez la liste des clients inscrits
3. Éditez les informations si nécessaire
4. Réinitialisez les mots de passe si demandé

## Dépendances

- `base` : Module de base Odoo
- `website` : Module website pour les pages web
- `auth_signup` : Module d'inscription Odoo
- `portal` : Module portal pour les utilisateurs externes
- `Module d'authentification client autonome

## Sécurité

- Les mots de passe sont stockés en texte clair (à améliorer avec un hashage)
- Validation côté serveur et client
- Protection CSRF sur tous les formulaires
- Contrôle d'accès basé sur les groupes Odoo

## Personnalisation

### CSS
Le fichier `static/src/css/style.css` contient tous les styles personnalisés.

### JavaScript
Le fichier `static/src/js/main.js` contient la validation côté client et les animations.

### Templates
Les templates sont dans `views/website_templates.xml` et peuvent être personnalisés.

## Support

Pour toute question ou problème, contactez l'équipe de développement.

## Licence

LGPL-3
