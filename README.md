# Gestion des Projets et Offres Commerciales — Odoo 15

> Projet de Fin d'Études — Licence Appliquée en Informatique Appliquée à la Gestion  
> Faculté des Sciences Économiques et de Gestion de Sfax (FSEGS) | 2024/2025

**Auteur :** Omar Loukil  
**Encadrant académique :** Mme. Aïda Khemakhem  
**Encadrant professionnel :** Mr. Nizar Ellouze  
**Stage effectué à :** [FranchiseLab](https://www.franchiselab.net) — Sfax / Tunis, Tunisie

---

## 📋 Description du projet

Ce projet consiste en le développement d'un système intégré de **gestion des projets clients et des offres commerciales** basé sur l'ERP **Odoo 15**.

Il a été réalisé pour l'entreprise **FranchiseLab**, première marketplace tunisienne spécialisée dans la mise en relation entre entreprises et experts en développement de réseaux de franchises.

### Problématique
Comment structurer et digitaliser le processus de création d'offres commerciales afin d'améliorer l'efficacité opérationnelle et d'accroître la satisfaction client ?

---

## 🚀 Fonctionnalités principales

### 👤 Espace Client (`authentification`)
- Inscription et connexion sécurisée
- Soumission de projets (titre, secteur, priorité, budget, dates, besoins)
- Tableau de bord personnel avec suivi des projets
- Consultation et réponse aux offres commerciales reçues

### 🧑‍💼 Espace Commercial (`authentification_commercial`)
- Connexion avec accès administration
- Tableau de bord global (clients, projets, offres)
- Gestion des projets soumis par les clients
- Création d'offres commerciales avec services proposés
- Gestion des comptes clients et consultants

### 🧑‍🔬 Espace Consultant (`authentification_consultant`)
- Connexion spécialisée expert
- Tableau de bord avec offres à valider
- Validation ou rejet des offres commerciales
- Suivi des missions et revenus

### 🌐 Portail d'Authentification (`authentification_portal`)
- Page d'accueil unifiée avec choix de rôle
- Navigation fluide entre Client / Commercial / Consultant
- Interface moderne et responsive

---

## 🏗️ Architecture des modules

```
authentification_portal          ← Point d'entrée (portail multi-rôles)
    ├── authentification         ← Module Client
    ├── authentification_commercial
    │       └── authentification
    └── authentification_consultant
            ├── authentification
            └── authentification_commercial
```

### Structure de chaque module (pattern Odoo MVC)
```
module/
├── __init__.py
├── __manifest__.py
├── controllers/        ← Logique HTTP (routes web)
├── models/             ← Modèles de données (Python)
├── views/              ← Interfaces utilisateur (XML/QWeb)
├── security/           ← Droits d'accès
├── static/src/         ← CSS / JavaScript
└── data/               ← Données initiales
```

---

## 🗄️ Modèles de données principaux

| Modèle | Module | Description |
|--------|--------|-------------|
| `auth.client` | authentification | Clients inscrits |
| `auth.projet` | authentification | Projets soumis par les clients |
| `auth.projet.besoin` | authentification | Besoins associés à un projet |
| `auth.offre.validee` | authentification | Réponses client aux offres |
| `auth.commercial` | authentification_commercial | Commerciaux |
| `commercial.offre` | authentification_commercial | Offres commerciales |
| `commercial.project` | authentification_commercial | Vue commercial des projets |
| `service.selection` | authentification_commercial | Services proposés dans les offres |
| `auth.consultant` | authentification_consultant | Consultants/Experts |

---

## 🛠️ Stack technique

| Technologie | Usage |
|-------------|-------|
| **Odoo 15** | Framework ERP principal |
| **Python 3.8+** | Logique métier (models, controllers) |
| **PostgreSQL** | Base de données relationnelle |
| **XML / QWeb** | Templates et vues |
| **JavaScript** | Interactions frontend |
| **CSS** | Styles des interfaces |
| **PyCharm** | IDE de développement |
| **Git** | Gestion de versions |

---

## ⚙️ Installation

### Prérequis
- Odoo 15 installé et configuré
- Python 3.8+
- PostgreSQL

### Étapes

1. **Cloner le dépôt**
```bash
git clone https://github.com/ton-username/pfe-franchiselab-odoo15.git
```

2. **Copier les modules dans le dossier addons Odoo**
```bash
cp -r authentification /path/to/odoo/extra-addons/
cp -r authentification_commercial /path/to/odoo/extra-addons/
cp -r authentification_consultant /path/to/odoo/extra-addons/
cp -r authentification_portal /path/to/odoo/extra-addons/
```

3. **Configurer le fichier `odoo.conf`**
```ini
addons_path = /path/to/odoo/addons,/path/to/odoo/extra-addons
```

4. **Installer les modules dans cet ordre**
```
1. authentification
2. authentification_commercial
3. authentification_consultant
4. authentification_portal
```

Ou via la ligne de commande :
```bash
./odoo-bin -d nom_base -i authentification,authentification_commercial,authentification_consultant,authentification_portal
```

---

## 📊 Diagrammes UML

Le projet est documenté avec des diagrammes UML complets :
- Diagramme de contexte métier
- Diagrammes de cas d'utilisation
- Diagrammes d'activités (soumission projet, gestion offre, validation)
- Diagrammes de séquence
- Diagramme de classes
- Schéma physique de la base de données

---

## 👥 Acteurs du système

| Acteur | Rôle |
|--------|------|
| **Client** | Soumet des projets, consulte et répond aux offres |
| **Commercial** | Crée les offres commerciales, gère les projets et comptes |
| **Consultant** | Valide ou rejette les offres commerciales |

---

## 📁 Organisation du dépôt

```
pfe-franchiselab-odoo15/
├── authentification/              ← Module Client
├── authentification_commercial/   ← Module Commercial
├── authentification_consultant/   ← Module Consultant
├── authentification_portal/       ← Portail d'accueil
├── .gitignore
└── README.md
```

---

## 📄 Licence

Ce projet a été développé dans le cadre d'un stage académique à **FranchiseLab**.  
Le code des modules personnalisés (`authentification*`) est la propriété de l'auteur.

---

*Année universitaire 2024/2025 — FSEGS Sfax*
